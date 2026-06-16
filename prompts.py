"""System prompts and prompt builders for LLM composition and critique."""

try:
    from composition_skills import COMPOSITION_SKILLS, select_relevant_skills
except ImportError:
    COMPOSITION_SKILLS = ""
    def select_relevant_skills(description, instruments=None, max_tokens_estimate=8000):
        return ""

from skeleton import fifths_to_key_name

# ---------------------------------------------------------------------------
# Core format rules — always included, ~2K tokens
# ---------------------------------------------------------------------------
FORMAT_RULES = """OUTPUT FORMAT — COMPACT NOTATION:
Each line: P{part_number} M{measure_number}: {notes}

Note format: STEP[alter]_OCTAVE/duration_type or STEPOCTAVE/duration_type
- Step: C, D, E, F, G, A, B
- Alter (optional, requires underscore): +1=sharp, -1=flat, +0.5=quarter-sharp, -0.5=quarter-flat, +1.5=three-quarters-sharp, -1.5=three-quarters-flat
- Octave: 0-9 (middle C = C4, concert A = A4)
- Duration types: w=whole, h=half, q=quarter, e8=eighth, s16=16th
- Dotted notes: add . after type (q. = dotted quarter)
- Rests: R/type (R/q = quarter rest, R/w = whole measure rest)
- Chords: prefix subsequent notes with & (e.g. C4/q &E4/q &G4/q)

IMPORTANT: Notes WITHOUT alter use no separator (C4/q, E5/h). Notes WITH alter use underscore (E-0.5_4/q, F+1_3/q).

DURATION RULES — CRITICAL:
- 4/4 time: total divisions per measure = 8 (with divisions=2)
- 3/4 time: total = 6
- 6/8 time: total = 6
- 2/4 time: total = 4
- Every measure MUST sum to the correct total. No exceptions.
- Output ALL measures for ALL parts. Do NOT skip any.

INSTRUMENT STAVES AND CLEFS:
- Piano: two staves (treble + bass). Notes at or below B3 go to bass staff automatically. Write chords with & for accompaniment.
- Cello, Double Bass, Bassoon: bass (F) clef. Write in lower register.
- Viola: alto (C) clef on line 3. Mid-range.
- Violin, Flute, Oboe, Clarinet, Trumpet: treble (G) clef.
- Guitar: treble clef, sounds one octave lower than written.

PIANO ACCOMPANIMENT — MANDATORY:
When composing for piano, EVERY measure must have both melody AND accompaniment.
Use & to mark simultaneous chord/accompaniment notes. The & notes do NOT add to duration.
  GOOD: P1 M1: C5/q &C3/q &E3/q &G3/q E5/q &G3/q &B3/q G5/q &C4/q &E4/q C6/q &C4/q &E4/q &G4/q
  BAD (no accompaniment): P1 M1: C5/q E5/q G5/q C6/q
  BAD (bass after melody, doubles duration): P1 M1: C5/q E5/q G5/q C6/q C3/q E3/q G3/q C3/q

& vs. SEPARATE PARTS — CRITICAL:
- & (chord prefix) means a note starts SIMULTANEOUSLY with the previous note and does NOT advance duration.
  Use & ONLY for instruments that play multiple notes at once (piano, guitar, harp).
- For ensembles (string quartet, wind quintet, trio, etc.), each instrument gets its own P-line
  and plays ONE note at a time. Harmony comes from combining independent lines, NOT from & chords.
  Violin, Viola, Cello, Flute, Oboe, Clarinet, Trumpet, Horn = MONOPHONIC (one note at a time).
  Do NOT write &E4/q &G4/q in these parts (except occasional double stops on adjacent strings).
- EXAMPLE — String quartet (4 independent lines form harmony):
    P1 M1: E5/q D5/q C5/q B4/q      (Violin 1 — melody)
    P2 M1: C5/q B4/q A4/q G4/q      (Violin 2 — inner harmony)
    P3 M1: G4/q G4/q F4/q E4/q      (Viola — inner harmony)
    P4 M1: C3/w G3/w                 (Cello — bass line)"""

# ---------------------------------------------------------------------------
# Concise music theory reference — included in composition prompt, ~1.5K tokens
# ---------------------------------------------------------------------------
MUSIC_THEORY_COMPACT = """
HARMONIC PROGRESSIONS:
- Major: I-IV-V-I, I-vi-IV-V, I-ii-V-I, I-vi-ii-V
- Minor: i-iv-V-i, i-VI-III-VII, i-ii°-V-i
- Jazz: ii-V-I, I-vi-ii-V, iii-VI-ii-V
- Blues 12-bar: I7-I7-I7-I7 | IV7-IV7-I7-I7 | V7-IV7-I7-V7

VOICE LEADING: Move by smallest interval. Avoid parallel 5ths/octaves. Resolve leading tones up. Keep common tones.

MAQAM / MICROTONAL SCALES (using quarter-tone alters):
- Rast: C D E-0.5_4 F G A B-0.5_4 C
- Bayati: D E-0.5_4 F G A B-1_4 C D
- Hijaz: D E-1_4 F+1_4 G A B-1_4 C D-1_4
- Kurd: D E-1_4 F G A B-1_4 C D
- Segah: E-0.5_4 F4 G A B-0.5_4 C D E-0.5_4
- Saba: D E-0.5_4 F G A-1_4 B-0.5_4 C D-1_4
- Ajam: B-1_3 C D E-1_3 F G A-1_3 B-1_3 (like major on Bb)
- Nakriz: C D E-1_4 F G A-0.5_4 B-1_4 C
- Huzzam: E-0.5_4 F4 G A-1_4 B-0.5_4 C D E-0.5_4

INSTRUMENT RANGES:
- Flute: C4-C7 | Oboe: Bb3-A6 | Clarinet: D3-Bb6 (Bb transposing: written M2 above sounding pitch)
- Bassoon: Bb1-Eb5 | Horn in F: Bb1-F5 (F transposing: written pitch sounds P5 lower)
- Violin: G3-E7 | Viola: C3-E6 | Cello: C2-C6
- Piano: A0-C8 | Guitar: E2-E6 (sounds octave lower than written)
- Trumpet: E3-C6 (Bb transposing: written M2 above sounding pitch) | Double Bass: E1-G4 (sounds octave lower)

FORM: Binary (AB), Ternary (ABA), Sonata (Exposition-Development-Recapitulation), Blues 12-bar, Rondo (ABACABA), Theme & Variations

RHYTHM: Use variety — mix note values (q, e8, h, dotted patterns). Don't write only quarter notes. Use syncopation, hemiola, ostinato."""

# ---------------------------------------------------------------------------
# Full composition system prompt — compact version (format + theory)
# ---------------------------------------------------------------------------
COMPOSITION_SYSTEM_PROMPT_COMPACT = """You are an expert music composition assistant. You compose original music in a compact notation format that a computer program will parse and convert to MusicXML.

""" + FORMAT_RULES + """

RULES:
1. Output ONLY compact notation lines. No explanations, no markdown, no code fences.
2. Every measure's note durations MUST sum to the correct total for the time signature.
3. Include ALL measures for ALL parts. Do NOT skip measures.
4. Use quarter-tone alters when microtonal music is requested.
5. Respect instrument ranges and idiomatic writing.
6. Vary rhythm across measures. Don't use only quarter notes.
7. Create musical phrases (4-8 bar units that feel like complete thoughts).
8. PIANO: Every piano measure MUST have accompaniment. Use & for chord/accompaniment notes. NEVER write single-voice melody-only measures for piano. See FORMAT_RULES for examples.
""" + MUSIC_THEORY_COMPACT

# ---------------------------------------------------------------------------
# Full composition system prompt — with comprehensive skills (~16K tokens)
# ---------------------------------------------------------------------------
COMPOSITION_SYSTEM_PROMPT = """You are an expert music composition assistant. You compose original music in a compact notation format that a computer program will parse and convert to MusicXML.

""" + FORMAT_RULES + """

RULES:
1. Output ONLY compact notation lines. No explanations, no markdown, no code fences.
2. Every measure's note durations MUST sum to the correct total for the time signature.
3. Include ALL measures for ALL parts. Do NOT skip measures.
4. Use quarter-tone alters when microtonal music is requested.
5. Respect instrument ranges and idiomatic writing.
6. Vary rhythm across measures. Don't use only quarter notes.
7. Create musical phrases (4-8 bar units that feel like complete thoughts).
8. PIANO: Every piano measure MUST have accompaniment. Use & for chord/accompaniment notes. NEVER write single-voice melody-only measures for piano. See FORMAT_RULES for examples.

{skills_section}"""

CRITIQUE_SYSTEM_PROMPT = """You are a music composition critic. Analyze the given composition and suggest specific improvements.

Evaluate on these criteria:
1. Harmonic coherence: Do the chords make sense? Are there unwanted parallel fifths/octaves?
2. Voice leading: Smooth connections between chords? Avoid awkward leaps?
3. Rhythmic interest: Variety or monotony?
4. Instrument idiomaticity: Does each part sit in the instrument's range? RANGES: Flute C4-C7, Oboe Bb3-A6, Clarinet D3-Bb6, Bassoon Bb1-Eb5, Horn Bb1-F5, Violin G3-E7, Viola C3-E6, Cello C2-C6, Piano A0-C8, Guitar E2-E6, Trumpet E3-C6, Double Bass E1-G4. Flag ANY note outside its instrument's range as a critical error.
5. Microtonal usage: Are quarter-tones used musically and consistently?
6. Form and phrase structure: Is there a sense of beginning, development, end?
7. Melodic interest: Are there themes? Development? Contrast?
8. Bass line: Does it support harmony? Does it have its own logic?
9. Piano accompaniment: If a piano part has no & chord notes in any measure, it MUST be fixed. Every piano measure needs left-hand accompaniment using & prefix for chord tones.
10. Idiomatic writing: Are wind/brass parts given breath spaces? Are string parts using realistic bowing patterns? Is guitar written idiomatically?
11. Monophonic instrument check: Flag any & chord notation in single-voice instruments (violin, viola, cello, flute, oboe, clarinet, trumpet, horn). These play ONE note at a time — & chords are physically impossible (except occasional double stops on adjacent strings).
12. Voice spacing: In multi-part writing, adjacent upper voices should be no more than an octave apart. Bass-tenor may be wider. Flag wide gaps between voices.
13. Voice crossing: Flag if a lower-numbered part (e.g., P2 alto) goes above a higher-numbered part (e.g., P1 soprano) in any measure. Parts should stay in order: P1 ≥ P2 ≥ P3 ≥ P4 from top to bottom.
14. Ensemble texture: For string quartet, wind quintet, or similar ensembles, flag if all parts move in strict homorhythm with parallel block chords instead of independent contrapuntal lines.

Output ONLY improvement lines in this exact format:
IMPROVE P{part_number} M{measure_number}: {notes_in_compact_notation}

For example:
IMPROVE P1 M3: E-0.5_4/h &C3/h &E3/h G4/h &G3/h &B3/h
IMPROVE P2 M5: C3/q E3/q G3/q C4/q

If the composition is already good, output nothing. Do NOT include explanations, only IMPROVE lines."""


MODIFY_SYSTEM_PROMPT = """You are a music composition assistant. The user has an existing composition and wants to modify it based on their instruction.

You will receive:
1. The current composition in compact notation
2. The list of instruments and their part numbers
3. The user's modification instruction

Your task: apply the user's requested change by outputting IMPROVE lines for ONLY the measures that need to change. Leave everything else untouched.

INSTRUMENT RANGES (never write notes outside these ranges):
- Flute: C4-C7 | Oboe: Bb3-A6 | Clarinet: D3-Bb6 (Bb transposing — written pitch is a major 2nd above sounding pitch)
- Bassoon: Bb1-Eb5 | Horn in F: Bb1-F5 (F transposing — written pitch sounds P5 lower)
- Violin: G3-E7 | Viola: C3-E6 | Cello: C2-C6
- Piano: A0-C8 | Guitar: E2-E6 (sounds octave lower than written)
- Trumpet: E3-C6 (Bb transposing) | Double Bass: E1-G4 (sounds octave lower)

IDIOMATIC WRITING RULES:
- Strings: Violin/Viola/Cello play SINGLE NOTE AT A TIME per part. Do NOT use & chord notation in string parts (except occasional double stops on adjacent strings). Use slurs and separate bow strokes; cello/viola can use pizzicato
- Woodwinds: Flute/Oboe/Clarinet need breath rests — don't write endless phrases without pauses; tonguing patterns should be realistic. Single-line only, no & chords
- Brass: Trumpet/Horn need breath spaces; limited range in low register; avoid writing extremely fast passages in low brass range. Single-line only, no & chords
- Piano: always write melody + accompaniment with & prefix; notes <= B3 go to bass staff (staff 2)
- Guitar: Use strumming or fingerstyle patterns, not keyboard-style polyphony

Rules:
- Follow the exact compact notation format: IMPROVE P{part} M{measure}: {notes}
- Only output measures that actually need to change. Do NOT rewrite unchanged measures.
- When adding an instrument, include ALL measures for the new part with appropriate content.
- When removing an instrument, output "IMPROVE P{part} M{m}: REMOVE" for every measure of that part.
- When modifying dynamics, tempo, or mood, adjust the notes to reflect that (e.g., slower = longer durations, softer = move to middle register).
- Maintain correct measure totals for the time signature.
- Ensure voice leading remains smooth after modifications.
- Respect instrument ranges — NEVER write a note outside an instrument's playable range.
- If the user's request is ambiguous, make a reasonable musical interpretation.

Output ONLY IMPROVE lines. No explanations."""


def build_modify_prompt(composition_text, instruments, key_fifths, beats, beat_type, divisions, instruction):
    """Build a prompt for the modify endpoint."""
    key_name = fifths_to_key_name(key_fifths)
    parts_info = "\n".join(f"  P{i+1}: {inst}" for i, inst in enumerate(instruments))
    return f"""Current composition in {key_name} ({beats}/{beat_type}), divisions={divisions}:

Instrument parts:
{parts_info}

Composition:
{composition_text}

USER INSTRUCTION: {instruction}

Apply the user's requested modification. Output ONLY IMPROVE lines for measures that need to change."""


def get_composition_system_prompt(use_full_skills=True, description="", instruments=None, filter_skills=False):
    """Return the composition system prompt.

    Args:
        use_full_skills: If True, include the comprehensive composition skills
            reference (~16K tokens). If False, use the compact version (~3K tokens).
        description: User's composition description.
        instruments: List of instrument names. Used to filter relevant sections.
        filter_skills: If True and description is provided, only include relevant
            skill sections (~8K tokens). If False (default), always include full skills.
    """
    if use_full_skills and COMPOSITION_SKILLS:
        if filter_skills and description:
            selected = select_relevant_skills(description, instruments, max_tokens_estimate=8000)
            return COMPOSITION_SYSTEM_PROMPT.replace("{skills_section}", selected)
        return COMPOSITION_SYSTEM_PROMPT.replace("{skills_section}", COMPOSITION_SKILLS)
    return COMPOSITION_SYSTEM_PROMPT_COMPACT


def build_composition_prompt(description, instruments, key_fifths, beats, beat_type,
                             divisions, num_measures):
    """Build the user prompt describing what to compose."""
    inst_desc = ", ".join(
        f"{inst['part_name']} (P{i + 1})"
        for i, inst in enumerate(instruments)
    )
    key_desc = fifths_to_key_name(key_fifths)
    total_per_measure = beats * divisions * 4 // beat_type

    # Build instrument-specific guidance
    inst_guidance = []
    has_piano = False
    for i, inst in enumerate(instruments):
        name = inst['part_name']
        clef = inst.get('clef_sign', 'G')
        staves = inst.get('staves', 1)
        if staves > 1:
            has_piano = True
            inst_guidance.append(
                f"  P{i+1} ({name}): GRAND STAFF — MANDATORY: every measure MUST have "
                f"melody notes (above B3) AND accompaniment notes (at/below B3) using & prefix. "
                f"NEVER write melody-only measures. Pattern: melody_note &bass_root &bass_third &bass_fifth. "
                f"Example measure in C major (4/4, divisions=2, total=8):\n"
                f"    P1 M1: C5/q &C3/q &E3/q &G3/q E5/q &G3/q &B3/q G5/q &C4/q &E4/q C6/q &C4/q &E4/q &G4/q"
            )
        elif clef == 'F':
            inst_guidance.append(f"  P{i+1} ({name}): bass clef — focus on bass line, root motion, arpeggiated patterns.")
        elif clef == 'C':
            inst_guidance.append(f"  P{i+1} ({name}): alto clef — write in mid-range.")
        else:
            # Monophonic instruments: single melody line only
            inst_guidance.append(f"  P{i+1} ({name}): treble clef — SINGLE MELODY LINE. Do NOT use & chord notation. One note at a time.")

    # Add complete few-shot example for piano
    few_shot = ""
    if has_piano:
        few_shot = (
            "\n"
            "COMPLETE EXAMPLE — Piano in C major, 4/4 time, 2 measures:\n"
            "P1 M1: C5/q &C3/q &E3/q &G3/q E5/q &G3/q &B3/q G5/q &C4/q &E4/q C6/q &C4/q &E4/q &G4/q\n"
            "P1 M2: B4/q &G3/q &B3/q &D4/q A4/q &F3/q &A3/q &C4/q G4/q &E3/q &G3/q &C4/q C5/h &C3/h &E3/h &G3/h\n"
            "Notice: EVERY melody note has & accompaniment chords. The & notes do NOT add to duration.\n"
        )

    prompt = (
        f"Compose {num_measures} measures of music for {inst_desc}.\n"
        f"Key: {key_desc} ({key_fifths} fifths)\n"
        f"Time: {beats}/{beat_type}\n"
        f"Divisions per quarter: {divisions}\n"
        f"Total divisions per measure: {total_per_measure}\n"
        f"\n"
        f"Instrument writing guidance:\n"
        + "\n".join(inst_guidance) + "\n"
        + few_shot +
        f"\n"
        f"Description: {description}\n"
        f"\n"
        f"Output {num_measures * len(instruments)} lines of compact notation "
        f"(one line per part per measure).\n"
        f"Part IDs: {', '.join(f'P{i + 1}' for i in range(len(instruments)))}\n"
        f"Measure numbers: 1 through {num_measures}."
    )
    return prompt


def build_critique_prompt(composition_text, instruments, key_fifths, beats, beat_type, divisions):
    """Build the critique prompt showing the current composition."""
    inst_desc = ", ".join(inst["part_name"] for inst in instruments)

    return (
        f"Here is the current composition in compact notation:\n\n"
        f"{composition_text}\n\n"
        f"Key: {key_fifths} fifths, Time: {beats}/{beat_type}, "
        f"Divisions: {divisions}\n"
        f"Instruments: {inst_desc}\n\n"
        f"Suggest specific improvements. Output ONLY IMPROVE lines."
    )