"""Iterative refinement loop for music composition.

Composes initial music, then iteratively critiques and improves it
using the LLM's own feedback.
"""

import re
import logging
import time
import uuid
from prompts import get_composition_system_prompt, CRITIQUE_SYSTEM_PROMPT
from prompts import build_composition_prompt, build_critique_prompt
from notation_parser import parse_compact_notation, add_piano_accompaniment
from skeleton import build_skeleton, insert_content, notes_dict_to_compact, resolve_instruments, fifths_to_key_name

log = logging.getLogger("llm_composer")

# Progress store for polling — app.py evicts stale entries via _timestamp
PROGRESS_STORE = {}

# SSE listener queues — one Queue per composition_id, multiple listeners possible
_SSE_QUEUES = {}

def _push_sse(composition_id, entry):
    """Push a progress update to all SSE listener queues for this composition."""
    queues = _SSE_QUEUES.get(composition_id, [])
    # Clean out closed queues
    alive = []
    for q in queues:
        try:
            q.put_nowait(entry)
            alive.append(q)
        except Exception:
            pass  # queue full or closed — drop it
    if alive:
        _SSE_QUEUES[composition_id] = alive

def _register_sse(composition_id):
    """Register a new SSE listener queue; returns the queue."""
    import queue
    q = queue.Queue(maxsize=100)
    _SSE_QUEUES.setdefault(composition_id, []).append(q)
    return q

def _unregister_sse(composition_id, q):
    """Remove an SSE listener queue when the client disconnects."""
    queues = _SSE_QUEUES.get(composition_id, [])
    if q in queues:
        queues.remove(q)
    if not queues and composition_id in _SSE_QUEUES:
        del _SSE_QUEUES[composition_id]


def _set_progress(composition_id, **kwargs):
    """Helper to update PROGRESS_STORE with a timestamp for eviction.

    Also pushes the update to any SSE listener queues for real-time streaming.
    """
    entry = PROGRESS_STORE.get(composition_id, {})
    entry.update(kwargs, _timestamp=time.time())
    PROGRESS_STORE[composition_id] = entry

    # Push to SSE listener queues
    _push_sse(composition_id, entry)


def _call_llm(system_prompt, user_prompt, provider, model, api_key, call_fn_ollama, call_fn_openrouter, cancel_event=None, base_url=None):
    """Call the appropriate LLM provider. Returns (text, error) tuple.

    Checks cancel_event before calling; if set, returns (None, 'Cancelled').
    """
    if cancel_event and cancel_event.is_set():
        return None, "Cancelled by user"
    if provider == "ollama":
        return call_fn_ollama(user_prompt, model, system_override=system_prompt)
    elif provider == "openrouter":
        return call_fn_openrouter(user_prompt, model, api_key, system_override=system_prompt)
    elif provider == "openai":
        from app import call_openai
        return call_openai(user_prompt, model=model, api_key=api_key, system_override=system_prompt)
    elif provider == "anthropic":
        from app import call_anthropic
        return call_anthropic(user_prompt, model=model, api_key=api_key, system_override=system_prompt)
    elif provider == "gemini":
        from app import call_gemini
        return call_gemini(user_prompt, model=model, api_key=api_key, system_override=system_prompt)
    elif provider == "groq":
        from app import call_groq
        return call_groq(user_prompt, model=model, api_key=api_key, system_override=system_prompt)
    elif provider == "together":
        from app import call_together
        return call_together(user_prompt, model=model, api_key=api_key, system_override=system_prompt)
    elif provider == "custom":
        from app import call_custom
        return call_custom(user_prompt, model=model, api_key=api_key, base_url=base_url, system_override=system_prompt)
    else:
        return None, f"Unknown provider: {provider}"


def _parse_improvements(text):
    """Parse IMPROVE P{n} M{m}: {notes} lines from critique response."""
    improvements = {}
    for line in text.strip().split("\n"):
        line = line.strip()
        match = re.search(r"IMPROVE\s+P(\d+)\s+M(\d+):\s*(.+)$", line, re.IGNORECASE)
        if match:
            part_id = f"P{match.group(1)}"
            measure_num = int(match.group(2))
            notation_text = match.group(3).strip()
            improvements[(part_id, measure_num)] = notation_text
    return improvements


def compose_with_refinement(
    description,
    key_fifths=0,
    beats=4,
    beat_type=4,
    divisions=2,
    num_measures=16,
    instruments_input=None,
    iterations=1,
    provider="openrouter",
    model="qwen/qwen3.6-35b-a3b",
    api_key="",
    call_fn_ollama=None,
    call_fn_openrouter=None,
    composition_id=None,
    tempo=100,
    cancel_event=None,
    enriched_prompt=None,
    base_url=None,
):
    """Main composition pipeline with iterative refinement.

    Returns dict with: musicxml, notes_dict, composition_text, skeleton_xml,
                        iterations_completed, error (if any)
    """
    if composition_id is None:
        composition_id = str(uuid.uuid4())

    if instruments_input is None:
        instruments_input = ["piano"]

    instruments = resolve_instruments(instruments_input)

    # Check for cancellation
    if cancel_event and cancel_event.is_set():
        return {"error": "Cancelled by user", "musicxml": None}

    # Step 1: Build skeleton
    log.info("[%s] Step 1: Building score skeleton (key=%d, %d/%d, %d measures, tempo=%d)",
             composition_id[:8], key_fifths, beats, beat_type, num_measures, tempo)
    _set_progress(composition_id,
                  stage="skeleton", iteration=0, total_iterations=iterations,
                  message="Building score skeleton...")

    skeleton_xml = build_skeleton(
        title=f"Composition in {fifths_to_key_name(key_fifths)}",
        composer="LLM Composer",
        key_fifths=key_fifths,
        beats=beats,
        beat_type=beat_type,
        divisions=divisions,
        instruments=instruments,
        num_measures=num_measures,
        tempo=tempo,
    )

    if cancel_event and cancel_event.is_set():
        return {"error": "Cancelled by user", "musicxml": None}

    # Step 2: Initial composition
    log.info("[%s] Step 2: Composing initial piece (provider=%s, model=%s)",
             composition_id[:8], provider, model)
    _set_progress(composition_id,
                  stage="composing", iteration=1, total_iterations=iterations,
                  message=f"Composing initial piece (1/{iterations})...")

    user_prompt = build_composition_prompt(
        description, instruments, key_fifths, beats, beat_type, divisions, num_measures
    )

    # If enrichment provided, prepend enriched context to user prompt
    effective_description = description
    if enriched_prompt:
        user_prompt = enriched_prompt + "\n\n" + user_prompt
        effective_description = enriched_prompt

    # FIX: pass the effective description so skill filtering works
    system_prompt = get_composition_system_prompt(
        use_full_skills=True,
        description=effective_description,
        instruments=instruments,
        filter_skills=True,
    )

    log.info("[%s] Sending to LLM: system_prompt=%d chars, user_prompt=%d chars",
             composition_id[:8], len(system_prompt), len(user_prompt))

    result, error = _call_llm(
        system_prompt, user_prompt, provider, model, api_key,
        call_fn_ollama, call_fn_openrouter, cancel_event, base_url=base_url
    )

    if cancel_event and cancel_event.is_set():
        return {"error": "Cancelled by user", "musicxml": None}

    if error or result is None:
        return {"error": error or "No response from LLM", "musicxml": None}

    log.info("[%s] LLM returned %d chars", composition_id[:8], len(result))

    # Step 3: Parse compact notation
    _set_progress(composition_id,
                  stage="parsing", iteration=1, total_iterations=iterations,
                  message="Parsing composition...")

    notes_dict = parse_compact_notation(result, divisions=divisions, beats=beats, beat_type=beat_type)
    log.info("[%s] Parsed %d note entries", composition_id[:8], len(notes_dict))

    # Step 3b: Auto-add piano accompaniment if the LLM produced single-voice output
    notes_dict = add_piano_accompaniment(notes_dict, instruments, key_fifths, divisions)

    # Step 4: Insert content into skeleton
    _set_progress(composition_id,
                  stage="assembling", iteration=1, total_iterations=iterations,
                  message="Assembling score...")
    musicxml = insert_content(skeleton_xml, notes_dict, divisions, key_fifths, instruments)
    log.info("[%s] Generated MusicXML: %d chars", composition_id[:8], len(musicxml))

    # Step 5: Iterative refinement (iterations > 1 means additional critique passes)
    for i in range(2, iterations + 1):
        if cancel_event and cancel_event.is_set():
            log.info("[%s] Cancelled during iteration %d", composition_id[:8], i)
            return {"error": "Cancelled by user", "musicxml": None}

        log.info("[%s] Step 5: Critique iteration %d/%d", composition_id[:8], i, iterations)
        _set_progress(composition_id,
                      stage="critiquing", iteration=i, total_iterations=iterations,
                      message=f"Analyzing composition (iteration {i}/{iterations})...")

        # Convert current notes back to compact notation for critique
        composition_text = notes_dict_to_compact(notes_dict, instruments, num_measures, divisions)

        critique_prompt = build_critique_prompt(
            composition_text, instruments, key_fifths, beats, beat_type, divisions
        )

        critique_result, critique_error = _call_llm(
            CRITIQUE_SYSTEM_PROMPT, critique_prompt, provider, model, api_key,
            call_fn_ollama, call_fn_openrouter, cancel_event, base_url=base_url
        )

        if cancel_event and cancel_event.is_set():
            return {"error": "Cancelled by user", "musicxml": None}

        if critique_error or critique_result is None:
            log.warning("[%s] Critique failed at iteration %d: %s — keeping existing composition",
                        composition_id[:8], i, critique_error or "empty response")
            continue

        improvements = _parse_improvements(critique_result)
        if not improvements:
            log.info("[%s] No improvements suggested at iteration %d", composition_id[:8], i)
            continue

        log.info("[%s] Applying %d improvements at iteration %d",
                 composition_id[:8], len(improvements), i)
        _set_progress(composition_id,
                      stage="improving", iteration=i, total_iterations=iterations,
                      message=f"Applying {len(improvements)} improvements (iteration {i}/{iterations})...")

        # Apply improvements: re-parse only the improved measures
        for (part_id, measure_num), notation_text in improvements.items():
            parsed = parse_compact_notation(
                f"{part_id} M{measure_num}: {notation_text}",
                divisions=divisions, beats=beats, beat_type=beat_type
            )
            for key, value in parsed.items():
                notes_dict[key] = value

        # Re-insert into skeleton
        musicxml = insert_content(skeleton_xml, notes_dict, divisions, key_fifths, instruments)

    _set_progress(composition_id,
                  stage="done", iteration=iterations, total_iterations=iterations,
                  message="Composition complete!")

    composition_text = notes_dict_to_compact(notes_dict, instruments, num_measures, divisions)

    return {
        "musicxml": musicxml,
        "notes_dict": notes_dict,
        "composition_text": composition_text,
        "skeleton_xml": skeleton_xml,
        "iterations_completed": iterations,
        "instruments": instruments,
        "key_fifths": key_fifths,
        "beats": beats,
        "beat_type": beat_type,
        "divisions": divisions,
        "num_measures": num_measures,
        "tempo": tempo,
        "error": None,
    }


def refine_existing(musicxml, notes_dict, skeleton_xml, instruments,
                    key_fifths, beats, beat_type, divisions, num_measures,
                    provider, model, api_key,
                    call_fn_ollama, call_fn_openrouter,
                    composition_id=None, base_url=None):
    """Run one refinement pass on an existing composition.

    Takes the current notes_dict and skeleton, critiques, and improves.
    """
    if composition_id is None:
        composition_id = str(uuid.uuid4())

    log.info("[%s] Refine: starting critique pass", composition_id[:8])
    _set_progress(composition_id,
                  stage="critiquing", iteration=1, total_iterations=1,
                  message="Analyzing composition for improvements...")

    composition_text = notes_dict_to_compact(notes_dict, instruments, num_measures, divisions)

    critique_prompt = build_critique_prompt(
        composition_text, instruments, key_fifths, beats, beat_type, divisions
    )

    critique_result, critique_error = _call_llm(
        CRITIQUE_SYSTEM_PROMPT, critique_prompt, provider, model, api_key,
        call_fn_ollama, call_fn_openrouter, base_url=base_url
    )

    if critique_error or critique_result is None:
        log.error("[%s] Refine critique failed: %s", composition_id[:8], critique_error or "empty response")
        return {"error": critique_error or "No response from LLM", "musicxml": musicxml}

    improvements = _parse_improvements(critique_result)
    if not improvements:
        log.info("[%s] No improvements suggested — composition already good", composition_id[:8])
        _set_progress(composition_id,
                      stage="done", iteration=1, total_iterations=1,
                      message="No improvements suggested — composition is already good!")
        return {
            "musicxml": musicxml, "notes_dict": notes_dict,
            "composition_text": composition_text,
            "improvements_applied": 0, "error": None,
            "composition_id": composition_id
        }

    log.info("[%s] Refine: applying %d improvements", composition_id[:8], len(improvements))
    _set_progress(composition_id,
                  stage="improving", iteration=1, total_iterations=1,
                  message=f"Applying {len(improvements)} improvements...")

    for (part_id, measure_num), notation_text in improvements.items():
        parsed = parse_compact_notation(
            f"{part_id} M{measure_num}: {notation_text}",
            divisions=divisions, beats=beats, beat_type=beat_type
        )
        for key, value in parsed.items():
            notes_dict[key] = value

    musicxml = insert_content(skeleton_xml, notes_dict, divisions, key_fifths, instruments)
    composition_text = notes_dict_to_compact(notes_dict, instruments, num_measures, divisions)

    _set_progress(composition_id,
                  stage="done", iteration=1, total_iterations=1,
                  message=f"Applied {len(improvements)} improvements!")

    return {
        "musicxml": musicxml, "notes_dict": notes_dict,
        "composition_text": composition_text,
        "improvements_applied": len(improvements), "error": None,
        "composition_id": composition_id
    }

def modify_composition(musicxml, notes_dict, skeleton_xml, instruments,
                       key_fifths, beats, beat_type, divisions, num_measures,
                       provider, model, api_key,
                       call_fn_ollama, call_fn_openrouter,
                       instruction, composition_id=None, base_url=None,
                       resolved_instruments=None):
    """Apply a user's targeted modification instruction to an existing composition.

    The instruction is sent to the LLM which returns IMPROVE lines for
    the measures that need to change. This is the conversational iteration path.

    Args:
        instruments: list of instrument name strings (e.g. ["piano", "violin"])
        resolved_instruments: list of resolved instrument dicts from resolve_instruments(),
            used for notes_dict_to_compact and skeleton building.
    """
    from prompts import MODIFY_SYSTEM_PROMPT, build_modify_prompt

    if composition_id is None:
        composition_id = str(uuid.uuid4())

    # Use resolved instruments for notation operations, string names for prompt
    inst_for_notation = resolved_instruments if resolved_instruments else instruments

    log.info("[%s] Modify: instruction='%.80s'", composition_id[:8], instruction)
    _set_progress(composition_id,
                  stage="modifying", iteration=1, total_iterations=1,
                  message="Applying your modification...")

    composition_text = notes_dict_to_compact(notes_dict, inst_for_notation, num_measures, divisions)
    modify_prompt = build_modify_prompt(
        composition_text, instruments, key_fifths, beats, beat_type, divisions, instruction
    )

    modify_result, modify_error = _call_llm(
        MODIFY_SYSTEM_PROMPT, modify_prompt, provider, model, api_key,
        call_fn_ollama, call_fn_openrouter, base_url=base_url
    )

    if modify_error or modify_result is None:
        log.error("[%s] Modify call failed: %s", composition_id[:8], modify_error or "empty")
        _set_progress(composition_id, stage="done", message="Modification failed.")
        return {"error": modify_error or "No response from LLM", "musicxml": musicxml}

    improvements = _parse_improvements(modify_result)
    if not improvements:
        log.info("[%s] Modify: no changes suggested for instruction", composition_id[:8])
        _set_progress(composition_id,
                      stage="done", iteration=1, total_iterations=1,
                      message="No changes needed for that instruction.")
        return {
            "musicxml": musicxml, "notes_dict": notes_dict,
            "composition_text": composition_text,
            "improvements_applied": 0, "error": None,
            "instruments": instruments
        }

    # Handle REMOVE directives – remove all notes for that part
    remove_parts = set()
    for (part_id, measure_num), notation_text in improvements.items():
        if notation_text.strip().upper() == "REMOVE":
            remove_parts.add(part_id)

    # Apply improvements (skip REMOVE entries which are handled separately)
    applied = 0
    for (part_id, measure_num), notation_text in improvements.items():
        if notation_text.strip().upper() == "REMOVE":
            # Delete all notes for this part+measure
            keys_to_remove = [k for k in notes_dict if k[0] == part_id and k[1] == measure_num]
            for k in keys_to_remove:
                del notes_dict[k]
            applied += 1
        else:
            parsed = parse_compact_notation(
                f"{part_id} M{measure_num}: {notation_text}",
                divisions=divisions, beats=beats, beat_type=beat_type
            )
            for key, value in parsed.items():
                notes_dict[key] = value
            applied += 1

    # If entire parts are being removed (all measures say REMOVE), clean up
    for part_id in remove_parts:
        keys_to_del = [k for k in notes_dict if k[0] == part_id]
        for k in keys_to_del:
            del notes_dict[k]

    # Rebuild instruments list if parts were added
    all_parts = set()
    for (part_id, _), _ in improvements.items():
        try:
            all_parts.add(int(part_id[1:]))
        except (ValueError, IndexError):
            pass
    if all_parts:
        max_needed = max(all_parts)
        # Try to extract instrument names from the user's instruction
        # e.g. "add flute" → flute, "add a oboe part" → oboe
        from app import INSTRUMENT_ALIASES
        inst_words = re.findall(r'\b\w+\b', instruction.lower())
        mentioned_instruments = []
        for word in inst_words:
            if word in INSTRUMENT_ALIASES and word not in instruments:
                mentioned_instruments.append(INSTRUMENT_ALIASES[word])

        while len(instruments) < max_needed:
            # Prefer instruments mentioned in the instruction that aren't already present
            if mentioned_instruments:
                instruments.append(mentioned_instruments.pop(0))
            else:
                # Fallback defaults for new parts
                extra_defaults = ["flute", "oboe", "clarinet", "horn", "trumpet", "guitar"]
                next_idx = len(instruments) - len([i for i in instruments if i in INSTRUMENT_ALIASES])
                default = extra_defaults[next_idx % len(extra_defaults)] if next_idx < len(extra_defaults) else "piano"
                instruments.append(default)

    # Rebuild skeleton with potentially updated instruments
    resolved = resolve_instruments(instruments)
    skeleton_xml = build_skeleton(
        title="Modified Composition", key_fifths=key_fifths, beats=beats,
        beat_type=beat_type, divisions=divisions, instruments=resolved,
        num_measures=num_measures, tempo=100
    )

    musicxml = insert_content(skeleton_xml, notes_dict, divisions, key_fifths, resolved)
    composition_text = notes_dict_to_compact(notes_dict, resolved, num_measures, divisions)

    _set_progress(composition_id,
                  stage="done", iteration=1, total_iterations=1,
                  message=f"Applied {applied} modification(s)!")

    return {
        "musicxml": musicxml, "notes_dict": notes_dict,
        "composition_text": composition_text,
        "improvements_applied": applied, "error": None,
        "instruments": [inst for inst in instruments]
    }
