"""Compact notation parser for LLM-generated musical content.

Parses lines like:
    P1 M1: C4/q E-0.5_4/q G4/q C5/q
    P2 M1: C3/w
    P1 M3: R/w
    P1 M4: C4/q &E4/q &G4/q C4/q

Notation format:
    STEP[+/-alter]_OCTAVE/DURATION_TYPE[.]
    STEP: C, D, E, F, G, A, B
    alter: +1=sharp, -1=flat, +0.5=quarter-sharp, -0.5=quarter-flat, etc.
    OCTAVE: 0-9 (middle C = C4)
    DURATION_TYPE: w=whole, h=half, q=quarter, e8=eighth, s16=16th
    Dots: q. = dotted quarter, h.. = double-dotted half
    R/duration_type = rest, R/w = whole measure rest
    & prefix = chord member (shares start time with previous note)
"""

import re


# Duration type to MusicXML type name and divisions multiplier
# Accept both short forms (q, h, w) and long forms (quarter, half, whole)
DURATION_TYPES = {
    "w": ("whole", 4),
    "whole": ("whole", 4),
    "h": ("half", 2),
    "half": ("half", 2),
    "q": ("quarter", 1),
    "quarter": ("quarter", 1),
    "e8": ("eighth", 0.5),
    "eighth": ("eighth", 0.5),
    "s16": ("16th", 0.25),
    "16th": ("16th", 0.25),
    "d32": ("32nd", 0.125),
    "32nd": ("32nd", 0.125),
}


def parse_compact_notation(text, divisions=2, beats=4, beat_type=4):
    """Parse compact notation text into a dict keyed by (part_id, measure_num).

    Args:
        text: Multi-line string in compact notation format
        divisions: Divisions per quarter note (default 2)
        beats: Beats per measure (default 4)
        beat_type: Beat type (default 4)

    Returns:
        Dict of {(part_id, measure_num): [note_dict, ...]}
        Each note_dict has: step, alter, octave, duration, type, is_rest,
                              is_chord, dots, beam, measure_rest
    """
    result = {}
    expected_total = beats * divisions * 4 // beat_type

    for line in text.strip().split("\n"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        # Match: P1 M1: notes...
        match = re.match(r"^P(\d+)\s+M(\d+):\s*(.+)$", line)
        if not match:
            continue

        part_id = f"P{match.group(1)}"
        measure_num = int(match.group(2))
        content = match.group(3).strip()

        tokens = _tokenize(content)
        notes = []
        duration_sum = 0

        for token in tokens:
            note = _parse_token(token, divisions)
            if note is None:
                continue

            # Track duration sum for validation (chord notes don't add)
            if not note.get("is_chord"):
                duration_sum += note["duration"]

            notes.append(note)

        # Validate and fix duration sum
        key = (part_id, measure_num)
        if notes:
            # If duration doesn't add up, try to fix
            if duration_sum != expected_total:
                note = _fix_duration(notes, duration_sum, expected_total, divisions)
                if note is not None:
                    duration_sum = expected_total

            # Assign beams to consecutive short notes
            _assign_beams(notes, divisions)

        result[key] = notes

    # Empty measures without parsed notes are left out of the dict;
    # skeleton.py insert_content() fills missing placeholders with whole-measure rests.
    return result


def _tokenize(content):
    """Split content string into individual note tokens, handling & prefix."""
    raw_tokens = content.split()
    tokens = []
    i = 0
    while i < len(raw_tokens):
        token = raw_tokens[i]
        # Merge &-prefixed tokens: "&E4/q" stays as one token
        # But also handle "& E4/q" (space-separated chord prefix)
        if token == "&" and i + 1 < len(raw_tokens):
            tokens.append("&" + raw_tokens[i + 1])
            i += 2
        else:
            tokens.append(token)
            i += 1
    return tokens


def _parse_token(token, divisions):
    """Parse a single compact notation token into a note dict."""
    is_chord = False
    if token.startswith("&"):
        is_chord = True
        token = token[1:]

    # Rest
    rest_match = re.match(r"^R/(\w+)(\.*)$", token)
    if rest_match:
        dur_type = rest_match.group(1)
        dots = len(rest_match.group(2))
        duration, xml_type = _resolve_duration(dur_type, dots, divisions)
        is_measure_rest = (dur_type == "w" and divisions * 4 == duration) or dur_type == "wm"
        return {
            "is_rest": True,
            "measure_rest": is_measure_rest,
            "duration": duration,
            "type": xml_type,
            "dots": dots,
            "is_chord": is_chord,
        }

    # Note: two formats supported:
    #   With alter: STEP[+/-alter]_OCTAVE/DURATION_TYPE[.]   e.g. E-0.5_4/q
    #   Without alter: STEPOCTAVE/DURATION_TYPE[.]            e.g. C4/q
    # Also accept C_4/q (underscore without alter)
    note_match = re.match(r"^([A-Ga-g])([+-]?\d*\.?\d+)?_?(\d+)/(\w+?)(\.*)$", token)
    if not note_match:
        return None

    step = note_match.group(1).upper()
    alter_str = note_match.group(2)
    octave = int(note_match.group(3))
    dur_type = note_match.group(4)
    dots = len(note_match.group(5))

    # Parse alter
    alter = None
    if alter_str:
        try:
            alter = float(alter_str)
        except ValueError:
            alter = None

    duration, xml_type = _resolve_duration(dur_type, dots, divisions)

    return {
        "step": step,
        "alter": alter,
        "octave": octave,
        "duration": duration,
        "type": xml_type,
        "dots": dots,
        "is_rest": False,
        "is_chord": is_chord,
        "beam": None,
    }


def _resolve_duration(dur_type, dots, divisions):
    """Resolve duration type string and dots to MusicXML duration and type name."""
    if dur_type in DURATION_TYPES:
        xml_type, multiplier = DURATION_TYPES[dur_type]
    else:
        # Default to quarter
        xml_type, multiplier = "quarter", 1

    base_duration = int(multiplier * divisions)
    # Apply dots: dotted = base * 1.5, double-dotted = base * 1.75
    # Use float math then round to avoid integer division errors with small divisions
    duration = base_duration
    dot_multiplier = 0.5
    for d in range(dots):
        duration = duration + round(base_duration * dot_multiplier)
        dot_multiplier *= 0.5
    # Ensure minimum duration of 1
    duration = max(1, duration)

    return duration, xml_type


def _duration_to_type(duration, divisions):
    """Convert a duration in divisions units to the closest MusicXML type name.

    Handles standard and dotted durations by finding the nearest standard type.
    """
    # Standard type durations (in division units)
    std_types = [
        (divisions * 4, "whole"),
        (divisions * 2, "half"),
        (divisions, "quarter"),
        (max(1, divisions // 2), "eighth"),
        (max(1, divisions // 4), "16th"),
    ]
    # Check for exact match first
    for dur, name in std_types:
        if duration == dur:
            return name
    # Find closest match (for dotted/irregular durations)
    best = "quarter"
    best_diff = abs(duration - divisions)
    for dur, name in std_types:
        diff = abs(duration - dur)
        if diff < best_diff:
            best_diff = diff
            best = name
    return best


def _duration_to_dots(duration, divisions):
    """Compute the number of dots that match a given duration.

    If duration matches a standard base + dots pattern, returns the dot count.
    Otherwise returns 0 (irregular duration, no dot representation).
    """
    base_multipliers = [
        (4, "whole"),
        (2, "half"),
        (1, "quarter"),
        (0.5, "eighth"),
        (0.25, "16th"),
    ]
    for mult, _name in base_multipliers:
        base = int(mult * divisions)
        if base <= 0:
            continue
        cumulative = base
        for dots in range(1, 5):  # up to triple-dotted
            dot_add = round(base * (0.5 ** dots))
            cumulative += dot_add
            if cumulative == duration:
                return dots
            if cumulative > duration:
                break
    return 0


def _fix_duration(notes, current_sum, expected_total, divisions):
    """Try to fix notes that don't add up to the expected measure duration.

    If too short, extend the last note. If too long, shorten the last note.
    Returns the fixed last note or None.
    """
    diff = expected_total - current_sum
    if diff == 0:
        return None

    # Find the last non-chord note
    last_non_chord = None
    for i in range(len(notes) - 1, -1, -1):
        if not notes[i].get("is_chord"):
            last_non_chord = i
            break

    if last_non_chord is None:
        return None

    notes[last_non_chord]["duration"] = max(1, notes[last_non_chord]["duration"] + diff)
    # Update the type to match the new duration
    notes[last_non_chord]["type"] = _duration_to_type(notes[last_non_chord]["duration"], divisions)
    # Update dots to match the new duration (fix: previously dots was never updated)
    notes[last_non_chord]["dots"] = _duration_to_dots(notes[last_non_chord]["duration"], divisions)

    return notes[last_non_chord]


def _assign_beams(notes, divisions):
    """Assign beam markers to consecutive eighth/16th notes.

    Chord notes that immediately follow a beamed anchor inherit the same
    beam value so MusicXML rendering ties them to the beam group correctly.
    """
    i = 0
    while i < len(notes):
        note = notes[i]
        # Start of a potential beam group: consecutive short notes that aren't rests
        if (note.get("type") in ("eighth", "16th")
                and not note.get("is_rest")
                and not note.get("is_chord")):
            # Find the end of this beam group (max 6 notes, chord notes don't break the group)
            j = i + 1
            while j < len(notes):
                n = notes[j]
                # Chord notes after the anchor are part of the beam group
                if n.get("is_chord") and not n.get("is_rest"):
                    j += 1
                    continue
                # Same-type non-rest, non-chord notes continue the group
                if (n.get("type") in ("eighth", "16th")
                        and not n.get("is_rest")
                        and not n.get("is_chord")
                        and j - i < 6):
                    j += 1
                    continue
                # Anything else breaks the group
                break

            group_size = j - i
            if group_size >= 2:
                notes[i]["beam"] = "begin"
                for k in range(i + 1, j - 1):
                    notes[k]["beam"] = "continue"
                notes[j - 1]["beam"] = "end"

            i = j
        else:
            i += 1


# ---------------------------------------------------------------------------
# Auto-accompaniment for monophonic piano measures
# ---------------------------------------------------------------------------

# Pitch class lookup for natural notes (C=0, D=2, E=4, F=5, G=7, A=9, B=11)
_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# Pitch class to (step, alter) using sharps
_PC_SHARP = {
    0: ("C", None), 1: ("C", 1), 2: ("D", None), 3: ("D", 1),
    4: ("E", None), 5: ("F", None), 6: ("F", 1), 7: ("G", None),
    8: ("G", 1), 9: ("A", None), 10: ("A", 1), 11: ("B", None),
}

# Pitch class to (step, alter) using flats
_PC_FLAT = {
    0: ("C", None), 1: ("D", -1), 2: ("D", None), 3: ("E", -1),
    4: ("E", None), 5: ("F", None), 6: ("G", -1), 7: ("G", None),
    8: ("A", -1), 9: ("A", None), 10: ("B", -1), 11: ("B", None),
}


def _major_scale_pcs(key_fifths):
    """Return the 7 pitch classes of the major scale for the given key signature."""
    root_pc = (key_fifths * 7) % 12
    intervals = [0, 2, 4, 5, 7, 9, 11]  # WWHWWWH
    return [(root_pc + i) % 12 for i in intervals]


def _note_pc(step, alter):
    """Get the pitch class (0-11) of a note given step and alter."""
    pc = _PC.get(step, 0)
    if alter is not None:
        pc = (pc + alter) % 12
    return pc


def add_piano_accompaniment(notes_dict, instruments, key_fifths, divisions):
    """Add accompaniment to monophonic piano measures.

    Uses key-aware diatonic harmony from the key signature and inserts
    chord notes right after the melody note they align with, so that
    position tracking in skeleton.py computes correct start times.

    The I-IV-V-I progression uses scale-degree indices resolved through
    the key's major scale, so it transposes correctly for any key_fifths.

    Patterns:
    - Pattern 0: Whole-measure sustained chord on beat 1 (root+3rd+5th)
    - Pattern 1: Two half-measure chords (I on beat 1, V on beat 3)
    - Pattern 2: Root+5th on beats 1 and 3 (thin "oom-pah" texture)
    Cycles through patterns across measures for variety.
    """
    piano_indices = [i for i, inst in enumerate(instruments) if inst.get("staves", 1) > 1]
    if not piano_indices:
        return notes_dict

    scale_pcs = _major_scale_pcs(key_fifths)
    use_sharps = key_fifths >= 0
    pc_map = _PC_SHARP if use_sharps else _PC_FLAT

    # I-IV-V-I harmonic progression (scale degree indices, key-aware)
    CHORD_ROOTS = [0, 3, 4, 0]
    measure_counter = 0

    # Build a mapping from instrument list position to part_id
    part_id_map = {i: instruments[i].get("part_id", f"P{i+1}") for i in range(len(instruments))}

    for idx in piano_indices:
        part_id = part_id_map.get(idx, f"P{idx + 1}")
        for key in sorted(notes_dict.keys()):
            if key[0] != part_id:
                continue
            notes = notes_dict[key]

            if any(n.get("is_chord") for n in notes if not n.get("is_rest")):
                continue

            chord_root = CHORD_ROOTS[measure_counter % len(CHORD_ROOTS)]
            pattern = measure_counter % 3
            measure_counter += 1

            chord_pcs = [scale_pcs[chord_root],
                         scale_pcs[(chord_root + 2) % 7],
                         scale_pcs[(chord_root + 4) % 7]]
            v_pcs = [scale_pcs[4], scale_pcs[6], scale_pcs[1]]

            total_dur = sum(n["duration"] for n in notes
                           if not n.get("is_chord") and not n.get("measure_rest"))
            if total_dur == 0:
                total_dur = sum(n["duration"] for n in notes if not n.get("is_chord"))

            half_dur = total_dur // 2

            # Build new note list, inserting chord notes after the melody note
            # they align with. This ensures _compute_note_positions assigns
            # correct start times via the is_chord flag.
            new_notes = []
            pos = 0
            chords_inserted = set()

            for note in notes:
                if note.get("measure_rest"):
                    new_notes.append(note)
                    continue

                if note.get("is_rest"):
                    new_notes.append(note)
                    pos += note.get("duration", 0)
                    continue

                if note.get("is_chord"):
                    new_notes.append(note)
                    continue

                # Append melody note first — it's the anchor for chord notes
                new_notes.append(note)

                # Then insert chord notes after it (is_chord=True makes them
                # share position with this melody note)
                if pattern == 0:
                    if pos == 0 and 0 not in chords_inserted:
                        _insert_chord_notes(new_notes, chord_pcs, pc_map,
                                            total_dur, "whole", 0)
                        chords_inserted.add(0)

                elif pattern == 1:
                    if pos == 0 and 0 not in chords_inserted:
                        _insert_chord_notes(new_notes, chord_pcs, pc_map,
                                            half_dur, "half", 0)
                        chords_inserted.add(0)
                    elif pos >= half_dur and half_dur not in chords_inserted:
                        _insert_chord_notes(new_notes, v_pcs, pc_map,
                                            half_dur, "half", 0)
                        chords_inserted.add(half_dur)

                elif pattern == 2:
                    if pos == 0 and 0 not in chords_inserted:
                        _insert_root_fifth_notes(new_notes, chord_pcs, pc_map,
                                                 half_dur, "half", 0)
                        chords_inserted.add(0)
                    elif pos >= half_dur and half_dur not in chords_inserted:
                        _insert_root_fifth_notes(new_notes, v_pcs, pc_map,
                                                 half_dur, "half", 0)
                        chords_inserted.add(half_dur)

                pos += note.get("duration", 0)

            notes_dict[key] = new_notes

    return notes_dict


def _insert_chord_notes(note_list, chord_pcs, pc_map, duration, dur_type, dots):
    """Append root+3rd+5th as & chord notes (to be placed after their anchor note)."""
    for j, cpc in enumerate(chord_pcs):
        c_step, c_alter = pc_map[cpc]
        c_octave = 2 if j == 0 else 3
        note_list.append({
            "step": c_step, "alter": c_alter, "octave": c_octave,
            "duration": duration, "type": dur_type, "dots": dots,
            "is_rest": False, "is_chord": True, "beam": None,
        })


def _insert_root_fifth_notes(note_list, chord_pcs, pc_map, duration, dur_type, dots):
    """Append root+5th as & chord notes (thinner texture)."""
    for idx in [0, 2]:
        cpc = chord_pcs[idx]
        c_step, c_alter = pc_map[cpc]
        c_octave = 2 if idx == 0 else 3
        note_list.append({
            "step": c_step, "alter": c_alter, "octave": c_octave,
            "duration": duration, "type": dur_type, "dots": dots,
            "is_rest": False, "is_chord": True, "beam": None,
        })