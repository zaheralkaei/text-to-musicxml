import os
import json
import logging
import time
import threading
import uuid
import requests
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from xml.etree import ElementTree as ET

from skeleton import build_skeleton, insert_content, resolve_instruments, notes_dict_to_compact
from notation_parser import parse_compact_notation
from prompts import get_composition_system_prompt, CRITIQUE_SYSTEM_PROMPT, build_composition_prompt
from refinement import compose_with_refinement, refine_existing, modify_composition, PROGRESS_STORE

load_dotenv()

app = Flask(__name__, static_folder="static", template_folder="templates")

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("llm_composer")

# ---------------------------------------------------------------------------
# Concurrency limits and cleanup
# ---------------------------------------------------------------------------
MAX_CONCURRENT_COMPOSITIONS = 4
ACTIVE_COMPOSITIONS = {}  # composition_id -> {"thread": Thread, "cancelled": Event}
_composition_semaphore = threading.Semaphore(MAX_CONCURRENT_COMPOSITIONS)

# Reuse HTTP sessions for connection pooling
_http_session = requests.Session()

# Background thread to evict stale PROGRESS_STORE entries (older than 1 hour)
_PROGRESS_TTL = 3600  # seconds

def _evict_stale_progress():
    """Periodically remove PROGRESS_STORE entries older than _PROGRESS_TTL."""
    while True:
        time.sleep(300)  # sweep every 5 minutes
        now = time.time()
        stale_keys = [
            k for k, v in PROGRESS_STORE.items()
            if isinstance(v, dict) and v.get("_timestamp", 0) < now - _PROGRESS_TTL
        ]
        for k in stale_keys:
            PROGRESS_STORE.pop(k, None)
        if stale_keys:
            log.info("Evicted %d stale progress entries", len(stale_keys))

_evict_thread = threading.Thread(target=_evict_stale_progress, daemon=True)
_evict_thread.start()


@app.errorhandler(Exception)
def handle_exception(e):
    """Return JSON errors instead of HTML for API routes."""
    if request.path.startswith("/api/"):
        log.error("Unhandled exception on %s: %s", request.path, e, exc_info=True)
        return jsonify({"error": f"Server error: {str(e)}"}), 500
    raise e


# ---------------------------------------------------------------------------
# Input validation helpers
# ---------------------------------------------------------------------------
def _validate_compose_input(data):
    """Validate and sanitize compose request data. Returns (cleaned, error)."""
    errors = []
    prompt = data.get("prompt", "").strip()
    if not prompt:
        errors.append("No prompt provided")

    provider = data.get("provider", "openrouter")
    valid_providers = ("ollama", "openrouter", "openai", "anthropic", "gemini", "groq", "together", "custom")
    if provider not in valid_providers:
        errors.append(f"Unknown provider: {provider}. Choose from: {', '.join(valid_providers)}")

    model = data.get("model", "") or "qwen/qwen3.6-35b-a3b"
    api_key = data.get("api_key", "")

    try:
        key_fifths = int(data.get("key_fifths", 0))
        if not -7 <= key_fifths <= 7:
            errors.append("key_fifths must be between -7 and 7")
    except (ValueError, TypeError):
        errors.append("key_fifths must be an integer")
        key_fifths = 0

    try:
        beats = int(data.get("beats", 4))
        if not 1 <= beats <= 16:
            errors.append("beats must be between 1 and 16")
    except (ValueError, TypeError):
        errors.append("beats must be an integer")
        beats = 4

    try:
        beat_type = int(data.get("beat_type", 4))
        if beat_type not in (2, 4, 8):
            errors.append("beat_type must be 2, 4, or 8")
    except (ValueError, TypeError):
        errors.append("beat_type must be an integer")
        beat_type = 4

    try:
        divisions = int(data.get("divisions", 2))
        if divisions < 1:
            errors.append("divisions must be >= 1")
    except (ValueError, TypeError):
        errors.append("divisions must be an integer")
        divisions = 2

    try:
        num_measures = int(data.get("num_measures", 16))
        if not 4 <= num_measures <= 64:
            errors.append("num_measures must be between 4 and 64")
    except (ValueError, TypeError):
        errors.append("num_measures must be an integer")
        num_measures = 16

    try:
        iterations = int(data.get("iterations", 1))
        iterations = max(1, min(iterations, 5))
    except (ValueError, TypeError):
        errors.append("iterations must be an integer")
        iterations = 1

    try:
        tempo = int(data.get("tempo", 100))
        if not 40 <= tempo <= 240:
            errors.append("tempo must be between 40 and 240")
    except (ValueError, TypeError):
        errors.append("tempo must be an integer")
        tempo = 100

    instruments_input = data.get("instruments", ["piano"])
    if not instruments_input or len(instruments_input) == 0:
        errors.append("At least one instrument is required")

    enriched_prompt = (data.get("enriched_prompt") or "").strip() or None
    base_url = (data.get("base_url") or "").strip() or None

    if errors:
        return None, "; ".join(errors)

    return {
        "prompt": prompt,
        "provider": provider,
        "model": model,
        "api_key": api_key,
        "key_fifths": key_fifths,
        "beats": beats,
        "beat_type": beat_type,
        "divisions": divisions,
        "num_measures": num_measures,
        "instruments_input": instruments_input,
        "iterations": iterations,
        "tempo": tempo,
        "enriched_prompt": enriched_prompt,
        "base_url": base_url,
    }, None


# ---------------------------------------------------------------------------
# LLM callers (adapted to accept system_prompt override for different prompts)
# ---------------------------------------------------------------------------

def call_ollama(prompt, model="llama3", system_override=None, api_key=None, description=""):
    """Call local Ollama API. Returns (text, error) tuple."""
    url = "http://localhost:11434/api/generate"
    system_prompt = system_override or get_composition_system_prompt(use_full_skills=True, description=description)
    payload = {
        "model": model,
        "prompt": prompt,
        "system": system_prompt,
        "stream": False,
        "options": {"temperature": 0.7, "num_predict": 32768},
    }
    log.info("Ollama call: model=%s, prompt_len=%d, system_prompt_len=%d",
             model, len(prompt), len(system_prompt))
    t0 = time.time()
    try:
        resp = _http_session.post(url, json=payload, timeout=300)
        elapsed = time.time() - t0
        log.info("Ollama response: status=%d, elapsed=%.1fs", resp.status_code, elapsed)
        resp.raise_for_status()
        data = resp.json()
        result = data.get("response", "")
        if not result or not result.strip():
            log.warning("Ollama returned empty response for model '%s'", model)
            return None, f"Ollama returned an empty response for model '{model}'. The model may not support this prompt length."
        log.info("Ollama result: %d chars, %.1fs total", len(result), elapsed)
        return result, None
    except requests.exceptions.ConnectionError:
        log.error("Ollama connection failed (is it running on localhost:11434?)")
        return None, "Could not connect to Ollama. Make sure it's running on localhost:11434."
    except requests.exceptions.HTTPError as e:
        log.error("Ollama HTTP error: %s", e)
        return None, f"Ollama error: {e.response.status_code} — model '{model}' may not be installed. Run: ollama pull {model}"
    except Exception as e:
        log.error("Ollama unexpected error: %s", e, exc_info=True)
        return None, f"Ollama error: {str(e)[:200]}"


def call_openrouter(prompt, model="qwen/qwen3.6-35b-a3b", api_key=None, system_override=None, description=""):
    """Call OpenRouter API. Returns (text, error) tuple."""
    if not api_key:
        api_key = os.environ.get("API_KEY", "")
    if not api_key:
        return None, "OpenRouter API key is required."
    url = "https://openrouter.ai/api/v1/chat/completions"
    system_prompt = system_override or get_composition_system_prompt(use_full_skills=True, description=description)
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 32768,
    }
    log.info("OpenRouter call: model=%s, prompt_len=%d, system_prompt_len=%d",
             model, len(prompt), len(system_prompt))
    t0 = time.time()
    try:
        resp = _http_session.post(url, json=payload, headers=headers, timeout=300)
        elapsed = time.time() - t0
        log.info("OpenRouter response: status=%d, elapsed=%.1fs", resp.status_code, elapsed)
        if resp.status_code != 200:
            try:
                err_data = resp.json()
                err_msg = err_data.get("error", {}).get("message", resp.text[:300])
            except Exception:
                err_msg = resp.text[:300]
            if "context" in err_msg.lower() or "token" in err_msg.lower() or "length" in err_msg.lower():
                log.warning("Context length exceeded for model %s: %s", model, err_msg[:200])
                return None, f"Model context length exceeded. Try a shorter piece (fewer measures) or a model with larger context. Error: {err_msg[:200]}"
            log.error("OpenRouter error %d: %s", resp.status_code, err_msg[:200])
            return None, f"OpenRouter error ({resp.status_code}): {err_msg[:200]}"
        data = resp.json()
        # Log token usage if available
        usage = data.get("usage", {})
        if usage:
            log.info("OpenRouter tokens: prompt=%s, completion=%s, total=%s",
                      usage.get("prompt_tokens"), usage.get("completion_tokens"), usage.get("total_tokens"))
        result = data["choices"][0]["message"]["content"]
        if not result or not result.strip():
            log.warning("OpenRouter returned empty response for model '%s'", model)
            return None, "Model returned an empty response. Try a different model or shorter prompt."
        log.info("OpenRouter result: %d chars, %.1fs total", len(result), elapsed)
        return result, None
    except requests.exceptions.Timeout:
        log.error("OpenRouter request timed out (300s)")
        return None, "Request timed out after 5 minutes. The model may be overloaded — try again or use a different model."
    except requests.exceptions.RequestException as e:
        log.error("OpenRouter request failed: %s", e)
        return None, f"OpenRouter request failed: {str(e)[:200]}"
    except (KeyError, IndexError) as e:
        log.error("Unexpected OpenRouter response format: %s", e, exc_info=True)
        return None, "Unexpected OpenRouter response format."


def _call_openai_compatible(prompt, model, api_key, base_url, system_override, description, provider_name, timeout=300):
    """Generic caller for any OpenAI-compatible API. Returns (text, error)."""
    if not api_key:
        return None, f"{provider_name} API key is required."
    system_prompt = system_override or get_composition_system_prompt(use_full_skills=True, description=description)
    # Normalize base_url — strip trailing slash, ensure /chat/completions path
    base = base_url.rstrip("/")
    if not base.endswith("/chat/completions"):
        base = base + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 32768,
    }
    log.info("%s call: model=%s, base=%s, prompt_len=%d", provider_name, model, base_url, len(prompt))
    t0 = time.time()
    try:
        resp = _http_session.post(base, json=payload, headers=headers, timeout=timeout)
        elapsed = time.time() - t0
        log.info("%s response: status=%d, elapsed=%.1fs", provider_name, resp.status_code, elapsed)
        if resp.status_code != 200:
            try:
                err_data = resp.json()
                err_msg = ""
                if isinstance(err_data, dict):
                    err_obj = err_data.get("error", err_data)
                    if isinstance(err_obj, dict):
                        err_msg = err_obj.get("message", str(err_obj)[:300])
                    else:
                        err_msg = str(err_obj)[:300]
            except Exception:
                err_msg = resp.text[:300]
            log.error("%s error %d: %s", provider_name, resp.status_code, err_msg[:200])
            return None, f"{provider_name} error ({resp.status_code}): {err_msg[:200]}"
        data = resp.json()
        # Handle both OpenAI-style and Anthropic-style responses
        if "choices" in data:
            result = data["choices"][0]["message"]["content"]
        elif "content" in data and isinstance(data["content"], list):
            # Anthropic style
            result = data["content"][0]["text"]
        else:
            result = str(data)[:500]
        if not result or not result.strip():
            return None, f"{provider_name} returned an empty response."
        log.info("%s result: %d chars, %.1fs total", provider_name, len(result), elapsed)
        return result, None
    except requests.exceptions.Timeout:
        return None, f"{provider_name} request timed out. The model may be overloaded."
    except requests.exceptions.RequestException as e:
        return None, f"{provider_name} request failed: {str(e)[:200]}"
    except (KeyError, IndexError) as e:
        return None, f"Unexpected {provider_name} response format."


def call_openai(prompt, model="gpt-4o", api_key=None, system_override=None, description=""):
    """Call OpenAI API. Returns (text, error) tuple."""
    return _call_openai_compatible(
        prompt, model, api_key, "https://api.openai.com/v1",
        system_override, description, "OpenAI",
    )


def call_anthropic(prompt, model="claude-sonnet-4-20250514", api_key=None, system_override=None, description=""):
    """Call Anthropic API. Returns (text, error) tuple."""
    if not api_key:
        return None, "Anthropic API key is required."
    system_prompt = system_override or get_composition_system_prompt(use_full_skills=True, description=description)
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": 32768,
        "system": system_prompt,
        "messages": [
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
    }
    log.info("Anthropic call: model=%s, prompt_len=%d", model, len(prompt))
    t0 = time.time()
    try:
        resp = _http_session.post(url, json=payload, headers=headers, timeout=300)
        elapsed = time.time() - t0
        log.info("Anthropic response: status=%d, elapsed=%.1fs", resp.status_code, elapsed)
        if resp.status_code != 200:
            try:
                err_data = resp.json()
                err_msg = err_data.get("error", {}).get("message", resp.text[:300])
            except Exception:
                err_msg = resp.text[:300]
            log.error("Anthropic error %d: %s", resp.status_code, err_msg[:200])
            return None, f"Anthropic error ({resp.status_code}): {err_msg[:200]}"
        data = resp.json()
        result = data["content"][0]["text"]
        if not result or not result.strip():
            return None, "Anthropic returned an empty response."
        log.info("Anthropic result: %d chars, %.1fs total", len(result), elapsed)
        return result, None
    except requests.exceptions.Timeout:
        return None, "Anthropic request timed out."
    except requests.exceptions.RequestException as e:
        return None, f"Anthropic request failed: {str(e)[:200]}"
    except (KeyError, IndexError) as e:
        return None, "Unexpected Anthropic response format."


def call_gemini(prompt, model="gemini-2.5-flash", api_key=None, system_override=None, description=""):
    """Call Google Gemini API. Returns (text, error) tuple."""
    if not api_key:
        return None, "Gemini API key is required."
    system_prompt = system_override or get_composition_system_prompt(use_full_skills=True, description=description)
    url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent?key=" + api_key
    payload = {
        "contents": [
            {"role": "user", "parts": [{"text": prompt}]},
        ],
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 32768},
    }
    log.info("Gemini call: model=%s, prompt_len=%d", model, len(prompt))
    t0 = time.time()
    try:
        resp = _http_session.post(url, json=payload, timeout=300)
        elapsed = time.time() - t0
        log.info("Gemini response: status=%d, elapsed=%.1fs", resp.status_code, elapsed)
        if resp.status_code != 200:
            try:
                err_data = resp.json()
                err_msg = err_data.get("error", {}).get("message", resp.text[:300])
            except Exception:
                err_msg = resp.text[:300]
            return None, f"Gemini error ({resp.status_code}): {err_msg[:200]}"
        data = resp.json()
        result = data["candidates"][0]["content"]["parts"][0]["text"]
        if not result or not result.strip():
            return None, "Gemini returned an empty response."
        log.info("Gemini result: %d chars, %.1fs total", len(result), elapsed)
        return result, None
    except requests.exceptions.Timeout:
        return None, "Gemini request timed out."
    except requests.exceptions.RequestException as e:
        return None, f"Gemini request failed: {str(e)[:200]}"
    except (KeyError, IndexError) as e:
        return None, "Unexpected Gemini response format."


def call_groq(prompt, model="llama-3.3-70b-versatile", api_key=None, system_override=None, description=""):
    """Call Groq API (OpenAI-compatible). Returns (text, error) tuple."""
    return _call_openai_compatible(
        prompt, model, api_key, "https://api.groq.com/openai/v1",
        system_override, description, "Groq",
    )


def call_together(prompt, model="meta-llama/Llama-3.3-70B-Instruct-Turbo", api_key=None, system_override=None, description=""):
    """Call Together AI API (OpenAI-compatible). Returns (text, error) tuple."""
    return _call_openai_compatible(
        prompt, model, api_key, "https://api.together.xyz/v1",
        system_override, description, "Together",
    )


def call_custom(prompt, model="", api_key=None, base_url=None, system_override=None, description=""):
    """Call a custom OpenAI-compatible API. Returns (text, error) tuple."""
    if not base_url:
        return None, "Custom provider requires a base URL."
    return _call_openai_compatible(
        prompt, model, api_key, base_url,
        system_override, description, "Custom",
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/compose", methods=["POST"])
def compose():
    # Quick concurrency check (semaphore inside thread is the real gate)
    # Count includes queued threads that haven't started work yet
    active_count = len(ACTIVE_COMPOSITIONS)
    if active_count >= MAX_CONCURRENT_COMPOSITIONS:
        return jsonify({"error": f"Too many concurrent compositions (max {MAX_CONCURRENT_COMPOSITIONS}). Please wait and try again."}), 429

    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Request body must be valid JSON"}), 400
    cleaned, validation_error = _validate_compose_input(data)
    if validation_error:
        return jsonify({"error": validation_error}), 400

    prompt = cleaned["prompt"]
    provider = cleaned["provider"]
    model = cleaned["model"]
    api_key = cleaned["api_key"]
    key_fifths = cleaned["key_fifths"]
    beats = cleaned["beats"]
    beat_type = cleaned["beat_type"]
    divisions = cleaned["divisions"]
    num_measures = cleaned["num_measures"]
    instruments_input = cleaned["instruments_input"]
    iterations = cleaned["iterations"]
    tempo = cleaned["tempo"]
    enriched_prompt = cleaned["enriched_prompt"]
    base_url = cleaned.get("base_url")

    log.info("=== COMPOSE REQUEST === provider=%s model=%s measures=%d iterations=%d tempo=%d instruments=%s enriched=%s prompt='%.80s...'",
             provider, model,
             num_measures, iterations, tempo, instruments_input,
             "yes" if enriched_prompt else "no", prompt)

    composition_id = str(uuid.uuid4())

    # Initialize progress entry immediately to avoid race conditions
    PROGRESS_STORE[composition_id] = {
        "stage": "starting", "iteration": 0, "total_iterations": iterations,
        "message": "Starting composition...", "_timestamp": time.time()
    }

    # Cancellation event for this composition
    cancel_event = threading.Event()

    def task():
        acquired = _composition_semaphore.acquire(blocking=False)
        if not acquired:
            PROGRESS_STORE[composition_id] = {
                "stage": "error",
                "error": "Too many concurrent compositions. Please try again later.",
                "message": "Server busy.",
                "_timestamp": time.time(),
            }
            ACTIVE_COMPOSITIONS.pop(composition_id, None)
            return

        try:
            result = compose_with_refinement(
                description=prompt,
                key_fifths=key_fifths,
                beats=beats,
                beat_type=beat_type,
                divisions=divisions,
                num_measures=num_measures,
                instruments_input=instruments_input,
                iterations=iterations,
                provider=provider,
                model=model,
                api_key=api_key,
                call_fn_ollama=call_ollama,
                call_fn_openrouter=call_openrouter,
                composition_id=composition_id,
                tempo=tempo,
                cancel_event=cancel_event,
                enriched_prompt=enriched_prompt,
                base_url=base_url,
            )

            if cancel_event.is_set():
                log.info("Composition %s was cancelled", composition_id)
                PROGRESS_STORE[composition_id] = {
                    "stage": "cancelled", "error": "Composition cancelled by user.",
                    "message": "Composition cancelled.",
                    "_timestamp": time.time(),
                }
                return

            if result.get("error"):
                log.error("Composition %s failed: %s", composition_id, result["error"])
                PROGRESS_STORE[composition_id] = {
                    "stage": "error", "error": result["error"],
                    "message": "Composition failed.",
                    "_timestamp": time.time(),
                }
            else:
                log.info("Composition %s complete: %d iterations, %d chars musicxml",
                         composition_id, result.get("iterations_completed", 0),
                         len(result.get("musicxml", "")))
                # notes_dict has tuple keys — not JSON-serializable.
                # Frontend only needs the compact notation string, not the dict.
                result.pop("notes_dict", None)
                PROGRESS_STORE[composition_id].update({
                    "status": "completed",
                    "result": result,
                    "_timestamp": time.time(),
                })
        except Exception as e:
            log.error("Composition %s exception: %s", composition_id, e, exc_info=True)
            PROGRESS_STORE[composition_id] = {
                "stage": "error", "error": str(e),
                "message": "Internal server error during composition.",
                "_timestamp": time.time(),
            }
        finally:
            _composition_semaphore.release()
            ACTIVE_COMPOSITIONS.pop(composition_id, None)

    thread = threading.Thread(target=task)
    ACTIVE_COMPOSITIONS[composition_id] = {"thread": thread, "cancelled": cancel_event}
    log.info("Starting composition thread id=%s", composition_id)
    thread.start()
    return jsonify({"composition_id": composition_id, "message": "Composition started in background."})


@app.route("/api/cancel/<composition_id>", methods=["POST"])
def cancel_composition(composition_id):
    """Cancel a running composition."""
    entry = ACTIVE_COMPOSITIONS.get(composition_id)
    if not entry:
        log.warning("Cancel request for unknown composition %s", composition_id)
        return jsonify({"error": "Composition not found or already completed"}), 404

    log.info("Cancelling composition %s", composition_id)
    entry["cancelled"].set()
    PROGRESS_STORE[composition_id] = {
        "stage": "cancelled", "error": "Composition cancelled by user.",
        "message": "Cancelling...",
        "_timestamp": time.time(),
    }
    return jsonify({"status": "cancelling", "composition_id": composition_id})


@app.route("/api/refine", methods=["POST"])
def refine():
    """Run an additional refinement pass on an existing composition."""
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Request body must be valid JSON"}), 400

    musicxml = data.get("musicxml", "")
    composition_text = data.get("composition_text", "")
    provider = data.get("provider", "openrouter")
    model = data.get("model", "") or "qwen/qwen3.6-35b-a3b"
    api_key = data.get("api_key", "")
    base_url = (data.get("base_url") or "").strip() or None

    # Validate and clamp integers
    try:
        key_fifths = max(-7, min(7, int(data.get("key_fifths", 0))))
        beats = max(1, min(16, int(data.get("beats", 4))))
        beat_type = int(data.get("beat_type", 4))
        if beat_type not in (2, 4, 8):
            beat_type = 4
        divisions = max(1, min(8, int(data.get("divisions", 2))))
        num_measures = max(4, min(64, int(data.get("num_measures", 16))))
        tempo = max(40, min(240, int(data.get("tempo", 100))))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid numeric parameter"}), 400

    instruments_input = data.get("instruments", ["piano"])

    log.info("=== REFINE REQUEST === provider=%s model=%s tempo=%d", provider, model, tempo)

    if not composition_text:
        return jsonify({"error": "No composition to refine"}), 400

    instruments = resolve_instruments(instruments_input)
    notes_dict = parse_compact_notation(composition_text, divisions=divisions, beats=beats, beat_type=beat_type)
    skeleton_xml = build_skeleton(
        title="Refined Composition", key_fifths=key_fifths, beats=beats,
        beat_type=beat_type, divisions=divisions, instruments=instruments, num_measures=num_measures,
        tempo=tempo
    )

    result = refine_existing(
        musicxml=musicxml, notes_dict=notes_dict, skeleton_xml=skeleton_xml,
        instruments=instruments, key_fifths=key_fifths, beats=beats,
        beat_type=beat_type, divisions=divisions, num_measures=num_measures,
        provider=provider, model=model, api_key=api_key,
        call_fn_ollama=call_ollama, call_fn_openrouter=call_openrouter,
        base_url=base_url
    )

    comp_id = result.get("composition_id", "")

    if result.get("error"):
        log.error("Refine failed: %s", result["error"])
        return jsonify({"error": result["error"]}), 500

    log.info("Refine complete: %d improvements applied", result.get("improvements_applied", 0))
    return jsonify({
        "musicxml": result["musicxml"],
        "composition_text": result["composition_text"],
        "instruments": instruments_input,
        "improvements_applied": result.get("improvements_applied", 0),
        "composition_id": comp_id,
    })


@app.route("/api/modify", methods=["POST"])
def modify():
    """Apply a user's targeted modification to an existing composition.

    Request body: {musicxml, composition_text, instruments, instruction,
                  key_fifths, beats, beat_type, num_measures, tempo,
                  provider, model, api_key, base_url}
    Returns: {musicxml, composition_text, instruments, improvements_applied, error}
    """
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Request body must be valid JSON"}), 400

    musicxml = data.get("musicxml", "")
    composition_text = data.get("composition_text", "")
    instruction = data.get("instruction", "").strip()
    if not instruction:
        return jsonify({"error": "No modification instruction provided"}), 400
    if not composition_text:
        return jsonify({"error": "No composition to modify"}), 400

    provider = data.get("provider", "openrouter")
    model = data.get("model", "") or "qwen/qwen3.6-35b-a3b"
    api_key = data.get("api_key", "")
    base_url = data.get("base_url", "") or None
    instruments_input = data.get("instruments", ["piano"])

    try:
        key_fifths = max(-7, min(7, int(data.get("key_fifths", 0))))
        beats = max(1, min(16, int(data.get("beats", 4))))
        beat_type = int(data.get("beat_type", 4))
        if beat_type not in (2, 4, 8):
            beat_type = 4
        divisions = max(1, min(8, int(data.get("divisions", 2))))
        num_measures = max(4, min(64, int(data.get("num_measures", 16))))
        tempo = max(40, min(240, int(data.get("tempo", 100))))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid numeric parameter"}), 400

    instruments = resolve_instruments(instruments_input)
    notes_dict = parse_compact_notation(composition_text, divisions=divisions, beats=beats, beat_type=beat_type)
    skeleton_xml = build_skeleton(
        title="Modified Composition", key_fifths=key_fifths, beats=beats,
        beat_type=beat_type, divisions=divisions, instruments=instruments, num_measures=num_measures,
        tempo=tempo
    )

    log.info("=== MODIFY REQUEST === provider=%s model=%s instruction='%.60s...'", provider, model, instruction)

    result = modify_composition(
        musicxml=musicxml, notes_dict=notes_dict, skeleton_xml=skeleton_xml,
        instruments=instruments_input,
        key_fifths=key_fifths, beats=beats, beat_type=beat_type,
        divisions=divisions, num_measures=num_measures,
        provider=provider, model=model, api_key=api_key,
        call_fn_ollama=call_ollama, call_fn_openrouter=call_openrouter,
        instruction=instruction, base_url=base_url,
        resolved_instruments=instruments,
    )

    if result.get("error"):
        log.error("Modify failed: %s", result["error"])
        return jsonify({"error": result["error"]}), 500

    log.info("Modify complete: %d modifications applied", result.get("improvements_applied", 0))
    return jsonify({
        "musicxml": result["musicxml"],
        "composition_text": result["composition_text"],
        "instruments": result.get("instruments", instruments_input),
        "improvements_applied": result.get("improvements_applied", 0),
    })


@app.route("/api/compose/progress/<composition_id>")
def compose_progress(composition_id):
    """Poll endpoint for composition progress."""
    status = PROGRESS_STORE.get(composition_id, {"stage": "unknown"})
    # Strip internal _timestamp from response
    clean = {k: v for k, v in status.items() if k != "_timestamp"}
    return jsonify(clean)


@app.route("/api/compose/stream/<composition_id>")
def compose_stream(composition_id):
    """SSE endpoint for real-time composition progress streaming."""
    from refinement import _register_sse, _unregister_sse, PROGRESS_STORE
    import queue as queue_mod
    import json as json_mod

    def generate():
        q = _register_sse(composition_id)
        try:
            # First, send the current state if already available
            current = PROGRESS_STORE.get(composition_id, {})
            if current:
                clean = {k: v for k, v in current.items() if k != "_timestamp"}
                yield f"data: {json_mod.dumps(clean)}\n\n"

            # Then stream new events
            while True:
                try:
                    entry = q.get(timeout=30)
                except queue_mod.Empty:
                    # Send keep-alive comment
                    yield ": keep-alive\n\n"
                    continue

                clean = {k: v for k, v in entry.items() if k != "_timestamp"}
                yield f"data: {json_mod.dumps(clean)}\n\n"

                # If composition is done or errored, close the stream
                if entry.get("stage") in ("done", "error"):
                    # Small sleep to ensure the event is flushed to the client
                    import time as _time
                    _time.sleep(0.1)
                    break
        finally:
            _unregister_sse(composition_id, q)

    return app.response_class(generate(), mimetype="text/event-stream",
                              headers={"Cache-Control": "no-cache",
                                       "X-Accel-Buffering": "no"})


@app.route("/api/ollama/models", methods=["GET"])
def ollama_models():
    """List available Ollama models."""
    try:
        resp = _http_session.get("http://localhost:11434/api/tags", timeout=5)
        resp.raise_for_status()
        data = resp.json()
        models = [m["name"] for m in data.get("models", [])]
        log.info("Ollama models: %s", ", ".join(models) if models else "(none)")
        return jsonify({"models": models})
    except requests.exceptions.RequestException:
        log.warning("Ollama not running — returning empty model list")
        return jsonify({"models": [], "error": "Ollama not running"})


@app.route("/api/config", methods=["GET"])
def get_config():
    """Return whether an API key is configured (without exposing the key itself)."""
    api_key = os.environ.get("API_KEY", "")
    return jsonify({"openrouter_api_key_configured": bool(api_key)})


@app.route("/api/test", methods=["POST"])
def test_connection():
    """Lightweight connection test — sends a tiny prompt to verify provider/model/key work."""
    data = request.get_json(silent=True) or {}
    provider = data.get("provider", "ollama")
    model = data.get("model", "")
    api_key = data.get("api_key", "")
    base_url = data.get("base_url", "")

    if not model:
        return jsonify({"ok": False, "error": "No model specified"}), 400

    # Send a minimal prompt to verify connectivity
    text, err = _dispatch_llm_call(
        provider, model, api_key,
        prompt='Respond with only the word "ok".',
        system_override="You are a connection test. Reply with exactly: ok",
        description="Connection test",
        base_url=base_url or None,
    )
    if err:
        return jsonify({"ok": False, "error": err})
    return jsonify({"ok": True, "response": (text or "").strip()[:200]})


# ---------------------------------------------------------------------------
# Prompt Enrichment — extract musical parameters from user description
# ---------------------------------------------------------------------------

ENRICHMENT_SYSTEM_PROMPT = """You extract musical parameters from a text description of a piece of music.
Output ONLY valid JSON with these fields:
- key: the key name as a note letter with optional accidental (e.g. "C", "G", "Bb", "F#"). null if not mentioned.
- mode: "major", "minor", or null if not mentioned.
- time_signature: as a string like "4/4", "3/4", "6/8", "7/8". null if not mentioned.
- tempo: a BPM number, or a tempo word like "allegro". null if not mentioned. If a word, also set tempo_word.
- tempo_word: the tempo word if a word was used, null otherwise.
- instruments: array of instrument names mentioned (e.g. ["piano", "violin", "cello"]). Empty array if none.
- style: musical style if mentioned (e.g. "jazz", "blues", "baroque", "romantic", "impressionist", "tango", "minimalist"). null if not mentioned.
- mood: mood or character (e.g. "gentle", "melancholic", "epic", "driving"). null if not mentioned.
- dynamics: dynamic level (e.g. "soft", "loud", "crescendo"). null if not mentioned.

IMPORTANT: Infer the key even from oblique references. "g minor" means key=G, mode=minor. 
"in Bb" means key=Bb, mode=null. If the key is ambiguous, use null.
Only include fields you are confident about. When in doubt, use null."""

KEY_TO_FIFTHS = {
    "Cb": -7, "Gb": -6, "Db": -5, "Ab": -4, "Eb": -3, "Bb": -2, "F": -1,
    "C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7,
}

TEMPO_WORD_MAP = {
    "largo": 55, "larghetto": 65, "adagio": 72, "andante": 85,
    "andantino": 90, "moderato": 105, "allegretto": 115, "allegro": 135,
    "vivace": 155, "presto": 175, "prestissimo": 195,
}

INSTRUMENT_ALIASES = {
    "piano": "piano", "pianoforte": "piano",
    "violin": "violin", "fiddle": "violin",
    "viola": "viola", "cello": "cello", "violoncello": "cello",
    "double bass": "bass", "contrabass": "bass", "bass": "bass",
    "flute": "flute", "oboe": "oboe", "clarinet": "clarinet", "bassoon": "bassoon",
    "horn": "horn", "french horn": "horn",
    "trumpet": "trumpet", "trombone": "trombone",
    "guitar": "guitar", "harp": "harp",
}

# Map normalized instrument names to ensemble presets
INSTRUMENT_TO_ENSEMBLE = {
    frozenset(["piano"]): "piano",
    frozenset(["violin", "viola", "cello"]): "string_trio",
    frozenset(["violin", "violin", "viola", "cello"]): "string_quartet",
    frozenset(["piano", "violin", "cello"]): "piano_trio",
    frozenset(["flute", "oboe", "clarinet", "bassoon", "horn"]): "wind_quintet",
}

ENRICHMENT_PROMPT_TEMPLATE = """Compose a {key_desc}piece{tempo_desc}{style_desc}.
{mood_line}{dynamics_line}
Instrumentation: {instruments_desc}.
{texture_line}
{form_line}"""


def _dispatch_llm_call(provider, model, api_key, prompt, system_override, description="", base_url=None):
    """Call the appropriate LLM provider. Returns (text, error) tuple."""
    if provider == "ollama":
        return call_ollama(prompt, model=model, system_override=system_override, description=description)
    elif provider == "openrouter":
        return call_openrouter(prompt, model=model, api_key=api_key, system_override=system_override, description=description)
    elif provider == "openai":
        return call_openai(prompt, model=model, api_key=api_key, system_override=system_override, description=description)
    elif provider == "anthropic":
        return call_anthropic(prompt, model=model, api_key=api_key, system_override=system_override, description=description)
    elif provider == "gemini":
        return call_gemini(prompt, model=model, api_key=api_key, system_override=system_override, description=description)
    elif provider == "groq":
        return call_groq(prompt, model=model, api_key=api_key, system_override=system_override, description=description)
    elif provider == "together":
        return call_together(prompt, model=model, api_key=api_key, system_override=system_override, description=description)
    elif provider == "custom":
        return call_custom(prompt, model=model, api_key=api_key, base_url=base_url, system_override=system_override, description=description)
    return None, f"Unknown provider: {provider}"


def _normalize_instrument_names(raw_names):
    """Normalize user-provided instrument names to our canonical set."""
    result = []
    for name in raw_names:
        low = name.lower().strip()
        if low in INSTRUMENT_ALIASES:
            result.append(INSTRUMENT_ALIASES[low])
        else:
            # Try partial match
            for alias, canonical in INSTRUMENT_ALIASES.items():
                if alias in low or low in alias:
                    result.append(canonical)
                    break
    return list(dict.fromkeys(result))  # deduplicate preserving order


def _best_ensemble_for_instruments(instruments):
    """Find the best matching ensemble preset for a set of instruments."""
    inst_set = frozenset(instruments)
    if inst_set in INSTRUMENT_TO_ENSEMBLE:
        return INSTRUMENT_TO_ENSEMBLE[inst_set]
    # Check subsets — if all instruments are covered by an ensemble, use it
    for preset_set, preset_name in INSTRUMENT_TO_ENSEMBLE.items():
        if inst_set.issubset(preset_set) and len(inst_set) >= 1:
            return preset_name
    # Check supersets — ensemble contains all requested instruments
    for preset_set, preset_name in INSTRUMENT_TO_ENSEMBLE.items():
        if preset_set.issubset(inst_set):
            return preset_name
    return None


@app.route("/api/enrich", methods=["POST"])
def enrich_prompt():
    """Extract musical parameters from user description and return enriched context.

    Uses a fast LLM call to extract structured parameters (key, tempo, instruments,
    style, mood) and produces an enriched description that resolves ambiguities.

    Request body: {prompt, provider, model, api_key, current_config: {key_fifths, beats, beat_type, tempo, instruments}}
    Returns: {extracted: {key, mode, time_signature, tempo, instruments, style, mood, dynamics},
             enriched_prompt: str, config_updates: {key_fifths, beats, beat_type, tempo, ensemble}}
    """
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Invalid or missing JSON body"}), 400

    prompt_text = data.get("prompt", "").strip()
    if not prompt_text:
        return jsonify({"error": "No prompt provided"}), 400

    provider = data.get("provider", "openrouter")
    model = data.get("model", "")
    api_key = data.get("api_key", "")
    base_url = data.get("base_url", "")
    current_config = data.get("current_config", {})

    # Make the enrichment LLM call
    enrichment_prompt = f"Description: {prompt_text}"
    log.info("Enrichment call: provider=%s model=%s prompt='%.60s...'", provider, model, prompt_text)

    text, error = _dispatch_llm_call(
        provider, model, api_key,
        prompt=enrichment_prompt,
        system_override=ENRICHMENT_SYSTEM_PROMPT,
        base_url=base_url or None,
    )

    if error:
        log.warning("Enrichment LLM call failed: %s", error)
        return jsonify({"error": error, "extracted": None, "enriched_prompt": prompt_text, "config_updates": {}})

    # Parse the JSON response
    extracted = {}
    try:
        # Strip potential markdown fences
        clean = text.strip()
        if clean.startswith("```"):
            clean = clean.split("\n", 1)[-1]
        if clean.endswith("```"):
            clean = clean.rsplit("```", 1)[0]
        if clean.startswith("```json"):
            clean = clean[7:]
        extracted = json.loads(clean.strip())
    except (json.JSONDecodeError, ValueError):
        log.warning("Enrichment response not valid JSON: %.200s", text[:200])
        return jsonify({"error": "Enrichment response was not valid JSON",
                        "raw": text[:500],
                        "extracted": None, "enriched_prompt": prompt_text, "config_updates": {}})

    log.info("Enrichment extracted: %s", extracted)

    # Build config updates based on extracted parameters vs current config
    config_updates = {}

    # Key detection
    key_name = extracted.get("key")
    mode = extracted.get("mode")
    if key_name:
        key_cap = key_name[0].upper() + key_name[1:] if len(key_name) > 1 else key_name.upper()
        # Handle "bb" -> "Bb", "f#" -> "F#"
        if len(key_name) >= 2 and key_name[1] in ('b', '#'):
            key_cap = key_name[0].upper() + key_name[1]
        fifths = KEY_TO_FIFTHS.get(key_cap)
        if fifths is not None:
            current_fifths = current_config.get("key_fifths")
            if current_fifths != fifths:
                config_updates["key_fifths"] = fifths
                config_updates["key_name"] = key_cap
                config_updates["mode"] = mode  # may be null

    # Time signature detection
    time_sig = extracted.get("time_signature")
    if time_sig and "/" in time_sig:
        parts = time_sig.split("/")
        try:
            beats = int(parts[0])
            beat_type = int(parts[1])
            current_beats = current_config.get("beats")
            current_bt = current_config.get("beat_type")
            if current_beats != beats or current_bt != beat_type:
                config_updates["beats"] = beats
                config_updates["beat_type"] = beat_type
        except (ValueError, IndexError):
            pass

    # Tempo detection
    tempo_val = extracted.get("tempo")
    tempo_word = extracted.get("tempo_word")
    if tempo_word and isinstance(tempo_word, str):
        mapped = TEMPO_WORD_MAP.get(tempo_word.lower())
        if mapped:
            config_updates["tempo"] = mapped
    elif isinstance(tempo_val, (int, float)) and tempo_val >= 30:
        current_tempo = current_config.get("tempo")
        if current_tempo != tempo_val:
            config_updates["tempo"] = int(tempo_val)

    # Instrument detection
    raw_instruments = extracted.get("instruments", [])
    if raw_instruments:
        normalized = _normalize_instrument_names(raw_instruments)
        if normalized:
            ensemble = _best_ensemble_for_instruments(normalized)
            config_updates["instruments"] = normalized
            if ensemble:
                config_updates["ensemble"] = ensemble

    # Build the enriched prompt text
    key_desc = ""
    if key_name:
        mode_str = f" {mode}" if mode else ""
        key_desc = f"{key_cap}{mode_str} "
    tempo_desc = ""
    if "tempo" in config_updates:
        tempo_desc = f" at ~{config_updates['tempo']} BPM"
    elif tempo_word:
        tempo_desc = f" ({tempo_word} tempo)"
    style = extracted.get("style")
    style_desc = f" in {style} style" if style else ""
    mood = extracted.get("mood")
    mood_line = f"Mood: {mood}. " if mood else ""
    dynamics = extracted.get("dynamics")
    dynamics_line = f"Dynamics: {dynamics}. " if dynamics else ""
    instruments_desc = ", ".join(raw_instruments) if raw_instruments else "as configured"
    texture_line = ""
    if style in ("romantic", "impressionist", "jazz", "blues"):
        texture_line = "Use idiomatic voicings and textures. "
    form_line = "Create musical phrases with clear structure. "

    enriched_text = ENRICHMENT_PROMPT_TEMPLATE.format(
        key_desc=key_desc, tempo_desc=tempo_desc, style_desc=style_desc,
        mood_line=mood_line, dynamics_line=dynamics_line,
        instruments_desc=instruments_desc,
        texture_line=texture_line, form_line=form_line,
    ).strip()

    # Prepend the enriched context, keep original
    full_enriched = f"ENRICHED CONTEXT:\n{enriched_text}\n\nOriginal request: {prompt_text}"

    return jsonify({
        "extracted": extracted,
        "enriched_prompt": full_enriched,
        "config_updates": config_updates,
    })


if __name__ == "__main__":
    log.info("Starting LLM to MusicXML Composer on http://127.0.0.1:5000")
    app.run(debug=False, port=5000, use_reloader=False)