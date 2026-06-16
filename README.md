# text-to-musicxml

A web app that turns natural-language prompts into MusicXML. Type something like *"a sad piano piece in D minor, 4/4, 16 measures"*, pick an instrument, and an LLM composes a piece with quarter-tone support, renders it in the browser via OSMD, and plays it back.

The composition loop runs iteratively: build a skeleton → ask the LLM to fill it → parse → critique → improve. You can also refine an existing piece in place.

## Run it

```
pip install -r requirements.txt
cp .env.example .env   # add your API key
python app.py          # serves on http://localhost:5000
```

The app reads `API_KEY` from `.env`. It works with OpenRouter (any model) or a local Ollama server — see `app.py` for the URL.

## What you get

- **Natural-language composition** — describe the piece, get MusicXML
- **Quarter-tone (microtonal) support** — the parser and renderer understand 24-EDO
- **Iterative refinement** — the LLM critiques and improves its own output across multiple passes
- **In-browser rendering** — OpenSheetMusicDisplay (OSMD) draws the score as it arrives
- **Web Audio playback** — preview what was composed without leaving the page

## Files

```
app.py                  # Flask server, /api/compose, /api/refine endpoints
skeleton.py             # builds the empty score framework (parts, measures, time/key sigs)
prompts.py              # system + user prompts for composition and critique
notation_parser.py      # LLM output → MusicXML
refinement.py           # multi-pass compose → critique → improve loop
composition_skills.py   # music-theory helpers used by the LLM (chords, scales, etc.)
templates/index.html    # UI
static/style.css        # UI
examples/               # sample MusicXML outputs
```

## Architecture

```
Browser  ──>  Flask  ──>  background thread
   ^                          │
   │                          ├─ skeleton (empty score)
   │                          ├─ prompts (system + user)
   │                          └─ LLM (OpenRouter / Ollama)
   │                                  │
   └──────── OSMD + Web Audio  <──────┴─ notation_parser (MusicXML)
```

The composition happens in a background thread so the UI stays responsive while the LLM is thinking. Progress is streamed back to the browser.

## API key

The app expects `API_KEY` in the environment (loaded from `.env`). It uses OpenRouter by default, so any model available there works. To use a local model, point the LLM URL at your Ollama server.

Never commit your real `.env`. The included `.env.example` is a placeholder only.

## License

MIT. See [LICENSE](LICENSE).
