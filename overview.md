# LLM to MusicXML Composer

A web application that uses Large Language Models to compose music from natural language descriptions, producing valid MusicXML with quarter-tone (microtonal) support.

## Architecture Overview

```
+--------------------+       +------------------------+
|     Browser        |       |      Flask Server      |
|  (index.html)      |       |        (app.py)         |
|                    |       |                         |
|  +-------------+   |       |  +------------------+   |
|  |   OSMD      |<--+-------+->| /api/compose     |   |
|  |  (render)   |   |  JSON |  +--------+---------+   |
|  +-------------+   |       |           |              |
|  +-------------+   |       |           v              |
|  | Web Audio   |   |       |  +------------------+   |
|  | (playback)  |   |       |  | Background Thread|   |
|  +------^------+   |       |  |                  |   |
|         |          |       |  |  compose_with_   |   |
|  +------+------+   |       |  |   refinement()  |   |
|  |   Settings   |   |       |  |                  |   |
|  |   Modal      |   |       |  |  1. Build skel   |   |
|  +-------------+   |       |  |  2. Call LLM     |   |
|                    |       |  |  3. Parse         |   |
+--------------------+       |  |  4. Critique      |       |
                             |  |  5. Improve       |   |
                             |  +--+------+--+------+   |
                             |     |      |  |          |
                             |     v      v  v          |
                             |  skeleton  prompts  notation|
                             |   .py      .py    _parser |
                             |                    .py      |
                             +-----------------------------+
                                      |              ^
                                      v              |
                              +-------+--------+     |
                              | OpenRouter API  |     |
                              | or Ollama Local |-----+
                              | (LLM inference) |
                              +-----------------+
```

## Composition Pipeline — Detailed Flow

```
 USER TYPES: "A sad piano piece in D minor, 4/4, 16 measures"
     |
     v
 +------------------+     +------------------+
 | Frontend gathers |     | Settings Modal   |
 | key, time sig,   |     | (provider, model,|
 | measures, tempo, |     |  API key)        |
 | instruments      |     +--------+---------+
 +--------+---------+              |
          |                        |
          v         POST /api/compose
 +--------+-------------------------+
 |           app.py                 |
 |  - Validates input params       |
 |  - Enforces concurrency limit   |
 |  - Creates composition_id       |
 |  - Spawns background thread     |
 |  - Returns id immediately       |
 +--------+-------------------------+
          |
          v  (background thread)
 +--------+---------------------------------------------+
 |           refinement.py: compose_with_refinement()   |
 |                                                      |
 |  1. BUILD SKELETON (skeleton.py)                     |
 |     - Creates MusicXML shell with <part>, <measure>, |
 |       <attributes>, and <!-- MEASURE_CONTENT -->      |
 |       placeholders for each part/measure               |
 |     - Sets key signature, time signature, clefs,      |
 |       tempo, divisions                                |
 |                                                      |
 |  2. CALL LLM — Compose (prompts.py)                  |
 |     - System prompt: format rules + relevant          |
 |       composition_skills sections (keyword-filtered)  |
 |     - User prompt: key, time, divisions, instruments, |
 |       description, few-shot example for piano         |
 |     - LLM returns compact notation lines              |
 |                                                      |
 |  3. PARSE (notation_parser.py)                       |
 |     - Lines like "P1 M1: C4/q &E3/q &G3/q ..."       |
 |       -> notes_dict {(part_id, meas): [note_dicts]}   |
 |     - Validates durations sum to correct total        |
 |       (beats * divisions * 4 // beat_type)             |
 |     - Auto-adds piano accompaniment if melody-only    |
 |                                                      |
 |  4. ITERATE (optional, 1-5 passes)                    |
 |     a. Convert notes_dict -> compact notation string   |
 |     b. Call LLM with CRITIQUE_SYSTEM_PROMPT           |
 |        -> LLM scores on 9 criteria                    |
 |     c. If improvements suggested, apply them         |
 |        -> LLM outputs IMPROVE lines                    |
 |     d. Parse IMPROVE lines, overwrite affected        |
 |        measures in notes_dict                         |
 |     e. Re-insert into skeleton -> fresh MusicXML       |
 |                                                      |
 |  5. FINALIZE                                         |
 |     - Insert notes into skeleton placeholders          |
 |     - Return {musicxml, composition_text, instruments} |
 +--------+---------------------------------------------+
          |
          v   (stored in PROGRESS_STORE)
 +--------+---------------------------------------------+
 |           app.py: task() completion                  |
 |   - Pops notes_dict (tuple keys, not JSON-safe)      |
 |   - Stores result in PROGRESS_STORE[id]              |
 +------------------------------------------------------+

 Meanwhile, frontend polls GET /api/compose/progress/<id> every 1s:
   {stage: "skeleton"} -> {stage: "composing"} -> ... -> {stage: "done", result: {...}}

 Polling caps at 5 minutes (POLL_MAX_DURATION_MS in frontend).
```

## Data Formats — Compact Notation

The LLM outputs a human-readable compact notation instead of raw XML, reducing tokens and errors:

```
P1 M1: C4/q E4/q G4/q C5/q          # Piano part, measure 1
P2 M1: C3/w                           # Cello part, measure 1
P1 M3: R/w                             # Whole-measure rest
P1 M4: C4/q &E4/q &G4/q C4/q          # Chord (C-E-G) then single C
P1 M5: E-0.5_4/q                      # Quarter-flat E (microtonal)
```

### Format Rules

- **Notes without alter**: `STEPOCTAVE/duration` (e.g., `C4/q`, `E5/h`)
- **Notes with alter**: `STEP[alter]_OCTAVE/duration` (e.g., `E-0.5_4/q`, `F+1_3/q`)
- **Alter values**: `+1`=sharp, `-1`=flat, `+0.5`=quarter-sharp, `-0.5`=quarter-flat, `+1.5`/`-1.5`=three-quarters
- **Duration types**: `w`=whole, `h`=half, `q`=quarter, `e8`=eighth, `s16`=16th
- **Dotted notes**: add `.` after type (e.g., `q.` = dotted quarter)
- **Rests**: `R/type` (e.g., `R/q`, `R/w`)
- **Chords**: prefix with `&` (e.g., `C4/q &E4/q &G4/q`)
- **Duration rule**: Every measure's note durations (excluding chord members) must sum to `beats * divisions * 4 // beat_type`

### Duration Totals by Time Signature (divisions=2)

| Time Sig | Total | Quarter | Eighth | Dotted Quarter |
|----------|-------|---------|--------|----------------|
| 2/4      | 4     | 2       | 1      | —              |
| 3/4      | 6     | 2       | 1      | 3              |
| 4/4      | 8     | 2       | 1      | 3              |
| 6/8      | 6     | 2       | 1      | 3              |
| 9/8      | 9     | 2       | 1      | 3              |
| 12/8     | 12    | 2       | 1      | 3              |

## MusicXML Generation Pipeline

```
 Compact Notation              MusicXML Skeleton
 "P1 M1: C4/q E4/q"           <part id="P1">
        |                       <measure number="1">
        v                         <!-- MEASURE_CONTENT_P1_1 -->
 notation_parser.py            </measure>
        |                     </part>
        v
 notes_dict                    insert_content()
 {                             replaces placeholders
   ("P1",1): [                   |
     {step:"C", octave:4,        v
      duration:2, type:"quarter"},  <note>
     {step:"E", octave:4,      <pitch><step>C</step>
      duration:2, type:"quarter"}    <octave>4</octave>
 ]                                    </pitch>
 }                                   <duration>2</duration>
                                   <type>quarter</type>
                                 </note>
                                 <note>...</note>
```

## File Structure

| File | Purpose |
|------|---------|
| `app.py` | Flask web server, API routes (`/api/compose`, `/api/refine`, `/api/cancel`, `/api/compose/progress`, `/api/ollama/models`, `/api/config`), LLM callers with keyword-filtered skill selection, input validation, concurrency limit (max 4), PROGRESS_STORE eviction (1hr stale cleanup), requests.Session pooling, JSON null-safe error handling |
| `prompts.py` | System/user prompt builders, format rules, few-shot examples, `total_per_measure` calculation |
| `composition_skills.py` | ~75KB music knowledge base for LLM (10 sections, keyword-filtered) |
| `skeleton.py` | MusicXML skeleton builder, note inserter (`insert_content`), instrument presets, `fifths_to_key_name`, `notes_dict_to_compact`, `<backup>`-based grand staff |
| `notation_parser.py` | Compact notation parser with duration validation/auto-fix, beam assignment (chord-aware), auto-accompaniment for monophonic piano measures, `_duration_to_dots` |
| `refinement.py` | Iterative critique-and-improve pipeline, `PROGRESS_STORE` with timestamps for eviction, `cancel_event` support, `refine_existing` for additional passes |
| `templates/index.html` | Single-page frontend — settings modal, OSMD rendering, Web Audio playback engine, elapsed timer, progress polling |
| `static/style.css` | Dark-themed responsive UI with modal, playback controls (volume/tempo sliders, loop, seek bar), breakpoints at 768px and 480px |
| `requirements.txt` | Python dependencies: flask, requests, python-dotenv |
| `.env` | Environment config: `API_KEY` (OpenRouter), `OPENROUTER_MODEL`, `FLASK_PORT` |

## Technology Stack

- **Backend**: Python 3, Flask
- **Frontend**: Vanilla HTML/CSS/JS (no framework)
- **LLM Providers**: OpenRouter (cloud) or Ollama (local)
- **Sheet Music**: OpenSheetMusicDisplay (OSMD) v1.5.0
- **Audio**: Web Audio API (browser-native, no MIDI required)
- **Music Output**: MusicXML 4.0 Partwise

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Serve frontend |
| `/api/compose` | POST | Start composition in background thread, returns composition_id. Input validated: key_fifths -7..7, beats 1..16, beat_type {2,4,8}, num_measures 4..64, tempo 40..240, iterations 1..5 |
| `/api/refine` | POST | Run one refinement pass on existing composition. Same input validation as compose |
| `/api/compose/progress/<id>` | GET | Poll composition progress (stages: skeleton -> composing -> parsing -> critiquing -> improving -> done). Frontend caps polling at 5 minutes |
| `/api/cancel/<id>` | POST | Cancel a running composition |
| `/api/ollama/models` | GET | List local Ollama models |
| `/api/config` | GET | Check if OpenRouter API key is configured (returns `{openrouter_api_key_configured: bool}`, never exposes the key) |

### Compose Request Body

```json
{
  "prompt": "Compose a piano piece in D minor",
  "provider": "openrouter",
  "model": "qwen/qwen3.6-35b-a3b",
  "api_key": "sk-or-...",
  "key_fifths": -1,
  "beats": 4,
  "beat_type": 4,
  "divisions": 2,
  "num_measures": 16,
  "instruments": ["piano"],
  "iterations": 2,
  "tempo": 100
}
```

### Progress Response (polling)

```json
{
  "stage": "composing",
  "iteration": 1,
  "total_iterations": 2,
  "message": "Composing initial piece (1/2)..."
}
```

Stages: `skeleton` -> `composing` -> `parsing` -> `critiquing` -> `improving` -> `done` (or `error` / `cancelled`)

### Compose Result (stage="done")

```json
{
  "stage": "done",
  "status": "completed",
  "result": {
    "musicxml": "<?xml ...>",
    "composition_text": "P1 M1: C4/q ...",
    "instruments": [...],
    "iterations_completed": 2,
    "key_fifths": -1,
    "beats": 4,
    "beat_type": 4,
    "divisions": 2,
    "num_measures": 16,
    "tempo": 100
  }
}
```

## Security & Robustness

- **API key protection**: `/api/config` returns only a boolean, never the actual key
- **Input validation**: All numeric parameters clamped to safe ranges (e.g., key_fifths -7..7, tempo 40..240)
- **Concurrency limit**: Max 4 simultaneous compositions (semaphore + 429 response)
- **PROGRESS_STORE eviction**: Background thread removes entries older than 1 hour
- **Connection pooling**: `requests.Session()` reused for all outbound HTTP
- **JSON error handling**: Global exception handler for API routes; `request.get_json(silent=True)` with `if data is None` check on `/api/compose` and `/api/refine` — returns 400 for non-JSON or missing body while correctly accepting empty JSON `{}`
- **Polling timeout**: Frontend stops polling after 5 minutes
- **Graceful cancellation**: `threading.Event` checked at every pipeline step

## Instrument Presets

| Instrument | Clef | Range | MIDI Program | Notes |
|-----------|------|-------|-------------|-------|
| Piano | G+F (grand staff) | A0-C8 | 1 | Two staves, auto-split at B3 |
| Violin | G | G3-E7 | 41 | Open strings: G3, D4, A4, E5 |
| Viola | C (alto) | C3-E6 | 42 | Mid-range |
| Cello | F | C2-C6 | 43 | Bass clef |
| Double Bass | F | E1-G4 | 44 | Sounds octave lower |
| Flute | G | C4-C7 | 74 | |
| Oboe | G | Bb3-A6 | 69 | |
| Clarinet | G | D3-Bb6 | 72 | |
| Bassoon | F | Bb1-Eb5 | 71 | |
| Trumpet | G | E3-C6 | 57 | |
| Horn in F | G | Bb1-F5 | 61 | Sounds P5 lower |
| Guitar | G | E2-E6 | 25 | Sounds octave lower |

## Ensemble Presets

| Ensemble | Instruments |
|----------|------------|
| Piano | Piano |
| String Quartet | Violin, Violin, Viola, Cello |
| Piano Trio | Piano, Violin, Cello |
| Wind Quintet | Flute, Oboe, Clarinet, Bassoon, Horn |
| String Trio | Violin, Viola, Cello |

## Composition Skills Reference

The `composition_skills.py` module contains 10 major sections (~16K tokens full, ~8K filtered):

1. **Instrument-Specific Notation Rules** — Clefs, ranges, idiomatic writing for 14 instruments
2. **Harmony and Tonal Centers** — Circle of fifths, diatonic chords, secondary dominants, modal interchange, extended chords, suspensions, Neapolitan, augmented 6ths, chromatic mediants
3. **Counterpoint and Voice Leading** — 5 species counterpoint, parallel motion rules, tendency tone resolution, doubling rules
4. **Maqam and Microtonal Systems** — Arabic maqamat (Rast, Bayati, Hijaz, Kurd, Segah, etc.), Turkish makamlar, Persian dastgah, modulations, ornamentation
5. **Musical Form and Structure** — Phrase structure, period forms, binary/ternary/sonata/rondo, theme and variations, fugue, song forms, cadence types
6. **Thematic Development** — Repetition, sequence, inversion, retrograde, fragmentation, augmentation/diminution
7. **Rhythm and Meter** — Simple/compound/odd meters, syncopation, hemiola, polyrhythm, swing, rhythmic cells
8. **Dynamics and Articulation** — Phrasing through grouping, density mapping, breath/rest placement
9. **Style-Specific Guides** — Classical, Romantic, Baroque, Jazz, Minimalist, Film Scoring, Arabic/Turkish Traditional
10. **Common Mistakes** — Melodic, harmonic, structural, and microtonal errors with bad/good examples

The `select_relevant_skills()` function filters sections by keywords from the user's prompt, keeping within a token budget.

## Playback System

The Web Audio API synthesizer provides real-time playback of parsed MusicXML:

- **Multi-oscillator timbre**: 4-5 oscillators per voice with harmonic partials for realistic instrument sounds
  - Piano: triangle + sine harmonics (warm, percussive decay)
  - Strings: sawtooth + sine (rich, sustained)
  - Winds: sine + triangle (pure, light)
  - Brass: sawtooth + square (bright, powerful)
  - Bass: triangle + sine (deep, sustained)
  - Plucked: triangle + sine (short decay)
- **Dynamics from MusicXML**: Reads `<velocity>`, `<direction>` (pp through fff), `<accent>`, `<staccato>`, `<fermata>` markings for expressive playback
- **ADSR envelopes**: Per-instrument attack/decay/sustain/release settings
- **Filter envelopes**: Exponential ramp per note for timbre shaping
- **Vibrato**: Delayed-onset LFO per note (strings/winds/brass only, not piano/plucked)
- **Sustain pedal**: Parses `<pedal>` elements, holds notes until release
- **Convolver reverb**: Generated impulse response (2s decay, brighter early reflections at 80ms)
- **Stereo panning**: Staff-aware (bass staff = left, treble staff = right)
- **Microtonal support**: Fractional alter values: `440 * 2^((midi-69+alter)/12)`
- **`<backup>`/`<forward>` handling**: Correctly advances time cursor for multi-voice/multi-staff MusicXML
- **Dynamics compressor**: -18dB threshold, 6:1 ratio for consistent output levels
- **Playback controls**: Volume slider (0-100%), tempo slider (25-200%), loop toggle, seekable progress bar
- **Graceful stop**: 30ms fade-out to avoid clicks

## Frontend Features

- **Settings modal**: Provider/model/API key selection, persisted in localStorage
- **Elapsed timer**: Shows live duration next to progress messages (e.g., "Composing... 2:15")
- **Stop button**: Cancels running compositions via `/api/cancel/<id>`
- **Responsive layout**: Flexbox-based, adapts at 768px and 480px breakpoints
- **Ensemble presets**: Quick-select instrument combinations (Piano, String Quartet, etc.)
- **OSMD rendering**: Zoom control with error-handled re-render
- **MusicXML download**: One-click save via blob download, auto-revoke ObjectURL

## Running

```bash
pip install -r requirements.txt
python app.py
# Open http://localhost:5000
```

For Ollama support, ensure Ollama is running on `localhost:11434`. For OpenRouter, set `API_KEY` in `.env`.