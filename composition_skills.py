"""Composition skills reference for LLM music composition.

This module exports a single string variable COMPOSITION_SKILLS containing
exhaustive musical knowledge written as instructions and reference material for
an LLM that composes music in compact notation.  The format is:

    P{part} M{measure}: STEP[alter]_OCTAVE/duration[.] [R/duration[.]] [&note ...]

Examples:
    P1 M1: C4/q E4/q G4/q C5/q
    P1 M2: E-0.5_4/q F+0.5_4/q G4/q A4/q
    P2 M1: C3/w

This is NOT executable logic — it is a prompt/instruction document that the
composition LLM reads to inform its musical decisions.
"""

import re

COMPOSITION_SKILLS = r"""
=============================================================================
COMPREHENSIVE COMPOSITION REFERENCE FOR LLM MUSIC COMPOSERS
=============================================================================

You compose music in compact notation.  Every decision you make must be
grounded in the knowledge below.  Use exact alter values in your output:
  +1  = sharp          -1  = flat
  +0.5 = quarter-sharp -0.5 = quarter-flat
  +1.5 = three-quarters-sharp  -1.5 = three-quarters-flat

Notation recap:
  STEP[alter]_OCTAVE/DURATION_TYPE[.]   — note with alter
  STEPOCTAVE/DURATION_TYPE[.]            — note without alter
  R/DURATION_TYPE[.]                     — rest
  &STEP[alter]_OCTAVE/DURATION_TYPE[.]  — chord member (same start time as previous note)

Duration types: w=whole, h=half, q=quarter, e8=eighth, s16=16th, d32=32nd
Dots: q. = dotted quarter, h.. = double-dotted half, etc.

=============================================================================
1. INSTRUMENT-SPECIFIC NOTATION RULES
=============================================================================

1.1  CLEF AND STAFF ASSIGNMENTS
---------------------------------
- Piano: GRAND STAFF — treble clef (upper staff) + bass clef (lower staff).
  A piano part MUST contain both high and low material.  Use the treble range
  (C4 and above) for melody and the bass range (C3 and below) for accompaniment.
  Example — piano with melody in treble, Alberti bass in bass:
    P1 M1: E5/q D5/q C5/q B4/q C3/e8 &E3/e8 &G3/e8 C3/e8 &E3/e8 &G3/e8

- Cello, Double Bass, Bassoon, Tuba: F (bass) clef.  Write in lower register.
- Viola: C (alto) clef on line 3.  Typical written range C3–E6.
- Violin, Flute, Oboe, Clarinet, Trumpet, English Horn: G (treble) clef.
- Horn in F: G clef, but sounds a perfect fifth lower than written.
  If composing for horn in F at concert pitch, transpose down:
  Written C5 = sounding F4.

1.2  INSTRUMENT RANGES (written pitch)
----------------------------------------
Piano:
  Lowest: A0  |  Highest: C8
  Full range: A0-C8 (88 keys)
  Comfortable melodic: C3-C6
  Example piano melody:
    P1 M1: C5/q E5/q G5/q C6/q

Violin:
  Lowest: G3  |  Highest: E7 (with harmonics higher)
  Open strings: G3, D4, A4, E5
  Comfortable melodic: G4-E6
  Example violin phrase:
    P1 M1: A4/e8 B4/e8 C+1_5/e8 D5/e8 E5/h

Viola:
  Lowest: C3  |  Highest: E6
  Open strings: C3, G3, D4, A4
  Comfortable melodic: C4-C6
  Example viola phrase:
    P1 M1: D4/q F4/q A4/q D5/q

Cello:
  Lowest: C2  |  Highest: C6 (with thumb position higher)
  Open strings: C2, G2, D3, A3
  Comfortable melodic: C3-G5
  Example cello phrase:
    P1 M1: A3/q D4/q F+1_4/q A4/q

Double Bass:
  Lowest: E1 (or C1 with extension)  |  Highest: G4
  Sounds one octave lower than written.
  Example bass line:
    P1 M1: E2/w

Flute:
  Lowest: C4  |  Highest: C7
  Comfortable: D4-G6
  Example:
    P1 M1: D5/q E5/q F+1_5/q A5/q

Oboe:
  Lowest: Bb3  |  Highest: A6
  Comfortable: C4-C6
  Example:
    P1 M1: C5/q E5/q G5/q E5/q

Clarinet (Bb):
  Lowest: D3  |  Highest: Bb6
  Sounds a major second lower than written.
  Comfortable: E3-G5 (written)
  Example:
    P1 M1: E4/q G4/q B4/q D5/q

Bassoon:
  Lowest: Bb1  |  Highest: Eb5
  Comfortable: C2-C4
  Example:
    P1 M1: F3/q A3/q C4/q F4/q

Trumpet (Bb):
  Lowest: E3 (written F#3)  |  Highest: C6 (written D6)
  Sounds a major second lower than written.
  Example:
    P1 M1: C5/q E5/q G5/q C6/q

French Horn (F):
  Lowest: Bb1 (written F2)  |  Highest: F5 (written C6)
  Sounds a perfect fifth lower than written.
  Example (concert pitch):
    P1 M1: F3/q A3/q C4/q F4/q

Guitar:
  Lowest: E2  |  Highest: E6
  Sounds one octave lower than written in standard notation.
  Example:
    P1 M1: E3/q A3/q D4/q G4/q

1.3  IDIOMATIC WRITING PER INSTRUMENT
---------------------------------------
Piano: MUST have both melody and accompaniment in every measure. The right
  hand plays the melody (above B3, treble staff), and the left hand plays
  accompaniment (B3 and below, bass staff). Use & for simultaneous notes.
  Accompaniment patterns: block chords, Alberti bass, arpeggiated chords,
  walking bass, stride bass, sustained bass notes.

  GOOD — Melody with chord accompaniment on each beat:
    P1 M1: C5/q &C3/q &E3/q &G3/q E5/q &G3/q &B3/q &E4/q G5/q &C4/q &E4/q &G4/q C6/q &C4/q &E4/q &G4/q

    SOPHISTICATED LEFT-HAND CHORDS (Thick Texture):
    Use 3-4 notes in the bass for a rich sound.
    Example — C major chord in LH (C2 root, G2 fifth, E3 third):
      P1 M1: C5/q &C2/q &G2/q &E3/q
    Example — Walking bass with chordal shells (Root and 7th):
      P1 M1: C5/q &C3/q &B-1_3/q D5/q &D3/q &C4/q

    CRITICAL: If you are writing for Piano, you MUST use the & symbol to create harmony within P1.
    Unlike a string quartet where each instrument is a separate part, piano harmony happens
    inside a single part. If you only write one note per beat in P1, the piano will sound
    like a thin monophonic line. ALWAYS use & for chord members in the left hand.

  GOOD — Melody with sustained bass chord:
    P1 M1: C5/q E5/q G5/q C6/q &C3/w &E3/w &G3/w

  GOOD — Melody with Alberti bass:
    P1 M1: C5/h &C3/e8 &E3/e8 &G3/e8 &E3/e8 G5/h &G3/e8 &B3/e8 &D4/e8 &B3/e8

  BAD — Single voice, no accompaniment:
    P1 M1: C5/q D5/q E5/q C5/q

  BAD — Bass notes listed after melody (they play sequentially, doubling duration):
    P1 M1: C5/q D5/q E5/q C5/q C3/q E3/q G3/q C3/q

Violin, Flute, Oboe, Trumpet: Primarily single-note lines. Occasional
  double stops on violin (adjacent strings). Write melodic phrases with
  breath rests (winds/brass) or bow changes (strings).

Cello: Can play double stops (adjacent strings). Use for bass lines,
  lyrical melodies, or pizzicato accompaniment.

Viola: Primarily single notes. Rich mid-range for inner harmonies.

Guitar: Can strum chords or play single-note lines. Fingerstyle allows
  up to 4-5 simultaneous notes.

1.4  MULTIPLE PARTS FOR PIANO
-------------------------------
When composing for piano, use ONE part (P1) for the grand staff. The parser
automatically places notes at or below B3 on the bass staff and notes at C4
and above on the treble staff. Write ALL notes (melody + accompaniment) inline
in P1, NOT as separate parts.

CRITICAL DURATION RULE: ALL notes in a piano measure advance the duration
counter. The total of non-chord notes MUST equal the measure duration.
Use & (chord prefix) for simultaneous notes. A chord note (&) starts at the
SAME time as the previous note and does NOT add to duration.

=== HOW TO WRITE PIANO MUSIC WITH ACCOMPANIMENT ===

Every piano measure should have BOTH a melody (right hand) AND accompaniment
(left hand). Here are the main patterns:

PATTERN 1: Chord on each beat (melody note + chord tones simultaneous)
  P1 M1: C5/q &E3/q &G3/q E5/q &G3/q &C4/q G5/q &C4/q &E4/q C6/q &C4/q &E4/q &G4/q
  Duration: 4 quarter notes = 4 beats ✓

PATTERN 2: Melody with bass note on beat 1, held accompaniment
  P1 M1: C5/q E5/q G5/q C6/q &C3/w &E3/w &G3/w
  Duration: 4 quarter notes for melody = 4 beats ✓
  (C3/E3/G3 whole notes are chord members of C6, so they don't add duration)

PATTERN 3: Melody with broken chord (Alberti bass) accompaniment
  For 4/4 time, write the melody as quarters/halves, and the Alberti bass as
  eighths that start as chord members of the melody's beat:
  P1 M1: C5/h &C3/e8 &E3/e8 &G3/e8 &E3/e8 G5/h &G3/e8 &B3/e8 &D4/e8 &B3/e8
  Duration: C5/h (2 beats) + G5/h (2 beats) = 4 beats ✓
  (All eighths are chord members starting with their melody note's beat)

PATTERN 4: Melody with half-note chord accompaniment
  P1 M1: C5/q &E3/q &G3/q E5/q &C4/q &E4/q G5/q &E4/q &G4/q C6/q &C4/q &E4/q &G4/q
  Duration: 4 quarters = 4 beats ✓

PATTERN 5: Sustained bass with moving melody
  P1 M1: E5/q D5/q C5/q B4/q &C3/h &E3/h &G3/h
  Duration: 4 quarters = 4 beats ✓
  (Bass chord is chord member of B4, held for half note)

PATTERN 6: Waltz accompaniment (3/4 time)
  P1 M1: E5/q R/q R/q &C3/q &E3/q &G3/q &C3/q &E3/q &G3/q &C3/q &E3/q &G3/q
  Duration: E5/q + R/q + R/q + C3/q (bass) + 6 chord eighths...
  Wait — this doesn't work with eighths. Correct waltz:
  P1 M1: E5/q &C3/q &E3/q &G3/q R/q &C3/q &E3/q &G3/q R/q &C3/q &E3/q &G3/q
  Duration: E5/q + R/q + R/q = 3 quarters = 3 beats ✓ (waltz 3/4)

RULES FOR PIANO ACCOMPANIMENT:
1. NEVER write a piano measure with only a single-voice melody line.
   Always include bass notes or chord tones.
2. The left hand (below B3) should provide harmonic foundation:
   root, root+fifth, or root+third+fifth on strong beats.
3. Use & before accompaniment notes that start simultaneously with melody.
4. Vary your accompaniment patterns across measures — don't repeat the same
   pattern for 16 bars.
5. Common accompaniment patterns: block chords, broken chords, Alberti bass,
   walking bass, sustained bass, arpeggiated chords, stride bass.
6. RESTS are part of music. Use R/q or R/h for breathing space in the melody.

BAD — Single voice, no accompaniment:
  P1 M1: C5/q D5/q E5/q C5/q
  (Only melody, sounds thin and empty)

GOOD — Melody with chord accompaniment:
  P1 M1: C5/q &E3/q &G3/q D5/q &G3/q &B3/q E5/q &C4/q &E4/q C5/q &C3/q &E3/q &G3/q

BAD — Bass notes AFTER melody (they play sequentially, not together):
  P1 M1: C5/q D5/q E5/q C5/q C3/q E3/q G3/q C3/q
  Duration: 8 quarters = 8 beats in 4/4 → WRONG (should be 4)

GOOD — Bass notes WITH melody (using & chord prefix):
  P1 M1: C5/q &C3/q &E3/q &G3/q D5/q &G3/q &B3/q &D4/q

1.5  MULTI-INSTRUMENT ENSEMBLE WRITING
-----------------------------------------
WHEN TO USE & (CHORD PREFIX) vs. SEPARATE P-LINES:
- Use & ONLY when a SINGLE instrument can play multiple notes simultaneously.
  Piano, guitar, and harp are POLYPHONIC — use & for chords.
- For ensembles, each instrument gets its own P-line and plays ONE note at a time.
  The harmony emerges from combining independent melodic lines, NOT from & chords
  within a single part.
- Violin, Viola, Cello, Flute, Oboe, Clarinet, Trumpet, Horn, Bassoon = MONOPHONIC.
  NEVER write &E4/q &G4/q in these parts. Each plays a single melodic line.
- Occasional double stops on strings (2 notes on adjacent strings) are acceptable,
  but NOT triads or 7th chords.

STRING QUARTET (4 independent lines form harmony):
  P1 M1: E5/q D5/q C5/q B4/q          (Violin 1 — melody/soprano)
  P2 M1: C5/q B4/q A4/q G4/q          (Violin 2 — alto/inner harmony)
  P3 M1: G4/q G4/q F4/q E4/q          (Viola — tenor/inner harmony)
  P4 M1: C3/w G3/w                     (Cello — bass line)

  BAD — Strings with & chords (impossible for bowed strings):
  P1 M1: C5/q &E5/q &G5/q &C6/q       ← WRONG: violin cannot play 4 notes at once
  P2 M1: G4/q &B4/q &D5/q &G5/q       ← WRONG: same problem

  GOOD — Violin double stop (2 adjacent strings, occasional):
  P1 M1: C5/q &E5/q D5/q G5/q         ← OK: double stop on adjacent strings

SATB CHOIR (4 independent vocal lines):
  P1 M1: C5/q D5/q E5/q C5/q          (Soprano)
  P2 M1: E4/q F4/q G4/q E4/q          (Alto)
  P3 M1: G3/q A3/q B3/q G3/q          (Tenor)
  P4 M1: C3/w G3/w                     (Bass)

PIANO TRIO (P1=piano uses &, P2/P3 are monophonic):
  P1 M1: C5/q &C3/q &E3/q &G3/q E5/q &G3/q &B3/q &E4/q G5/q &C4/q &E4/q &G4/q C5/q &C4/q &E4/q &G4/q
  P2 M1: E5/q D5/q C5/q B4/q          (Violin — single line)
  P3 M1: C3/w G3/w                     (Cello — single line)

WIND QUINTET (5 monophonic lines):
  P1 M1: C6/q B5/q A5/q G5/q          (Flute — high)
  P2 M1: E5/q D5/q C5/q B4/q          (Oboe — mid-high)
  P3 M1: G4/q A4/q B4/q C5/q          (Clarinet — mid)
  P4 M1: C4/q D4/q E4/q F4/q          (Horn — mid-low)
  P5 M1: C3/w G3/w                     (Bassoon — bass)

VOICE CROSSING RULE: In multi-part writing, parts must stay in order from top to bottom.
  P1 (highest) ≥ P2 ≥ P3 ≥ P4 (lowest). Do NOT let alto go above soprano, or tenor above alto.

VOICE SPACING RULE: Adjacent upper voices (soprano-alto, alto-tenor) should be
no more than an octave apart. Bass-tenor may span up to a 12th (18 semitones).
Avoid clustering more than 3 notes below C3 — low-register minor seconds sound muddy.

=============================================================================
2. HARMONY AND TONAL CENTERS
=============================================================================

2.1  CIRCLE OF FIFTHS — KEY SIGNATURES
----------------------------------------
Major keys (sharps):                Major keys (flats):
  0 sharps: C major                  0 flats:  C major
  1 sharp:  G major                  1 flat:   F major
  2 sharps: D major                  2 flats:  Bb major
  3 sharps: A major                  3 flats:  Eb major
  4 sharps: E major                  4 flats:  Ab major
  5 sharps: B major                  5 flats:  Db major
  6 sharps: F# major                 6 flats:  Gb major
  7 sharps: C# major                 7 flats:  Cb major

Relative minor keys (sharps):
  0: A minor | 1: E minor | 2: B minor | 3: F# minor
  4: C# minor | 5: G# minor | 6: D# minor | 7: A# minor

Relative minor keys (flats):
  0: A minor | 1: D minor | 2: G minor | 3: C minor
  4: F minor | 5: Bb minor | 6: Eb minor | 7: Ab minor

2.2  DIATONIC CHORDS IN EACH KEY
----------------------------------
C Major:  I=C, ii=Dm, iii=Em, IV=F, V=G, vi=Am, vii°=B°
G Major:  I=G, ii=Am, iii=Bm, IV=C, V=D, vi=Em, vii°=F#°
D Major:  I=D, ii=Em, iii=F#m, IV=G, V=A, vi=Bm, vii°=C#°
A Major:  I=A, ii=Bm, iii=C#m, IV=D, V=E, vi=F#m, vii°=G#°
F Major:  I=F, ii=Gm, iii=Am, IV=Bb, V=C, vi=Dm, vii°=E°
Bb Major: I=Bb, ii=Cm, iii=Dm, IV=Eb, V=F, vi=Gm, vii°=A°
Eb Major: I=Eb, ii=Fm, iii=Gm, IV=Ab, V=Bb, vi=Cm, vii°=D°

A Minor (natural): i=Am, ii°=B°, III=C, iv=Dm, v=Em, VI=F, VII=G
A Minor (harmonic): i=Am, ii°=B°, III=C, iv=Dm, V=E, VI=F, vii°=G#°
A Minor (melodic ascending): i=Am, ii=Bm, III+ =C+, IV=D, V=E, vi=F#m, vii°=G#°

Compact notation — diatonic triads in C major:
  I (C):   C4/q &E4/q &G4/q
  ii (Dm): D4/q &F4/q &A4/q
  iii (Em): E4/q &G4/q &B4/q
  IV (F):  F4/q &A4/q &C5/q
  V (G):   G4/q &B4/q &D5/q
  vi (Am): A4/q &C5/q &E5/q
  vii°(B°): B4/q &D5/q &F5/q

2.3  SECONDARY DOMINANTS
--------------------------
V/V in C major = D major (D F# A), resolves to G.
  P1 M1: D4/q &F+1_4/q &A4/q G4/q &B4/q &D5/q

V/ii in C major = A major (A C# E), resolves to Dm.
  P1 M1: A4/q &C+1_5/q &E5/q D4/q &F4/q &A4/q

V/iii in C major = B major (B D# F#), resolves to Em.
  P1 M1: B4/q &D+1_5/q &F+1_5/q E4/q &G4/q &B4/q

V/IV in C major = C major (C E G) — functions as I moving to IV.
  P1 M1: C4/q &E4/q &G4/q F4/q &A4/q &C5/q

V/vi in C major = E major (E G# B), resolves to Am.
  P1 M1: E4/q &G+1_4/q &B4/q A4/q &C5/q &E5/q

Common secondary dominant chain in C:
  I → V/vi → vi → V/ii → ii → V7 → I
  P1 M1: C5/h A4/q &C+1_5/q &E5/h A4/q &C5/q &E5/h
  P1 M2: D5/h C+1_5/q &E5/q D5/q &F5/q &A5/h G4/q &B4/q &D5/q C5/w

2.4  MODAL INTERCHANGE (BORROWED CHORDS)
-------------------------------------------
From parallel minor in major context (C major / C minor):
  bII: Db major (Neapolitan)
  bIII: Eb major
  bVI: Ab major
  bVII: Bb major
  iv: F minor
  bVII7: Bb7

Examples:
  C major with bVI (Ab):
    P1 M1: C4/q &E4/q &G4/q Ab3/q &C4/q &Eb4/q
  C major with iv (Fm):
    P1 M1: F4/q &Ab4/q &C5/q C5/q &E5/q &G5/q

From parallel major in minor context (A minor borrowing from A major):
  III: C major (already diatonic in natural minor)
  VI: F major (already diatonic in natural minor)
  VII: G major (already diatonic in natural minor)
  II: B minor (from A major — Bm is the supertonic of A major)

From harmonic minor (A harmonic minor):
  V: E major (raised 7th creates major dominant)
  vii°: G#° (leading tone triad, G#-B-D)
  V/vi: E major (secondary dominant of Am, same as V from harmonic minor)

2.5  EXTENDED CHORDS
-----------------------
7th chords:
  Maj7:  root, M3, P5, M7   — C4/q &E4/q &G4/q &B4/q
  Dom7:  root, M3, P5, m7   — C4/q &E4/q &G4/q &Bb3/q  (C4/q &E4/q &G4/q &B-1_4/q)
  min7:  root, m3, P5, m7   — D4/q &F4/q &A4/q &C5/q
  m7b5:  root, m3, d5, m7   — B4/q &D5/q &F5/q &A5/q
  dim7:  root, m3, d5, d7   — B4/q &D5/q &F5/q &A-1_5/q

9th chords:
  Maj9:  C E G B D   — C4/q &E4/q &G4/q &B4/q &D5/q
  Dom9:  C E G Bb D  — C4/q &E4/q &G4/q &B-1_4/q &D5/q
  min9:  C Eb G Bb D — C4/q &E-1_4/q &G4/q &B-1_4/q &D5/q

11th chords:
  Dom11: C E G Bb D F — typically voiced omitting the 3rd
  min11: C Eb G Bb D F

13th chords:
  Dom13: C E G Bb D A — voiced selectively (rarely all 6 tones)
  Maj13: C E G B D A

Compact notation — jazz ii-V-I with 7ths and 9ths in C:
  Dm9:   D4/q &F4/q &A4/q &C5/q &E5/q
  G9:    G4/q &B4/q &D5/q &F5/q &A5/q
  Cmaj9: C4/q &E4/q &G4/q &B4/q &D5/q

2.6  SUSPENSIONS AND RETARDATIONS
------------------------------------
4-3 suspension: The 4th above the bass resolves down to the 3rd.
  Example in C: F4 over C bass resolves to E4.
    P1 M1: C5/q F5/q E5/h
    P2 M1: C3/w

9-8 suspension: The 9th above the bass resolves to the octave.
  Example in C: D5 over C bass resolves to C5.
    P1 M1: C5/q D5/q C5/h
    P2 M1: C3/w

7-6 suspension: The 7th above the bass resolves down to the 6th.
  Example: B4 over C bass resolves to A4.
    P1 M1: A4/q B4/q A4/h
    P2 M1: C3/w

2-3 suspension (bass suspension): The 2nd in the bass resolves to the 3rd.
  Example: D bass resolving to E over G in upper voice.
    P1 M1: G4/w
    P2 M1: D3/q E3/h

Retardation: Similar to suspension but resolves UP instead of down.
  2-3 retardation: The 2nd above the bass resolves up to the 3rd.
    P1 M1: D5/q E5/h
    P2 M1: C3/w

2.7  NEAPOLITAN CHORD
-----------------------
The Neapolitan chord is a major triad built on the lowered 2nd degree (bII).
In C major/minor: Db-F-Ab (N or bII).
Often appears in first inversion (N6): Db/F = F-Ab-Db.

Compact notation:
  Neapolitan in C minor:
    P1 M1: F4/q &Ab4/q &D-1_5/q
    P2 M1: F3/w

  Progression: i → N6 → V → i in C minor:
    P1 M1: C5/q &E-1_5/q &G5/q F5/q &A-1_5/q &D-1_5/q G4/q &B4/q &D5/q C5/q &E-1_5/q &G5/q
    P2 M1: C3/q C3/q F3/q F3/q G3/q G3/q C3/q C3/q

2.8  AUGMENTED SIXTH CHORDS
------------------------------
Italian sixth (in C minor): Ab-C-F#  — It+6
  P1 M1: Ab4/q &C5/q &F+1_5/q
  P2 M1: Ab3/w

French sixth (in C minor): Ab-C-D-F#  — Fr+6
  P1 M1: Ab4/q &C5/q &D5/q &F+1_5/q
  P2 M1: Ab3/w

German sixth (in C minor): Ab-C-Eb-F#  — Gr+6
  P1 M1: Ab4/q &C5/q &E-1_5/q &F+1_5/q
  P2 M1: Ab3/w

These typically resolve to V or I6-4. The +6 interval (Ab to F#) expands
outward to an octave (G to G).

2.9  CHROMATIC MEDIANT RELATIONSHIPS
---------------------------------------
Chromatic mediants are chords whose roots are a third apart, with one chord
altered to share the same quality (both major or both minor).

C major chromatic mediants:
  E major: C → E (root up by M3)
  Ab major: C → Ab (root down by M3)
  A major: C → A (root up by m3)
  Eb major: C → Eb (root down by m3)

Compact notation — chromatic mediant progression:
    P1 M1: C4/q &E4/q &G4/q E4/q &G+1_4/q &B4/q
    P2 M1: C3/w E3/w

C minor chromatic mediants:
  Eb major: Cm → Eb (root up by m3)
  A major: Cm → A (root up by M3)
  Ab major: Cm → Ab (root down by m3)
  E major: Cm → E (root down by M3)

=============================================================================
3. COUNTERPOINT AND VOICE LEADING RULES
=============================================================================

3.1  SPECIES COUNTERPOINT BASICS
----------------------------------
First species (note against note):
  - Each note in the counterpoint corresponds to one note in the cantus firmus.
  - Use primarily consonant intervals: P1, m3, M3, P5, m6, M6, P8.
  - Avoid P4 as a dissonance against the bass (it is consonant between upper voices).
  - Begin and end on perfect consonances (P1, P5, P8).
  - Move mostly by step; occasional leaps up to a P5 or m6.

  Example — C major, counterpoint above cantus firmus:
    Cantus:   C2/q D2/q E2/q F2/q G2/q F2/q E2/q D2/q C2/w
    CP above: E3/q F3/q G3/q A3/q G3/q A3/q G3/q F3/q E3/w

Second species (two notes against one):
  - Two counterpoint notes per cantus note.
  - First note must be consonant; second may be a passing dissonance.
  - Accented dissonances only as passing tones on weak beats.

Third species (four notes against one):
  - Four counterpoint notes per cantus note.
  - May use passing tones, neighbor tones, consonant skips.
  - Dissonances only on unaccented beats or as neighbor tones.

Fourth species (suspensions):
  - Tied notes creating suspensions: 9-8, 7-6, 4-3, 2-3.
  - The dissonance resolves down by step.
  - Example: 7-6 suspension over a cantus note.
    P1 M1: B4/h A4/h
    P2 M1: C3/w

Fifth species (free counterpoint):
  - Combines all species freely with rhythmic variety.

3.2  PARALLEL MOTION RULES
-----------------------------
CRITICAL RULES:
1. NEVER write parallel perfect 5ths between any two voices.
2. NEVER write parallel octaves (or unisons) between any two voices.
3. Avoid parallel perfect 4ths between an upper voice and the bass
   (the P4 above the bass is a dissonance). Parallel 4ths between
   two inner voices or between soprano and alto are acceptable.

BAD — Parallel 5ths (C5+G5 moving to D5+A5):
  P1 M1: C5/q D5/q
  P2 M1: G4/q A4/q
  → The intervals are both 5ths, moving in parallel — FORBIDDEN.

BAD — Parallel octaves (C4+C5 moving to D4+D5):
  P1 M1: C5/q D5/q
  P2 M1: C4/q D4/q
  → Both voices move the same direction by the same interval — FORBIDDEN.

GOOD — Contrary motion avoids parallels:
  P1 M1: C5/q D5/q
  P2 M1: G4/q F4/q
  → Voices move in opposite directions — NO parallel issue.

GOOD — Oblique motion (one voice holds):
  P1 M1: C5/q D5/q
  P2 M1: G4/h
  → One voice stationary — NO parallel issue.

3.3  HIDDEN (DIRECT) 5THS AND OCTAVES
----------------------------------------
Avoid similar motion into a perfect 5th or octave in the outer voices
(soprano and bass), especially when both leap (move by more than a step).

BAD — Hidden 5th (outer voices in similar motion, both leap, arriving at P5):
  P1 M1: E3/h G3/h        (soprano: E3 leaps up m3 to G3)
  P2 M1: B2/h C3/h        (bass: B2 steps up m2 to C3)
  → E3 over B2 = P4 (not a 5th). G3 over C3 = P5 (arrived at a 5th!).
  → Both voices move upward, soprano leaps → hidden 5th. AVOID.

GOOD — Contrary motion avoids hidden 5ths:
  P1 M1: E3/h G3/h        (soprano moves up)
  P2 M1: C3/h B2/h        (bass moves down — contrary motion)
  → Voices move in opposite directions — no hidden 5th.

OK if one voice moves by step while the other also steps:
  P1 M1: F3/h G3/h        (soprano steps up M2)
  P2 M1: B2/h C3/h        (bass steps up m2)
  → Both step up into a P5, but with no leaps this is borderline acceptable
  → in most styles. Strict counterpoint still avoids this.

3.4  TENDENCY TONE RESOLUTION
-------------------------------
Leading tone (7th scale degree) MUST resolve up to the tonic:
  In C major: B4 → C5 (leading tone resolves up)
  In G major: F#4 → G4

7th of a chord resolves DOWN to the 3rd of the next chord:
  In G7 resolving to C: F4 → E4 (7th of G7 resolves down)
  Example:
    P1 M1: B4/q &D5/q F4/q E4/q
    P2 M1: G3/q &B3/q C3/q &E3/q

Diminished 5th resolves inward:
  B4-F5 → C5-E5 (B up, F down)
  Example:
    P1 M1: B4/q &F5/q C5/q &E5/q
    P2 M1: G3/q &B3/q C3/q &E3/q

Augmented 4th resolves outward:
  F4-B4 → E4-C5 (F down, B up)

3.5  SMOOTH VOICE LEADING
---------------------------
Move each voice by the smallest possible interval between chords.
Keep common tones when chords share pitches.

Example — Smooth voice leading from C to Am:
  C:  C4 E4 G4    →  Am:  C4 E4 A4
  Common tones: C, E.  Only G moves down to A (step).

Compact notation:
  P1 M1: C4/q &E4/q &G4/q C4/q &E4/q &A4/q
  P2 M1: C3/w A2/w

Example — Smooth voice leading from F to G:
  F:  F4 A4 C5    →  G:  F4 B4 D5
  Common tone: F.  A moves up to B (step). C moves up to D (step).

  P1 M1: F4/q &A4/q &C5/q F4/q &B4/q &D5/q
  P2 M1: F3/w G3/w

3.6  DOUBLING RULES IN 4-PART WRITING
---------------------------------------
In root-position triads:
  - DOUBLE THE ROOT (most common and preferred).
  - You may triple the root.
  - NEVER double the leading tone (7th scale degree).
  - NEVER double the chromatic altered tone (e.g., in secondary dominants).

In first-inversion triads (6 chords):
  - You may double the soprano note.
  - Prefer doubling the root or 3rd of the chord.

In 7th chords:
  - Root position: complete chord (all 4 tones), or omit the 5th.
  - DO NOT omit the 7th or 3rd.
  - DO NOT double the 7th.

Example — Correct doubling in C major I-V7-I:
  P1 M1: C5/q B4/q C5/q     (soprano: C→B→C)
  P2 M1: E4/q F4/q E4/q     (alto: E→F→E)
  P3 M1: G4/q G4/q G4/q     (tenor: G→G→G, common tone)
  P4 M1: C3/q G2/q C3/q     (bass: root→root→root)

BAD — Doubling the leading tone:
  P1 M1: B4/q C5/q           (B is leading tone in C)
  P2 M1: B4/q C5/q           (DOUBLED leading tone — AVOID)

=============================================================================
4. MAQAM AND MICROTONAL SYSTEMS
=============================================================================

4.1  ARABIC MAQAM SYSTEM
---------------------------
Arabic maqamat use quarter-tones notated as:
  -0.5 = quarter-flat (Arabic: 3/4 flat, between natural and flat)
  +0.5 = quarter-sharp (Arabic: 3/4 sharp, between natural and sharp)
  -1   = flat (standard half-flat)
  +1   = sharp (standard half-sharp)

Each maqam is defined by a scale (starting tone + interval pattern) and
a set of traditionally prescribed modulations.

Rast (D, most foundational maqam):
  Scale: D  E-0.5  F  G  A  B-0.5  C  D
  Intervals: [1, 0.75, 0.25, 1, 1, 0.75, 0.25] (in semitones)
  Starting on D:
    D  E-0.5_4  F4  G4  A4  B-0.5_4  C5  D5
  Common modulations: Rast → Bayati, Rast → Segah, Rast → Hijaz
  Example phrase:
    P1 M1: D4/q E-0.5_4/q F4/q G4/q A4/q B-0.5_4/q A4/q G4/h

Bayati (D, most popular maqam):
  Scale: D  E-0.5  F  G  A  Bb  C  D
  (Starting on D, with E quarter-flat)
    D4  E-0.5_4  F4  G4  A4  B-1_4  C5  D5
  Common modulations: Bayati → Hijaz, Bayati → Rast, Bayati → Kurd
  Example phrase:
    P1 M1: D4/q E-0.5_4/q F4/q G4/q A4/h G4/q F4/q
    P1 M2: E-0.5_4/q D4/q E-0.5_4/q F4/q G4/h

Hijaz (D, distinctive augmented second):
  Scale: D  Eb  F#  G  A  Bb  C  Db
    D4  E-1_4  F+1_4  G4  A4  B-1_4  C5  D-1_5
  The augmented 2nd (Eb to F#) gives Hijaz its characteristic sound.
  Common modulations: Hijaz → Rast, Hijaz → Bayati, Hijaz → Kurd
  Example phrase:
    P1 M1: D4/q E-1_4/q F+1_4/q G4/q A4/q B-1_4/q A4/q G4/h

Kurd (D, minor-flavored):
  Scale: D  Eb  F  G  A  Bb  C  D
    D4  E-1_4  F4  G4  A4  B-1_4  C5  D5
  This is equivalent to the Phrygian mode or a natural minor starting on D.
  Common modulations: Kurd → Hijaz, Kurd → Bayati, Kurd → Nawa Athar
  Example phrase:
    P1 M1: D4/q E-1_4/q F4/q G4/h A4/q B-1_4/q A4/h

Segah (E, with quarter-flat):
  Scale: E-0.5  F  G  A  B-0.5  C  D  E-0.5
    E-0.5_4  F4  G4  A4  B-0.5_4  C5  D5  E-0.5_5
  The tonic (E-0.5) is a quarter-tone, giving this maqam its ethereal quality.
  Common modulations: Segah → Rast, Segah → Huzzam, Segah → Muhayyar
  Example phrase:
    P1 M1: E-0.5_4/q F4/q G4/q A4/q B-0.5_4/q A4/q G4/h

Huzzam (E, closely related to Segah):
  Scale: E-0.5  F  G  Ab  B-0.5  C  D  E-0.5
    E-0.5_4  F4  G4  A-1_4  B-0.5_4  C5  D5  E-0.5_5
  Example phrase:
    P1 M1: E-0.5_4/q F4/q G4/q A-1_4/q B-0.5_4/q A-1_4/q G4/h

Saba (D, distinctive with quarter-flats):
  Scale: D  E-0.5  F  G  A  Bb  C  Db  (ascending)
  Descending often: D  C  Bb  A  G  F  E-0.5  D
    D4  E-0.5_4  F4  G4  A4  B-1_4  C5  D-1_5
  The descending form uses a lowered 7th and 8th.
  Common modulations: Saba → Bayati, Saba → Hijaz
  Example phrase:
    P1 M1: D4/q E-0.5_4/q F4/q G4/h A4/q B-1_4/q A4/h

Nawa Athar (C, with augmented 2nd and quarter-tone):
  Scale: C  Db  E  F  G  Ab  B  C  (with quarter-flat 2nd and 6th)
  More precisely: C  D-0.5  E  F  G  A-0.5  B  C
    C4  D-0.5_4  E4  F4  G4  A-0.5_4  B4  C5
  Example phrase:
    P1 M1: C4/q D-0.5_4/q E4/q F4/q G4/q A-0.5_4/q G4/q F4/h

Ajam (Bb or C, major-sounding):
  Scale on C: C  D  E  F  G  A  Bb  C  (Mixolydian-like)
  Scale on Bb: Bb  C  D  Eb  F  G  A  Bb  (major-sounding)
  On C: C4  D4  E4  F4  G4  A4  B-1_4  C5
  Example phrase:
    P1 M1: C4/q D4/q E4/q F4/h G4/q A4/q G4/q F4/h

Nakriz (D, with augmented 2nd):
  Scale: D  E  F  G  A  Bb  C#  D  (upper tetrachord like Hijaz)
  More precisely: D  E  F  G  A  B-0.5  C+1  D
    D4  E4  F4  G4  A4  B-0.5_4  C+1_4  D5
  Example phrase:
    P1 M1: D4/q E4/q F4/q G4/q A4/q B-0.5_4/q C+1_4/q D5/h

Sikan (E, segah-based with modulation):
  Scale: E-0.5  F  G  A  Bb  C#  D  E-0.5
    E-0.5_4  F4  G4  A4  B-1_4  C+1_4  D5  E-0.5_5
  Related to Segah but with raised 6th.
  Example phrase:
    P1 M1: E-0.5_4/q F4/q G4/q A4/q B-1_4/q C+1_4/q D5/q E-0.5_5/h

Iraqi (Bb, with quarter-flats):
  Scale: Bb  C  Db  Eb  F  Gb  Ab  Bb
  With quarter-tones: Bb  C  D-0.5  Eb  F  G-0.5  Ab  Bb
    B-1_3  C4  D-0.5_4  E-1_4  F4  G-0.5_4  A-1_4  B-1_4
  Example phrase:
    P1 M1: B-1_3/q C4/q D-0.5_4/q E-1_4/q F4/q G-0.5_4/q F4/q E-1_4/h

Rahat al-Arwah (D, rare maqam):
  Scale: D  E  F#  G  A  Bb  C#  D
    D4  E4  F+1_4  G4  A4  B-1_4  C+1_4  D5
  The upper tetrachord resembles Nakriz.
  Example phrase:
    P1 M1: D4/q E4/q F+1_4/q G4/q A4/q B-1_4/q C+1_4/q D5/h

4.2  TURKISH MAKAM SYSTEM
----------------------------
Turkish makamlar use a 24-tone comma system. Quarter-tones in compact notation:
  -0.5 = bakiye flat (small flat, ~1 comma = ~22 cents)
  +0.5 = bakiye sharp
  -1   = koma flat (standard flat, ~5 commas = ~100 cents)
  +1   = koma sharp

Note: In the Turkish system, the exact intonation of quarter-tones differs
slightly from Arabic, but we approximate with the same alter notation.

Hicaz (D, Turkish equivalent of Hijaz):
  Scale: D  E-1  F+1  G  A  B-1  C  D-1  (ascending)
         D  C  B-1  A  G  F+1  E-1  D    (descending)
    D4  E-1_4  F+1_4  G4  A4  B-1_4  C5  D-1_5
  Example phrase:
    P1 M1: D4/q E-1_4/q F+1_4/q G4/q A4/q B-1_4/q A4/q G4/h

Rast (C, Turkish — similar to Arabic Rast but starting on C):
  Scale: C  D  E-0.5  F  G  A  B-0.5  C
    C4  D4  E-0.5_4  F4  G4  A4  B-0.5_4  C5
  Example phrase:
    P1 M1: C4/q D4/q E-0.5_4/q F4/q G4/h A4/q B-0.5_4/q C5/h

Ussak (A, similar to Arabic Bayati on A):
  Scale: A  B-0.5  C  D  E  F  G  A
    A4  B-0.5_4  C5  D5  E5  F5  G5  A5
  Example phrase:
    P1 M1: A4/q B-0.5_4/q C5/q D5/q E5/h D5/q C5/h

Huseyni (A, similar to Bayati with different upper tetrachord):
  Scale: A  B-0.5  C  D  E  F  G  A
  (Nearly identical to Ussak; the distinction is in melodic development)
    A4  B-0.5_4  C5  D5  E5  F5  G5  A5
  Example phrase:
    P1 M1: A4/h B-0.5_4/q C5/q D5/q E5/h D5/q C5/h

Kurdi (A, similar to Kurd on A):
  Scale: A  B-1  C  D  E  F  G  A
    A4  B-1_4  C5  D5  E5  F5  G5  A5
  Example phrase:
    P1 M1: A4/q B-1_4/q C5/q D5/h E5/q F5/q E5/h

Segah (B, Turkish):
  Scale: B-0.5  C  D  E  F  G  A  B-0.5
    B-0.5_3  C4  D4  E4  F4  G4  A4  B-0.5_4
  Example phrase:
    P1 M1: B-0.5_3/q C4/q D4/q E4/h F4/q G4/q A4/q B-0.5_4/h

4.3  PERSIAN DASTGAH SYSTEM
------------------------------
Persian music uses the dastgah system, with microtones described as koron
(half-flat, ~-0.75 semitones, notated as -0.5 in our system) and sori
(half-sharp, ~+0.75 semitones, notated as +0.5).

Dastgah-e Shur (C, most important dastgah):
  Scale: C  D  Eb  F  G  Ab  Bb  C  (descending: C Bb Ab G F Eb D C)
  With koron: C  D  E-0.5  F  G  A-0.5  Bb  C
    C4  D4  E-0.5_4  F4  G4  A-0.5_4  B-1_4  C5
  Example phrase:
    P1 M1: C4/q D4/q E-0.5_4/q F4/h G4/q A-0.5_4/q G4/q F4/h

Dastgah-e Mahur (C, equivalent to major scale):
  Scale: C  D  E  F  G  A  B  C
    C4  D4  E4  F4  G4  A4  B4  C5
  Example phrase:
    P1 M1: C4/q D4/q E4/q F4/h G4/q A4/q B4/q C5/h

Dastgah-e Segah (E-flat with koron):
  Scale: E-0.5  F  G  Ab  Bb  C  D  E-0.5
    E-0.5_4  F4  G4  A-1_4  B-1_4  C5  D5  E-0.5_5
  Example phrase:
    P1 M1: E-0.5_4/q F4/q G4/q A-1_4/q B-1_4/q C5/q D5/q E-0.5_5/h

Dastgah-e Chahargah (C or G):
  Scale: C  D  Eb  F  G  Ab  B  C  (with koron on 2nd sometimes)
  More precisely: C  D  E-0.5  F  G  A-0.5  B  C
    C4  D4  E-0.5_4  F4  G4  A-0.5_4  B4  C5
  Example phrase:
    P1 M1: C4/q D4/q E-0.5_4/q F4/h G4/q A-0.5_4/q B4/q C5/h

Dastgah-e Nava (D or G):
  Scale: D  E  F  G  A  Bb  C  D
  With microtones: D  E-0.5  F  G  A  B-0.5  C  D
    D4  E-0.5_4  F4  G4  A4  B-0.5_4  C5  D5
  Example phrase:
    P1 M1: D4/q E-0.5_4/q F4/q G4/h A4/q B-0.5_4/q A4/q G4/h

Dastgah-e Dashti (D or A):
  Scale: D  Eb  F  G  A  Bb  C  D
  With koron: D  E-0.5  F  G  A  B-0.5  C  D
    D4  E-0.5_4  F4  G4  A4  B-0.5_4  C5  D5
  Example phrase:
    P1 M1: D4/q E-0.5_4/q F4/q G4/q A4/q B-0.5_4/q A4/q G4/h

4.4  MAQAM MODULATIONS
-------------------------
Modulations move between maqamat that share common tones or pivot notes.
A modulation must feel natural — use a common tone as a bridge.

Rast → Bayati (via G or D):
  Rast ending on G → Bayati starting on D (G is 4th of Bayati)
    P1 M1: G4/h A4/q B-0.5_4/q
    P1 M2: D4/q E-0.5_4/q F4/q G4/q A4/q B-1_4/q A4/q G4/h

Rast → Segah (via B-0.5):
  Rast ending on B-0.5 → pivot to Segah on E-0.5
    P1 M1: B-0.5_4/q A4/q G4/q F4/q
    P1 M2: E-0.5_4/q F4/q G4/q A4/q B-0.5_4/q A4/q G4/h

Bayati → Hijaz (via A or D):
  Bayati ending on A → Hijaz starting on D (A is 5th of Hijaz on D)
    P1 M1: A4/q B-1_4/q A4/q G4/h
    P1 M2: D4/q E-1_4/q F+1_4/q G4/q A4/q B-1_4/q A4/q G4/h

Hijaz → Kurd (via D):
  Hijaz on D → Kurd on D (share same tonic, different character)
    P1 M1: D4/q E-1_4/q F+1_4/q G4/h A4/q B-1_4/q A4/h
    P1 M2: D4/q E-1_4/q F4/q G4/h A4/q B-1_4/q A4/q G4/h

4.5  MICROTIONAL ORNAMENTATION
---------------------------------
Glissandi (portamento between quarter-tones):
  Slide between D4 and E-0.5_4:
    P1 M1: D4/h D4/e8 E-0.5_4/e8
  In compact notation, use rapid chromatic/quarter-tone approach notes.

Vibrato: Not directly notatable in compact notation. Imply by repeating
  the note with slight quarter-tone inflection:
    P1 M1: E-0.5_4/s16 E4/s16 E-0.5_4/s16 E4/s16 E-0.5_4/h

Quarter-tone inflections (grace-note approach):
  Approach a quarter-tone from a semitone above or below:
    P1 M1: F4/s16 E-0.5_4/q F4/s16 E-0.5_4/q D4/h

Quarter-tone trills:
  Alternate rapidly between a note and its quarter-tone neighbor:
    P1 M1: E4/e8 E-0.5_4/e8 E4/e8 E-0.5_4/e8 E4/q D4/h

4.6  NOTATING MAQAM-BASED COMPOSITIONS
-----------------------------------------
When composing in a maqam:
1. Establish the tonic in the first measure.
2. Ascend the scale gradually in the first 2-4 measures.
3. Emphasize the characteristic intervals of the maqam.
4. Modulate to related maqamat in the middle section.
5. Return to the original maqam for the final cadence.
6. Use quarter-tone alters CONSISTENTLY — do not mix with standard
   chromaticism unless modulating.

Complete example — Bayati taqsim (8 measures, solo oud):
  P1 M1: D4/q R/q D4/q E-0.5_4/q F4/q G4/q A4/h
  P1 M2: A4/q B-1_4/q A4/q G4/q F4/q E-0.5_4/q D4/h
  P1 M3: D4/q E-0.5_4/q F4/q G4/h A4/q B-1_4/q A4/h
  P1 M4: G4/q F4/q E-0.5_4/q D4/q E-0.5_4/e8 F4/e8 D4/h
  P1 M5: D4/q E-0.5_4/q F+1_4/q G4/h A4/q B-1_4/q A4/h
  P1 M6: G4/q F4/q E-0.5_4/q D4/q E-1_4/q F+1_4/q E-1_4/h
  P1 M7: D4/q E-1_4/q F4/q G4/q A4/q B-1_4/q A4/q G4/h
  P1 M8: D4/q E-0.5_4/q F4/q E-0.5_4/q D4/w

=============================================================================
5. MUSICAL FORM AND STRUCTURE
=============================================================================

5.1  PHRASE STRUCTURE
------------------------
Antecedent-consequent period (4+4 bars):
  The antecedent phrase ends with a half cadence (V).
  The consequent phrase ends with a perfect authentic cadence (I).
  Example in C major (8-bar period):
    P1 M1: C5/q D5/q E5/q G5/q     (antecedent begins)
    P1 M2: F5/q E5/q D5/q C5/q
    P1 M3: D5/q E5/q F5/q A5/q
    P1 M4: G5/h R/h                   (half cadence on V)
    P1 M5: C5/q D5/q E5/q G5/q     (consequent begins, similar to antecedent)
    P1 M6: F5/q E5/q D5/q C5/q
    P1 M7: D5/q E5/q F5/q D5/q
    P1 M8: C5/w                       (perfect authentic cadence on I)

5.2  PERIOD FORMS
--------------------
Parallel period: Antecedent and consequent begin identically.
  M1-M4: C D E G | F E D C | D E F A | G(half cadence)
  M5-M8: C D E G | F E D C | D E F D | C(PAC)

Contrasting period: Antecedent and consequent begin differently.
  M1-M4: C D E G | F E D C | D E F A | G(half cadence)
  M5-M8: E F G A | F E D C | B C D B | C(PAC)

Hybrid period: Combines features of both.
  M1-M4: C E G C | B D G B | A C F A | G(half cadence)
  M5-M8: C E G C | D F A D | B G F D | C(PAC)

5.3  SENTENCE FORM
--------------------
Presentation (repeated basic idea) → Continuation → Cadential:
  M1-M2: C E G E | C E G E        (repeated idea)
  M3-M4: F A G F | E D C B       (continuation, fragmentation)
  M5: C5/w                         (cadence)

Compact notation (sentence form, 5 measures):
  P1 M1: C4/q E4/q G4/q E4/q
  P1 M2: C4/q E4/q G4/q E4/q
  P1 M3: F4/q A4/q G4/q F4/q
  P1 M4: E4/q D4/q C4/q B3/q
  P1 M5: C4/w

5.4  BINARY FORM
------------------
Simple binary (AB):
  A section: M1-M8 (establishes tonic, ends on half cadence V or PAC in relative key)
  B section: M9-M16 (contrasts A, returns to tonic for PAC)

  Rounded binary (ABA' within binary):
  A section: M1-M8
  B section: M9-M16 (new material, ends with return of A's opening theme)
  The "rounding" brings back the opening theme at the end of B.

  Balanced binary:
  A section ends with a PAC. B section ends with a PAC in the tonic.
  Both sections are of equal length and end conclusively.

5.5  TERNARY/ABA FORM
-----------------------
A section: Establishes tonic. Ends with PAC.
B section: Contrasting key (often relative major/minor or subdominant).
A' section: Return of A, possibly varied. Ends with PAC.

Example outline (16 bars):
  A (M1-M8): Theme in C major
  B (M9-M12): Theme in A minor
  A' (M13-M16): Theme returns in C major with embellishment

5.6  SONATA FORM
-------------------
Exposition (first theme group → transition → second theme group → closing):
  First theme: In tonic key (e.g., C major).
    P1 M1: C5/q E5/q G5/q C6/q
    P1 M2: B4/q A4/q G4/q F4/q
  Transition: Modulates from tonic to dominant (or relative major in minor).
    P1 M3: G4/q A4/q B4/q C5/q
    P1 M4: D5/q E5/q F+1_5/q G5/q    (modulation to G major)
  Second theme: In new key (G major).
    P1 M5: D5/q G5/q B5/q D6/q
    P1 M6: C5/q E5/q G5/q C6/q
  Closing theme: Confirms new key.
    P1 M7: G5/q B5/q D6/q G6/q
    P1 M8: G5/w

Development: Thematic material fragmented, sequenced, modulating.
  Use sequences, inversions, and contrapuntal techniques.
    P1 M9:  E5/q F5/q G5/q E5/q
    P1 M10: F5/q G5/q A5/q F5/q
    P1 M11: G5/q A5/q B5/q G5/q
    P1 M12: A5/q B5/q C6/q A5/q

Recapitulation: First theme in tonic, second theme in tonic (no modulation).
  First theme: Same as exposition.
    P1 M13: C5/q E5/q G5/q C6/q
    P1 M14: B4/q A4/q G4/q F4/q
  Transition: Altered to stay in tonic.
    P1 M15: G4/q A4/q B4/q C5/q
    P1 M16: C5/q E5/q G5/q C6/q
  Second theme in tonic:
    P1 M17: C5/q E5/q G5/q C6/q
    P1 M18: C5/w

5.7  RONDO FORMS
-------------------
ABACA (5-part rondo):
  A: M1-M8 (tonic)
  B: M9-M16 (contrasting key)
  A: M17-M24 (tonic)
  C: M25-M32 (another contrasting key)
  A: M33-M40 (tonic, with coda)

ABACABA (7-part rondo, sonata-rondo):
  A: M1-M8 (tonic)
  B: M9-M16 (dominant)
  A: M17-M24 (tonic)
  C: M25-M32 (development-like section)
  A: M33-M36 (tonic)
  B: M37-M44 (tonic)
  A: M45-M48 (tonic, with coda)

5.8  THEME AND VARIATIONS
----------------------------
Original theme followed by varied repetitions:

Original theme (C major, 4 bars):
  P1 M1: C4/q D4/q E4/q G4/q
  P1 M2: A4/q G4/q F4/q E4/q
  P1 M3: D4/q E4/q F4/q A4/q
  P1 M4: G4/q E4/q C4/w

Variation 1 — Melodic embellishment:
  P1 M1: C4/e8 D4/e8 E4/e8 F4/e8 G4/e8 A4/e8 G4/q
  P1 M2: A4/e8 G4/e8 F4/e8 E4/e8 D4/e8 E4/e8 F4/q
  P1 M3: D4/e8 E4/e8 F4/e8 G4/e8 A4/e8 B4/e8 A4/q
  P1 M4: G4/e8 F4/e8 E4/e8 D4/e8 C4/q C4/q C4/q

Variation 2 — Harmonic reharmonization:
  P1 M1: C4/q &E4/q &G4/q C4/q &E4/q &G4/q
  P1 M2: A4/q &C5/q &E5/q A4/q &C5/q &F5/q
  P1 M3: D4/q &F4/q &A4/q D4/q &F4/q &B4/q
  P1 M4: G4/q &B4/q &D5/q C4/q &E4/q &G4/q

Variation 3 — Rhythmic transformation (dotted rhythm):
  P1 M1: C4/q. D4/e8 E4/q. G4/e8
  P1 M2: A4/q. G4/e8 F4/q. E4/e8
  P1 M3: D4/q. E4/e8 F4/q. A4/e8
  P1 M4: G4/q. E4/e8 C4/w

Variation 4 — Contrapuntal (invert the melody):
  Original direction: C D E G | A G F E
  Inverted direction:  G F E C | D E F G
  P1 M1: G4/q F4/q E4/q C4/q
  P1 M2: D4/q E4/q F4/q G4/q

Variation 5 — Minor mode transformation:
  P1 M1: C4/q D4/q E-1_4/q G4/q
  P1 M2: A-1_4/q G4/q F4/q E-1_4/q
  P1 M3: D4/q E-1_4/q F4/q A-1_4/q
  P1 M4: G4/q E-1_4/q C4/w

5.9  FUGUE
-------------
Fugue structure:
  1. Exposition: Subject enters in each voice sequentially.
  2. Episodes: Modulatory sections using fragments of the subject.
  3. Middle entries: Subject re-enters in related keys.
  4. Final entry: Subject in tonic, often with stretto.

Subject example (C major):
  P1 M1: C5/q D5/q E5/q G5/q F5/q E5/q D5/q C5/q

Answer (tonal answer in G):
  P1 M2: G5/q A5/q B5/q D6/q C6/q B5/q A5/q G5/q

Countersubject (contrapuntal line against the subject):
  P1 M2: E4/q F4/q G4/q A4/q B4/q A4/q G4/q F4/q

Stretto (subject entries overlap):
  P1 M1: C5/q D5/q E5/q G5/q F5/q E5/q D5/q C5/q
  P2 M1: R/h              C3/q D3/q E3/q G3/q
  P1 M2: G5/q F5/q E5/q D5/q
  P2 M2: F3/q E3/q D3/q C3/q C3/q C3/q C3/q C3/q

5.10  SONG FORMS
-------------------
32-bar AABA (American Songbook form):
  A: M1-M8 (tonic, ends on V or I)
  A': M9-M16 (similar to A, often with variation)
  B: M17-M24 (bridge, new key, new material)
  A'': M25-M32 (return of A, PAC at end)

  Example outline:
    A  (C major): I-vi-ii-V | I-vi-ii-V | I-IV-V-I | I-vi-V-I
    A' (C major): same as A with slight variation
    B  (A major or relative key): III-VI-II-V | III-VI-II-V
    A''(C major): same as A, PAC ending

12-bar blues:
  M1-M4:  I7  I7  I7  I7
  M5-M8:  IV7 IV7 I7  I7
  M9-M12: V7  IV7 I7  V7

  In C:
  P1 M1:  C4/q &E4/q &G4/q &B-1_4/q C4/q &E4/q &G4/q &B-1_4/q
  P1 M2:  C4/q &E4/q &G4/q &B-1_4/q C4/q &E4/q &G4/q &B-1_4/q
  P1 M3:  F4/q &A4/q &C5/q &E-1_5/q F4/q &A4/q &C5/q &E-1_5/q
  P1 M4:  C4/q &E4/q &G4/q &B-1_4/q C4/q &E4/q &G4/q &B-1_4/q
  P1 M5:  G4/q &B4/q &D5/q &F5/q F4/q &A4/q &C5/q &E-1_5/q
  P1 M6:  C4/q &E4/q &G4/q &B-1_4/q G4/q &B4/q &D5/q &F5/q

16-bar forms:
  AABA (16 bars): A(4) A(4) B(4) A(4)
  ABAC (16 bars): A(4) B(4) A(4) C(4)

Through-composed: No repeated sections. Each section has new material.
  Appropriate for narrative or programmatic music.

Strophic: Same music repeated with different lyrics/text.
  A | A | A | A (each stanza uses the same music)

5.11  CADENCE TYPES
----------------------
Perfect authentic cadence (PAC): V → I, both in root position, soprano
  resolves to the tonic.
  P1 M1: G4/q &B4/q &D5/q C5/q &E5/q &G5/q

Half cadence (HC): Ends on V (any chord leading to V).
  P1 M1: C4/q &E4/q &G4/q D4/q &F4/q &A4/q G4/q &B4/q &D5/q

Plagal cadence: IV → I ("Amen" cadence).
  P1 M1: F4/q &A4/q &C5/q C4/q &E4/q &G4/q

Deceptive cadence: V → vi (unexpected).
  P1 M1: G4/q &B4/q &D5/q A4/q &C5/q &E5/q

Phrygian half cadence: iv6 → V (in minor).
  P1 M1: D4/q &F4/q &A4/q E4/q &G4/q &B4/q

=============================================================================
6. THEMATIC DEVELOPMENT
=============================================================================

6.1  REPETITION
------------------
Exact repetition: Repeat the idea identically.
  Original: P1 M1: C4/q E4/q G4/q C5/q
  Repeat:  P1 M2: C4/q E4/q G4/q C5/q

Transposed repetition: Repeat at a different pitch level.
  Original: P1 M1: C4/q E4/q G4/q C5/q
  Up a 5th: P1 M2: G4/q B4/q D5/q G5/q

Rhythmic repetition: Same rhythm, different pitches.
  Original: P1 M1: C4/q E4/q G4/q C5/q
  Same rhythm: P1 M2: F4/q A4/q C5/q F5/q

6.2  SEQUENCE
---------------
Ascending sequence (transposed up by step each time):
  P1 M1: C4/q D4/q E4/q C4/q
  P1 M2: D4/q E4/q F4/q D4/q
  P1 M3: E4/q F4/q G4/q E4/q

Descending sequence (transposed down by step each time):
  P1 M1: G4/q A4/q B4/q G4/q
  P1 M2: F4/q G4/q A4/q F4/q
  P1 M3: E4/q F4/q G4/q E4/q

Real sequence: Exact intervallic transposition (may modulate).
  P1 M1: C4/q E4/q G4/q C5/q      (C major)
  P1 M2: D4/q F+1_4/q A4/q D5/q   (D major — F# for exact transposition)
  P1 M3: E4/q G+1_4/q B4/q E5/q   (E major — G# for exact transposition)

Tonal sequence: Diatonic transposition (stays in key).
  P1 M1: C4/q E4/q G4/q C5/q
  P1 M2: D4/q F4/q A4/q D5/q      (stays in C major, F natural)
  P1 M3: E4/q G4/q B4/q E5/q      (stays in C major)

6.3  INVERSION, RETROGRADE, RETROGRADE INVERSION
--------------------------------------------------
Original melody: C4 E4 G4 C5 B4 A4 G4 F4

Inversion (mirror around the starting note C4):
  Each interval is reversed: up becomes down.
  C4(0) A3(-3) F3(-5) C3(-8) D4(-7) E4(-5) F3(-7) G3(-5)
  In compact notation: C4/q A3/q F3/q C3/q D4/q E4/q F4/q G4/q

Retrograde (played backward):
  Original:    C4 E4 G4 C5 B4 A4 G4 F4
  Retrograde:  F4 G4 A4 B4 C5 G4 E4 C4
  P1 M1: F4/q G4/q A4/q B4/q C5/q G4/q E4/q C4/q

Retrograde inversion (inverted then reversed):
  Original:    C4 E4 G4 C5 B4 A4 G4 F4
  Inverted:    C4 A3 F3 C3 D4 E4 F4 G4
  Retrograde:  G4 F4 E4 D4 C3 F3 A3 C4

6.4  FRAGMENTATION
--------------------
Break a theme into smaller motives and develop them independently.
  Original theme: C4/q E4/q G4/q C5/q B4/q A4/q G4/q F4/q
  Fragment 1: C4/q E4/q (use as a 2-note motive)
  Fragment 2: G4/q C5/q (use as a leap motive)
  Development:
    P1 M1: C4/q E4/q D4/q F4/q
    P1 M2: G4/q C5/q A4/q D5/q

6.5  AUGMENTATION AND DIMINUTION
----------------------------------
Augmentation: Lengthen the note values (doubles, triples, etc.)
  Original:     C4/q E4/q G4/q C5/q   (quarter notes)
  Augmented:    C4/h E4/h G4/h C5/h   (half notes)
  P1 M1: C4/h E4/h G4/h C5/h

Diminution: Shorten the note values.
  Original:     C4/h E4/h G4/h C5/h   (half notes)
  Diminished:  C4/q E4/q G4/q C5/q    (quarter notes)
  P1 M1: C4/q E4/q G4/q C5/q

6.6  ELISION
--------------
Overlap the end of one phrase with the beginning of the next.
  Phrase 1 ends on C5, which is also the start of Phrase 2.
    P1 M1: D4/q E4/q F4/q G4/q     (Phrase 1, ends on G)
    P1 M2: G4/q A4/q B4/q C5/q     (Phrase 2, starts on G — elided)

6.7  EXTENSION AND COMPRESSION
---------------------------------
Extension: Add measures to a phrase beyond its expected length.
  Expected 4-bar phrase extended to 6 bars:
    P1 M1: C4/q D4/q E4/q G4/q
    P1 M2: F4/q E4/q D4/q C4/q
    P1 M3: D4/q E4/q F4/q A4/q     (extension begins)
    P1 M4: G4/q F4/q E4/q D4/q     (extension continues)
    P1 M5: E4/q F4/q G4/q C5/q     (original ending)
    P1 M6: C5/w                       (final cadence)

Compression: Shorten a phrase by removing bars.
  Original 4-bar phrase compressed to 2 bars:
    P1 M1: C4/e8 D4/e8 E4/e8 G4/e8 F4/e8 E4/e8 D4/e8 C4/e8
    P1 M2: C5/w

6.8  VARIATION TECHNIQUES
----------------------------
Melodic embellishment: Add neighbor tones, passing tones, and turns.
  Original:    C4/q E4/q G4/q C5/q
  Embellished: C4/e8 D4/e8 E4/e8 F4/e8 G4/e8 A4/e8 G4/q C5/q

Harmonic reharmonization: Change the chords beneath the same melody.
  Original harmony: I - IV - V - I
  Reharmonized: I - ii7 - V7 - I6-4
  P1 M1: C4/q &E4/q &G4/q D4/q &F4/q &A4/q &C5/q G4/q &B4/q &D5/q C4/q &E4/q &G4/q

Rhythmic transformation: Change the rhythm while keeping pitches.
  Original:    C4/q E4/q G4/q C5/q (all quarters)
  Transformed: C4/h E4/e8 G4/e8 C5/w (half, two eighths, whole)

=============================================================================
7. RHYTHM AND METER
=============================================================================

7.1  SIMPLE METERS
---------------------
2/4 time (2 beats per measure, quarter note = 1 beat):
  Each measure = 2 quarter-note beats. Total divisions = 4 (with divisions=2).
  P1 M1: C4/q E4/q
  P1 M2: D4/q F4/q
  P1 M3: C4/e8 D4/e8 E4/e8 F4/e8

3/4 time (3 beats per measure, quarter note = 1 beat):
  Each measure = 3 quarter-note beats. Total divisions = 6 (with divisions=2).
  P1 M1: C4/q E4/q G4/q
  P1 M2: C4/h E4/q
  P1 M3: C4/e8 D4/e8 E4/e8 F4/q

4/4 time (4 beats per measure, quarter note = 1 beat):
  Each measure = 4 quarter-note beats. Total divisions = 8 (with divisions=2).
  P1 M1: C4/q E4/q G4/q C5/q
  P1 M2: C4/h E4/h
  P1 M3: C4/e8 D4/e8 E4/e8 F4/e8 G4/q C5/q

7.2  COMPOUND METERS
----------------------
6/8 time (2 dotted-quarter beats per measure):
  Each measure = 6 eighth notes = 2 groups of 3.
  Total divisions = 6 (with divisions=2, where eighth = 1, quarter = 2, dotted quarter = 3).
  P1 M1: C4/e8 E4/e8 G4/e8 C5/e8 D5/e8 E5/e8  (two groups of 3)
  P1 M2: C4/q. E4/q.                          (dotted quarter + dotted quarter)

9/8 time (3 dotted-quarter beats per measure):
  Each measure = 9 eighth notes = 3 groups of 3.
  Total divisions = 9 (with divisions=2, where eighth = 1, dotted quarter = 3).
  P1 M1: C4/e8 E4/e8 G4/e8 C5/e8 D5/e8 E5/e8 G5/e8 A5/e8 B5/e8
  P1 M2: C4/q. E4/q. G4/q.

12/8 time (4 dotted-quarter beats per measure):
  Each measure = 12 eighth notes = 4 groups of 3.
  Total divisions = 12 (with divisions=2, where eighth = 1, dotted quarter = 3).
  P1 M1: C4/e8 E4/e8 G4/e8 C5/e8 D5/e8 E5/e8 G5/e8 A5/e8 B5/e8 C6/e8 B5/e8 A5/e8
  P1 M2: C4/q. E4/q. G4/q. C5/q.

7.3  ODD METERS
-----------------
5/4 time (5 quarter-note beats per measure):
  Common groupings: 3+2 or 2+3.
  P1 M1: C4/q E4/q G4/q C5/q D5/q  (2+3 grouping)
  P1 M2: C4/q D4/q E4/q F4/q G4/q   (3+2 grouping)

7/8 time (7 eighth notes per measure):
  Common groupings: 2+2+3 or 3+2+2.
  P1 M1: C4/e8 D4/e8 E4/e8 F4/e8 G4/e8 A4/e8 B4/e8  (2+2+3)
  P1 M2: C4/e8 D4/e8 E4/e8 F4/e8 G4/e8 A4/e8 B4/e8  (3+2+2)

5/8 time (5 eighth notes per measure):
  Common groupings: 2+3 or 3+2.
  P1 M1: C4/e8 D4/e8 E4/e8 F4/e8 G4/e8  (2+3)

11/8 time (11 eighth notes per measure):
  Common groupings: 2+2+2+2+3 or similar permutations.
  P1 M1: C4/e8 D4/e8 E4/e8 F4/e8 G4/e8 A4/e8 B4/e8 C5/e8 D5/e8 E5/e8 F5/e8

7.4  SYNCOPATION PATTERNS
---------------------------
Syncopation places accents on normally weak beats or off-beats.

Eighth-note syncopation (anticipate the beat):
  P1 M1: R/e8 C4/e8 R/e8 E4/e8 R/e8 G4/e8 R/e8 C5/e8

Quarter-note syncopation (accent beats 2 and 4 in 4/4):
  P1 M1: C4/e8 R/e8 E4/e8 R/e8 G4/e8 R/e8 C5/e8 R/e8

Offbeat pattern (rest on beat 1):
  P1 M1: R/q C4/q E4/q G4/q
  P1 M2: R/q C5/q B4/q G4/q

7.5  HEMIOLA (3 AGAINST 2)
-----------------------------
In 4/4 time, create a 3+3+2 grouping:
  P1 M1: C4/q. E4/q. G4/q C4/q. E4/q. G4/q

In 3/4 time, create a 2+2+2 grouping over 2 measures:
  P1 M1: C4/h E4/h
  P1 M2: G4/w
  (Sounds like 2 beats per measure across 2 measures of 3/4)

7.6  POLYRHYTHM
------------------
3 against 2 (in 4/4 time, triplets in one voice, duplets in another):
  P1 M1: C4/q E4/q G4/q C5/q
  P2 M1: C3/e8 &E3/e8 &G3/e8 C3/e8 &E3/e8 &G3/e8 C3/e8 &E3/e8 &G3/e8 C3/e8 &E3/e8 &G3/e8

Note: Compact notation does not have explicit triplet support. Approximate
triplets by using e8 values in groups of 3 within a beat, or use s16 values.

2 against 3:
  P1 M1: C4/q. E4/q.      (2 dotted quarters)
  P2 M1: C3/q E3/q G3/q   (3 quarters in same duration)

7.7  SWING VS. STRAIGHT EIGHTHS
-----------------------------------
Swing eighths: The first eighth of each pair is longer (~2/3 of a beat),
the second is shorter (~1/3). Notated as:
  P1 M1: C4/q. E4/e8 G4/q. B4/e8 C5/q. E5/e8

Straight eighths: Equal duration eighth notes.
  P1 M1: C4/e8 E4/e8 G4/e8 B4/e8 C5/e8 E5/e8 G5/e8 B5/e8

When composing jazz or blues, use swing patterns:
  P1 M1: C4/q. E4/e8 G4/q. B4/e8
  P1 M2: A4/q. G4/e8 E4/q. D4/e8

7.8  COMMON RHYTHMIC CELLS
-----------------------------
Habanera rhythm (2+1+1+2 eighth notes in 2/4):
  P1 M1: C4/e8 D4/e8 E4/q F4/q G4/e8 A4/e8

Tango rhythm (dotted pattern in 4/4 or 2/4):
  P1 M1: C4/q. E4/e8 F4/q G4/q. A4/e8 B4/q

Waltz accompaniment (boom-chuck-chuck in 3/4):
  P2 M1: C3/q G3/q G3/q
  P1 M1: E5/q R/q R/q

March rhythm (strong 4/4 with emphasis on beats 1 and 3):
  P2 M1: C3/q R/q G3/q R/q
  P1 M1: C5/q E5/q G5/q C6/q

Siciliana rhythm (6/8 or 12/8 with dotted patterns):
  P1 M1: C4/q. D4/e8 E4/q. F4/e8
  P1 M2: G4/h C5/q.

Bolero rhythm (3+3+2 pattern in 4/4):
  P1 M1: C4/e8 E4/e8 G4/e8 C4/e8 E4/e8 G4/e8 C4/q E4/q

=============================================================================
8. DYNAMICS AND ARTICULATION GUIDANCE
=============================================================================

Compact notation has NO explicit dynamics or articulation marks.  You must
IMPLY these through note density, phrasing, and rhythmic choices.

8.1  PHRASING THROUGH NOTE GROUPING
--------------------------------------
Slur-like patterns: Group notes in pairs or runs to suggest legato phrasing.
  Implied legato: C4/e8 D4/e8 E4/e8 F4/e8 G4/h
  (A run of eighths followed by a long note suggests legato)

  Implied staccato: C4/q R/e8 C4/q R/e8 C4/q R/e8
  (Short notes with rests suggest staccato)

8.2  DENSITY MAPPING
----------------------
More notes per beat = louder (forte implication).
Fewer notes per beat = softer (piano implication).

  Loud passage (many notes): C4/e8 D4/e8 E4/e8 F4/e8 G4/e8 A4/e8 B4/e8 C5/e8
  Soft passage (fewer notes): C4/h E4/h

  Building to a climax: Start sparse, increase density.
  P1 M1: C4/h E4/h                      (piano — 2 notes)
  P1 M2: C4/q E4/q G4/q C5/q           (mezzo-forte — 4 notes)
  P1 M3: C4/e8 D4/e8 E4/e8 F4/e8 G4/e8 A4/e8 B4/e8 C5/e8  (forte — 8 notes)
  P1 M4: C5/w                            (fortissimo — 1 sustained note)

8.3  LONG NOTES AT PHRASE STARTS = EMPHASIS
-----------------------------------------------
Opening a phrase with a long note implies accent or emphasis.
  P1 M1: C5/h D5/q E5/q F5/q   (C5 is emphasized — forte)
  vs.
  P1 M1: C5/e8 D5/e8 E5/e8 F5/e8 G5/q   (no emphasis — piano/allegro)

8.4  RHYTHMIC ACCELERATION TOWARD CADENCES = CRESCENDO
--------------------------------------------------------
Speed up the rhythm approaching a cadence to imply crescendo.
  P1 M1: C5/h D5/q E5/q        (half, then two quarters)
  P1 M2: F5/e8 G5/e8 A5/e8 B5/e8 C6/h  (four eighths, then half — crescendo)

8.5  REST PLACEMENT FOR BREATHING POINTS
-------------------------------------------
Use rests at phrase endings to imply breath marks (for winds) or bow changes
(for strings). This also creates musical "space."

  Wind instrument with breath: C4/q E4/q G4/q C5/q R/e8 R/e8
  String instrument with pause: C4/q E4/q G4/q C5/q R/q

  Punctuation rest (comma in music): C5/q R/q D5/q E5/q
  (The rest creates a moment of silence — a musical breath)

8.6  IMPLIED ARTICULATION PATTERNS
-------------------------------------
Staccato implication: Very short note values with rests between.
  P1 M1: C4/s16 R/s16 E4/s16 R/s16 G4/s16 R/s16 C5/s16 R/s16

Legato implication: Step-wise motion with no rests, longer note values.
  P1 M1: C4/h D4/h E4/h

Accent implication: Leap to a long note.
  P1 M1: C4/q G4/h

Tenuto implication: Long notes with slight pauses (rests) between.
  P1 M1: C4/h R/e8 E4/h R/e8

=============================================================================
9. STYLE-SPECIFIC COMPOSITION GUIDES
=============================================================================

9.1  CLASSICAL PERIOD (Haydn, Mozart, early Beethoven)
---------------------------------------------------------
Characteristics:
  - Periodic phrasing (4+4, 8+8)
  - Alberti bass accompaniment pattern
  - Clear V-I cadences
  - Diatonic harmony with occasional secondary dominants
  - Balanced phrases with clear beginnings and endings
  - Ornamentation: trills, turns, grace notes (approximate with fast notes)

Alberti bass pattern (C major):
  P1 M1: C3/e8 E3/e8 G3/e8 E3/e8 C3/e8 E3/e8 G3/e8 E3/e8

Classical melody over Alberti bass:
  P1 M1: C5/q E5/q G5/q C6/q C3/e8 E3/e8 G3/e8 E3/e8 C3/e8 E3/e8 G3/e8 E3/e8

  P1 M2: B4/q A4/q G4/q F4/q G2/e8 B2/e8 D3/e8 B2/e8 G2/e8 B2/e8 D3/e8 B2/e8

  P1 M3: A4/q G4/q F4/q E4/q F2/e8 A2/e8 C3/e8 A2/e8 F2/e8 A2/e8 C3/e8 A2/e8

  P1 M4: D4/q E4/q D4/q C4/q G2/e8 B2/e8 D3/e8 B2/e8 C2/e8 E2/e8 G2/e8 E2/e8

9.2  ROMANTIC (Chopin, Liszt, Wagner, late Beethoven)
---------------------------------------------------------
Characteristics:
  - Chromatic harmony (diminished 7ths, augmented 6ths, extended chords)
  - Wide melodic intervals (6ths, 7ths, octaves)
  - Rubato implied through tempo changes (use longer/shorter note values)
  - Thick textures (chords, arpeggios, octaves)
  - Modal mixture, Neapolitan chords
  - Frequent modulation to remote keys

Romantic piano example (C minor, arpeggiated, thick texture):
  P1 M1: C5/q E-1_5/q G5/q C6/q C3/e8 &E-1_3/e8 &G3/e8 C3/e8 &E-1_3/e8 &G3/e8 C3/e8 &E-1_3/e8 &G3/e8

  P1 M2: A-1_5/q C5/q E-1_5/q A5/q A-1_2/e8 &C3/e8 &E-1_3/e8 A-1_2/e8 &C3/e8 &E-1_3/e8 A-1_2/e8 &C3/e8 &E-1_3/e8

  P1 M3: D-1_5/q F5/q A-1_5/q D6/q D-1_3/e8 &F3/e8 &A-1_3/e8 D-1_3/e8 &F3/e8 &A-1_3/e8 D-1_3/e8 &F3/e8 &A-1_3/e8

  P1 M4: G5/h C5/w G2/e8 &B2/e8 &D3/e8 G2/e8 &B2/e8 &D3/e8 C2/h C2/h

9.3  BAROQUE (Bach, Handel, Vivaldi)
----------------------------------------
Characteristics:
  - Figured bass (implied chord progressions, notated with chord symbols)
  - Sequences (ascending/descending harmonic sequences)
  - Contrapuntal writing (fugue, invention, canon)
  - Terraced dynamics (implied by texture changes)
  - Ornaments: trills, mordents, turns

Baroque contrapuntal example (2-part invention in C):
  Subject:
    P1 M1: C5/q D5/q E5/q C5/q D5/q E5/q F5/q D5/q
  Countersubject enters:
    P2 M1: R/h C4/q D4/q E4/q
  Development with sequences:
    P1 M2: E5/q F5/q G5/q E5/q F5/q G5/q A5/q F5/q
    P2 M2: E4/q F4/q G4/q E4/q C4/q D4/q E4/q C4/q

9.4  JAZZ (Parker, Davis, Coltrane, Monk)
---------------------------------------------
Characteristics:
  - Extended chords: 7ths, 9ths, 11ths, 13ths
  - ii-V-I progressions (major and minor)
  - Walking bass lines (quarter notes outlining chord tones)
  - Syncopated rhythm
  - Blues scale: C E-1 F F+1 G B-1 C (in C)
  - Bebop scale: C D E F G A B-1 C (dominant bebop in C)
  - Altered dominant: C7(+5, -9) = C E G+1 B-1 D-1

Jazz ii-V-I with walking bass:
  Dm7:  P1 M1: D4/q &F4/q &A4/q &C5/q
  G7:   P2 M1: G2/q B2/q D3/q F3/q
  Cmaj7: P1 M2: C4/q &E4/q &G4/q &B4/q
  P2 M2: C3/q E3/q G3/q B3/q

Jazz blues scale in C (for improvisation):
  P1 M1: C4/q E-1_4/q F4/q F+1_4/q G4/q B-1_4/q C5/q R/q

Swing feel (dotted-quarter + eighth):
  P1 M1: C4/q. E4/e8 G4/q. B4/e8
  P1 M2: A4/q. G4/e8 F4/q. E4/e8

9.5  MINIMALIST (Glass, Reich, Riley)
-----------------------------------------
Characteristics:
  - Repetitive cells (ostinati)
  - Gradual transformation (add/remove/change one note at a time)
  - Phase patterns (same material offset in time)
  - Diatonic or modal harmony
  - Steady pulse throughout

Minimalist example (gradual additive process):
  P1 M1: C4/q E4/q G4/q C5/q
  P1 M2: C4/q E4/q G4/q C5/q
  P1 M3: C4/q E4/q G4/q A4/q C5/q       (added A)
  P1 M4: C4/q E4/q G4/q A4/q C5/q
  P1 M5: C4/q D4/q E4/q G4/q A4/q C5/q   (added D)
  P1 M6: C4/q D4/q E4/q G4/q A4/q C5/q

Phase shifting (two identical parts offset):
  P1 M1: C4/q E4/q G4/q C5/q
  P2 M1: R/e8 C4/e8 E4/e8 G4/e8 C5/e8    (offset by an eighth)

9.6  FILM SCORING (Williams, Zimmer, Horner)
------------------------------------------------
Characteristics:
  - Leitmotif: Recurring theme associated with a character/place/emotion
  - Mood painting: Harmony and rhythm match the visual/emotional content
  - Pedal points: Sustained bass note under changing harmonies
  - Ostinato: Repeated rhythmic/harmonic pattern for tension
  - Wide dynamic range (implied through density changes)

Leitmotif example (heroic theme in C major):
  P1 M1: C5/q E5/q G5/q C6/q G5/q E5/q C5/h

Pedal point with changing harmonies (C pedal):
  P2 M1: C2/w                            (pedal C)
  P1 M1: E4/q &G4/q &C5/q A4/q &C5/q &E5/q

Ostinato pattern for tension (repeating cell):
  P2 M1: C3/e8 E3/e8 G3/e8 C3/e8 C3/e8 E3/e8 G3/e8 C3/e8
  P2 M2: C3/e8 E3/e8 G3/e8 C3/e8 C3/e8 E3/e8 G3/e8 C3/e8
  P1 M1: C5/h G5/h
  P1 M2: E5/h B5/h

9.7  ARABIC/TURKISH TRADITIONAL
----------------------------------
Characteristics:
  - Maqam-based development (not key-based)
  - Taqsim: solo improvisation exploring a maqam
  - Waslah: suite of pieces in one maqam
  - Microtonal ornamentation (quarter-tones, glissandi)
  - Heterophony: multiple instruments play the same melody with variations
  - Iqa'at (rhythmic cycles): specific repeating rhythmic patterns

Taqsim (solo improvisation in Rast maqam):
  P1 M1:  D4/q R/q D4/q E-0.5_4/q F4/q G4/h
  P1 M2:  A4/q G4/q F4/q E-0.5_4/q D4/h
  P1 M3:  D4/q E-0.5_4/q F4/q G4/q A4/q B-0.5_4/q C5/q D5/q
  P1 M4:  C5/q B-0.5_4/q A4/q G4/q F4/q E-0.5_4/q D4/h
  P1 M5:  G4/q A4/q B-0.5_4/q C5/q D5/q C5/q B-0.5_4/q A4/h
  P1 M6:  G4/q A4/q G4/q F4/q E-0.5_4/q D4/q E-0.5_4/q D4/h

Waslah structure (suite in Bayati):
  1. Taqsim (free improvisation)
  2. Dulab (short prelude in the maqam)
  3. Muwashshah (vocal piece with rhythmic cycle)
  4. Layali (vocal improvisation on "Ya Layl")
  5. Long piece (e.g., sama'i or tahmilah)

Iqa'at (rhythmic cycles):
  Maqsum (4/4, 4 beats): DUM-tek-tek-DUM-tek
    P2 M1: D2/q R/q R/q D2/q R/q    (DUM = low, tek = rest/high)

  Baladi (4/4, 4 beats): DUM-DUM-tek-DUM-tek
    P2 M1: D2/q D2/q R/q D2/q R/q

  Saiidi (4/4, 4 beats): DUM-tek-DUM-DUM-tek
    P2 M1: D2/q R/q D2/q D2/q R/q

  Ayyub (2/4, 2 beats): DUM-tek-DUM-tek
    P2 M1: D2/q R/q D2/q R/q

  Masmudi Kabir (8/4, 8 beats): DUM-DUM-tek-tek-DUM-tek-DUM-tek
    P2 M1: D2/q D2/q R/q R/q D2/q R/q D2/q R/q

=============================================================================
10. COMMON COMPOSITION MISTAKES TO AVOID
=============================================================================

10.1  MELODIC ERRORS
----------------------
MISTAKE: Using only step-wise motion.
  Bad:  P1 M1: C4/q D4/q E4/q F4/q G4/q A4/q B4/q C5/q
  Good: P1 M1: C4/q E4/q D4/q G4/q F4/q A4/q G4/q C5/q
  (Mix steps and leaps. Leap to local high/low points, then fill in.)

MISTAKE: Repeating identical rhythmic patterns across all measures.
  Bad:  P1 M1: C4/q E4/q G4/q C5/q
        P1 M2: D4/q F4/q A4/q D5/q
        P1 M3: E4/q G4/q B4/q E5/q
  (All measures are 4 quarter notes — monotonous rhythm.)
  Good: P1 M1: C4/q E4/q G4/q C5/q
        P1 M2: D4/e8 F4/e8 A4/q D5/h
        P1 M3: E4/q G4/e8 A4/e8 B4/h
  (Vary rhythm: mix durations, add rests, use dotted rhythms.)

MISTAKE: Staying in the same octave throughout.
  Bad:  P1 M1: C4/q D4/q E4/q F4/q
        P1 M2: G4/q A4/q B4/q C5/q
        P1 M3: D5/q E5/q F5/q G5/q
  (Linear ascent with no register contrast.)
  Good: P1 M1: C4/q E4/q G4/q C5/q
        P1 M2: A4/q F4/q D5/q G4/q
        P1 M3: E5/q C5/q A4/q F5/q
  (Use register variety: highs and lows, leaps and steps.)

10.2  HARMONIC ERRORS
-----------------------
MISTAKE: Writing all parts moving in parallel (homorhythm).
  Bad:  P1 M1: C5/q E5/q G5/q C6/q    (soprano)
        P2 M1: G4/q B4/q D5/q G5/q    (alto — parallel motion)
        P3 M1: E4/q G4/q B4/q E5/q    (tenor — parallel motion)
        P4 M1: C3/q E3/q G3/q C4/q    (bass — parallel motion)
  (All voices move in the same rhythm and direction.)
  Good: P1 M1: C5/q E5/q G5/q C6/q    (soprano)
        P2 M1: G4/h B4/h                 (alto — different rhythm)
        P3 M1: E4/q R/q G4/q B4/q       (tenor — varied rhythm)
        P4 M1: C3/w                      (bass — sustained)

MISTAKE: Neglecting the bass line.
  The bass line DEFINES the harmony. Without a strong bass, the
  harmonic progression is ambiguous.
  Bad: All parts in treble range, no bass below C3.
  Good: Always include a bass part (piano left hand, cello, bass, etc.)
    P2 M1: C3/q E3/q G3/q C4/q        (clear bass line)

MISTAKE: Writing chord voicings that exceed instrument range.
  Bad:  Writing C0 for flute (below C4).
  Bad:  Writing C8 for cello (above C6).
  Good: Check instrument ranges (see Section 1.2) before composing.

10.3  STRUCTURAL ERRORS
--------------------------
MISTAKE: No phrase structure (beginnings, middles, ends).
  Music needs to breathe. Every phrase should have:
  - A beginning (start on stable tone, establish key)
  - A middle (develop the idea, create tension)
  - An end (resolve to a cadence)

  Bad:  P1 M1: C4/q D4/q E4/q F4/q (continues without cadence for 20 bars)
  Good: P1 M1: C4/q E4/q G4/q C5/q    (beginning — establish C)
        P1 M2: D4/q F4/q A4/q D5/q     (middle — move to V)
        P1 M3: G4/q B4/q D5/q G5/q     (middle — V chord)
        P1 M4: C5/q E5/q G5/q C6/q     (end — PAC in C)

MISTAKE: No contrast or development.
  A piece that repeats the same 4-bar phrase 8 times is boring.
  Use the thematic development techniques from Section 6:
  sequence, inversion, fragmentation, augmentation, etc.

10.4  MICROTIONAL ERRORS
---------------------------
MISTAKE: Using quarter-tones randomly without establishing a maqam context.
  Quarter-tones in Arabic/Turkish/Persian music are NOT arbitrary alterations.
  They belong to specific maqam scales and serve specific scale-degree functions.
  Random quarter-tones sound like intonation errors.

  Bad:  P1 M1: C4/q E-0.5_4/q G+0.5_4/q B-1_4/q
  (E-0.5 and G+0.5 don't belong to the same maqam — sounds like mistakes.)

  Good: P1 M1: D4/q E-0.5_4/q F4/q G4/q A4/q B-1_4/q C5/q D5/q
  (This is Bayati maqam on D — the quarter-flat E and flat B are correct
  scale degrees.)

MISTAKE: Using quarter-tones without consistency within a phrase.
  If you establish a maqam, stay in it (or modulate deliberately).
  Don't switch between maqam and standard chromaticism without context.

  Bad:  P1 M1: D4/q E-0.5_4/q F+1_4/q G4/q A4/q B4/q C+1_5/q D5/q
  (E-0.5 is from Bayati, F+1 is from Hijaz, B is natural — this mixes
  incompatible systems without modulation.)

  Good: P1 M1: D4/q E-0.5_4/q F4/q G4/q A4/q B-1_4/q C5/q D5/q
  (Consistent Bayati maqam — E-0.5 and B-1 are correct throughout.)

MISTAKE: Forgetting to resolve quarter-tone tendency tones.
  In Rast, the B-0.5 (quarter-flat 7th degree) tends to resolve to C
  (the tonic). In Hijaz, the F+1 (sharp 3rd degree) creates tension
  that wants resolution.

  Always follow the characteristic melodic tendencies of each maqam.
  Reference Section 4 for each maqam's scale degrees and typical phrases.

=============================================================================
APPENDIX: QUICK REFERENCE TABLES
=============================================================================

A. MAJOR SCALES (with alter notation)
----------------------------------------
C:  C4 D4 E4 F4 G4 A4 B4 C5
G:  G4 A4 B4 C5 D5 E5 F+1_5 G5
D:  D4 E4 F+1_4 G4 A4 B4 C+1_5 D5
A:  A4 B4 C+1_5 D5 E5 F+1_5 G+1_5 A5
E:  E4 F+1_4 G4 A4 B4 C+1_5 D5 E5
B:  B4 C+1_5 D5 E5 F+1_5 G+1_5 A+1_5 B5
F:  F4 G4 A4 B-1_4 C5 D5 E5 F5
Bb: B-1_3 C4 D4 E-1_4 F4 G4 A4 B-1_4
Eb: E-1_4 F4 G4 A-1_4 B-1_4 C5 D5 E-1_5
Ab: A-1_3 B-1_3 C4 D-1_4 E-1_4 F4 G4 A-1_4
Db: D-1_4 E-1_4 F4 G-1_4 A-1_4 B-1_4 C5 D-1_5
Gb: G-1_3 A-1_3 B-1_3 C4 D-1_4 E-1_4 F4 G-1_4

B. NATURAL MINOR SCALES
--------------------------
A minor: A4 B4 C5 D5 E5 F5 G5 A5
E minor: E4 F+1_4 G4 A4 B4 C5 D5 E5
B minor: B4 C+1_5 D5 E5 F+1_5 G5 A5 B5
F# minor: F+1_4 G+1_4 A4 B4 C+1_5 D5 E5 F+1_5
C# minor: C+1_4 D+1_4 E4 F+1_4 G+1_4 A4 B4 C+1_5
D minor: D4 E4 F4 G4 A4 B-1_4 C5 D5
G minor: G4 A4 B-1_4 C5 D5 E-1_5 F5 G5
C minor: C4 D4 E-1_4 F4 G4 A-1_4 B-1_4 C5
F minor: F4 G4 A-1_4 B-1_4 C5 D-1_5 E-1_5 F5
Bb minor: B-1_4 C5 D-1_5 E-1_5 F5 G-1_5 A-1_5 B-1_5
Eb minor: E-1_4 F4 G-1_4 A-1_4 B-1_4 C-1_5 D-1_5 E-1_5

C. HARMONIC MINOR SCALES
---------------------------
A harmonic minor: A4 B4 C5 D5 E5 F5 G+1_5 A5
E harmonic minor: E4 F+1_4 G4 A4 B4 C5 D+1_5 E5
B harmonic minor: B4 C+1_5 D5 E5 F+1_5 G5 A+1_5 B5
D harmonic minor: D4 E4 F4 G4 A4 B-1_4 C+1_5 D5
G harmonic minor: G4 A4 B-1_4 C5 D5 E-1_5 F+1_5 G5
C harmonic minor: C4 D4 E-1_4 F4 G4 A-1_4 B4 C5

D. MELODIC MINOR SCALES (ascending)
---------------------------------------
A melodic minor: A4 B4 C5 D5 E5 F+1_5 G+1_5 A5
D melodic minor: D4 E4 F4 G4 A4 B4 C+1_5 D5
G melodic minor: G4 A4 B-1_4 C5 D5 E5 F+1_5 G5
C melodic minor: C4 D4 E-1_4 F4 G4 A4 B4 C5

E. CHORD CONSTRUCTION QUICK REFERENCE
----------------------------------------
Major triad:      Root + M3 + P5   — C4 &E4 &G4
Minor triad:      Root + m3 + P5   — C4 &E-1_4 &G4
Diminished triad: Root + m3 + d5   — C4 &E-1_4 &G-1_4
Augmented triad:  Root + M3 + A5   — C4 &E4 &G+1_4
Dom7:             Root + M3 + P5 + m7  — C4 &E4 &G4 &B-1_4
Maj7:             Root + M3 + P5 + M7  — C4 &E4 &G4 &B4
min7:             Root + m3 + P5 + m7  — C4 &E-1_4 &G4 &B-1_4
dim7:             Root + m3 + d5 + d7  — C4 &E-1_4 &G-1_4 &A3
min7b5:           Root + m3 + d5 + m7  — C4 &E-1_4 &G-1_4 &B-1_4
sus2:             Root + M2 + P5   — C4 &D4 &G4
sus4:             Root + P4 + P5   — C4 &F4 &G4
add9:             Root + M3 + P5 + M9  — C4 &E4 &G4 &D5
6 chord:           Root + M3 + P5 + M6  — C4 &E4 &G4 &A4

F. INTERVAL DISTANCES (in semitones)
---------------------------------------
m2 = 1 semitone  (C to C#, C to D-1_4)
M2 = 2 semitones (C to D)
m3 = 3 semitones (C to E-1_4)
M3 = 4 semitones (C to E)
P4 = 5 semitones (C to F)
A4/d5 = 6 semitones (C to F+1_4 or C to G-1_4)
P5 = 7 semitones (C to G)
m6 = 8 semitones (C to A-1_4)
M6 = 9 semitones (C to A)
m7 = 10 semitones (C to B-1_4)
M7 = 11 semitones (C to B)
P8 = 12 semitones (C to C5)

Quarter-tone intervals:
  Quarter-tone = 0.5 semitones (C to C+0.5_4)
  3/4 tone = 1.5 semitones (C to D-0.5_4, or minor second plus quarter-tone)

G. COMMON PROGRESSIONS IN COMPACT NOTATION
----------------------------------------------
I-IV-V-I in C:
  P1 M1: C4/q &E4/q &G4/q F4/q &A4/q &C5/q G4/q &B4/q &D5/q C4/q &E4/q &G4/q

I-vi-IV-V in C:
  P1 M1: C4/q &E4/q &G4/q A4/q &C5/q &E5/q F4/q &A4/q &C5/q G4/q &B4/q &D5/q

I-vi-ii-V in C:
  P1 M1: C4/q &E4/q &G4/q A3/q &C4/q &E4/q D4/q &F4/q &A4/q G4/q &B4/q &D5/q

ii-V-I in C (jazz):
  P1 M1: D4/q &F4/q &A4/q &C5/q G4/q &B4/q &D5/q &F5/q C4/q &E4/q &G4/q &B4/q

Blues I7-IV7-V7 in C:
  P1 M1: C4/q &E4/q &G4/q &B-1_4/q F4/q &A4/q &C5/q &E-1_5/q G4/q &B4/q &D5/q &F5/q

Minor i-iv-V-i in A minor:
  P1 M1: A3/q &C4/q &E4/q D3/q &F4/q &A4/q E3/q &G+1_3/q &B4/q A3/q &C4/q &E4/q

Circle of fifths: C-F-Bb-Eb-Ab-Db-Gb-B-E-A-D-G-C
  P1 M1: C4/q F3/q B-1_3/q E-1_3/q A-1_3/q D-1_3/q G-1_3/q B3/q E3/q A3/q D3/q G3/q C4/q

H. CADENCE FORMULAS IN COMPACT NOTATION
------------------------------------------
PAC (V-I in C):
  P1 M1: G4/q &B4/q &D5/q C5/q &E5/q &G5/q

HC (ends on V in C):
  P1 M1: C4/q &E4/q &G4/q G4/q &B4/q &D5/q

Plagal (IV-I in C):
  P1 M1: F4/q &A4/q &C5/q C4/q &E4/q &G4/q

Deceptive (V-vi in C):
  P1 M1: G4/q &B4/q &D5/q A4/q &C5/q &E5/q

Phrygian HC (iv6-V in A minor):
  P1 M1: D4/q &F4/q &A4/q E4/q &G+1_4/q &B4/q

=============================================================================
END OF COMPOSITION SKILLS REFERENCE
=============================================================================
"""

# ---------------------------------------------------------------------------
# Section extraction for context-aware prompting
# ---------------------------------------------------------------------------

_SECTION_KEYWORDS = {
    "intro": ["notation", "format", "reference"],
    "instruments": [
        "instrument", "piano", "violin", "viola", "cello", "guitar", "flute",
        "oboe", "clarinet", "bass", "trumpet", "range", "clef", "staff",
        "grand staff", "idiomatic", "double stop", "arpeggio", "open string"
    ],
    "harmony": [
        "harmony", "chord", "progression", "diatonic", "dominant", "secondary",
        "modulation", "key", "tonal", "cadence", "neapolitan", "augmented",
        "chromatic", "extended", "suspension", "7th", "9th", "11th", "13th",
        "modal interchange", "borrowed", "mediant", "secondary dominant",
        "diminished", "augmented", "major", "minor", "triad", "seventh"
    ],
    "counterpoint": [
        "counterpoint", "voice leading", "parallel", "fifth", "octave",
        "species", "canon", "fugue", "inversion", "retrograde", "cantus",
        "tendency tone", "leading tone", "doubling", "oblique", "contrary",
        "hidden fifth", "direct octave", "smooth voice", "common tone"
    ],
    "maqam": [
        "maqam", "microtonal", "quarter-tone", "quarter tone", "arabic",
        "turkish", "persian", "rast", "bayati", "hijaz", "kurd", "segah",
        "saba", "dastgah", "makam", "hicaz", "ussak", "huseyni", "koron",
        "sori", "glissando", "vibrato", "ornament", "taqsim", "waslah",
        "iqa", "oud", "heterophony", "sikan", "nawa athar", "nakriz",
        "iraqi", "rahat", "ajam", "chahargah", "mahur", "shur", "nava",
        "dashti", "kurdi", "ney", "darbuka", "qanun"
    ],
    "form": [
        "form", "structure", "binary", "ternary", "sonata", "rondo",
        "theme and variation", "fugue", "phrase", "period", "sentence",
        "exposition", "development", "recapitulation", "aaba", "12-bar",
        "blues", "through-composed", "strophic", "cadence", "antecedent",
        "consequent", "presentation", "continuation", "coda"
    ],
    "development": [
        "development", "sequence", "fragmentation", "augmentation",
        "diminution", "elision", "motivic", "variation", "embellishment",
        "retrograde", "inversion", "transposition", "real sequence",
        "tonal sequence", "fragment", "motive", "cell"
    ],
    "rhythm": [
        "rhythm", "meter", "syncopation", "polyrhythm", "hemiola", "swing",
        "waltz", "march", "tango", "5/4", "7/8", "6/8", "compound", "odd meter",
        "triplet", "habanera", "bolero", "siciliana", "dotted rhythm",
        "straight", "offbeat", "anticipation", "ghost note"
    ],
    "articulation": [
        "articulation", "dynamic", "phrasing", "legato", "staccato",
        "crescendo", "density", "breath", "accent", "tenuto", "piano",
        "forte", "mezzo", "sforzando", "slur", "bow"
    ],
    "style_classical": [
        "classical", "haydn", "mozart", "beethoven", "alberti", "periodic",
        "sonatina", "divertimento", "serenade", "galant"
    ],
    "style_romantic": [
        "romantic", "chopin", "liszt", "wagner", "brahms", "rubato",
        "nocturne", "etude", "ballade", "impromptu", "rhapsody",
        "programmatic", "tone poem"
    ],
    "style_baroque": [
        "baroque", "bach", "handel", "vivaldi", "scarlatti", "figured bass",
        "terrace", "ornament", "invention", "prelude", "fugue", "cantata",
        "suite", "partita", "ricercar"
    ],
    "style_jazz": [
        "jazz", "blues", "swing", "bebop", "bop", "walking bass",
        "ii-v-i", "ii v i", "dominant", "improvisation", "solo",
        "chart", "standard", "head", "comping", "bossa", "latin jazz",
        "fusion", "modal jazz", "blue note", "turnaround", "riff"
    ],
    "style_minimalist": [
        "minimalist", "minimalism", "glass", "reich", "riley", "ostinato",
        "repetitive", "phase", "additive", "process", "drone", "loop"
    ],
    "style_film": [
        "film", "movie", "soundtrack", "score", "williams", "zimmer",
        "horner", "leitmotif", "pedal", "tension", "cue", "underscore",
        "trailer", "orchestral", "epic"
    ],
    "style_arabic": [
        "arabic", "turkish", "middle eastern", "maqam", "taqsim",
        "waslah", "iqa", "oud", "heterophony", "darbuka", "qanun",
        "ney", "riq", "saz", "tarab"
    ],
    "mistakes": [
        "mistake", "error", "avoid", "common problem", "bad example",
        "do not", "don't", "never", "wrong", "incorrect", "pitfall"
    ],
}


def _parse_skill_sections(text):
    """Split COMPOSITION_SKILLS into titled sections using ===...=== headers."""
    sections = {}
    # Find all major section headers: ===...===\nTitle\n===...===
    pattern = r"\n={20,}\n([^\n]+?)\n={20,}\n"
    matches = list(re.finditer(pattern, text))
    for i, match in enumerate(matches):
        title = match.group(1).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[start:end].strip()
        sections[title] = content

    # Further split Section 9 into individual style guides
    sec9_title = "9. STYLE-SPECIFIC COMPOSITION GUIDES"
    if sec9_title in sections:
        sec9 = sections[sec9_title]
        sub_pattern = r"\n(9\.\d+\s+.+?)\n-{10,}\n"
        sub_matches = list(re.finditer(sub_pattern, "\n" + sec9))
        for j, sub_match in enumerate(sub_matches):
            sub_title = sub_match.group(1).strip()
            sub_start = sub_match.end()
            sub_end = sub_matches[j + 1].start() if j + 1 < len(sub_matches) else len(sec9)
            sub_content = sec9[sub_start:sub_end].strip()
            sections[sub_title] = sub_content
    return sections


_SKILL_SECTIONS = _parse_skill_sections(COMPOSITION_SKILLS)


def select_relevant_skills(description, instruments=None, max_tokens_estimate=8000):
    """Return a curated skills string containing only sections relevant to the request.

    Instead of sending the full ~16K-token reference, this analyses the user's
    description and instrument list and returns only the sections that match.
    The intro/notation rules are always included.

    Args:
        description: User's composition prompt text.
        instruments: List of instrument names/presets.
        max_tokens_estimate: Rough token budget (1 token ~ 0.75 words).

    Returns:
        A filtered skills string ready to drop into a system prompt.
    """
    if instruments is None:
        instruments = []
    desc_lower = description.lower()
    inst_lower = " ".join(str(i).lower() for i in instruments)
    combined = desc_lower + " " + inst_lower

    selected_keys = {"intro"}

    for section_key, keywords in _SECTION_KEYWORDS.items():
        if section_key == "intro":
            continue
        for kw in keywords:
            if kw in combined:
                selected_keys.add(section_key)
                break

    # Always include instruments if we have specific instruments
    if instruments:
        selected_keys.add("instruments")

    # Harmony and form are so fundamental that we include them unless explicitly omitted
    selected_keys.add("harmony")
    selected_keys.add("form")
    selected_keys.add("mistakes")

    # Map selected keys back to section titles
    title_map = {
        "intro": "COMPREHENSIVE COMPOSITION REFERENCE FOR LLM MUSIC COMPOSERS",
        "instruments": "1. INSTRUMENT-SPECIFIC NOTATION RULES",
        "harmony": "2. HARMONY AND TONAL CENTERS",
        "counterpoint": "3. COUNTERPOINT AND VOICE LEADING RULES",
        "maqam": "4. MAQAM AND MICROTONAL SYSTEMS",
        "form": "5. MUSICAL FORM AND STRUCTURE",
        "development": "6. THEMATIC DEVELOPMENT",
        "rhythm": "7. RHYTHM AND METER",
        "articulation": "8. DYNAMICS AND ARTICULATION GUIDANCE",
        "style_classical": "9.1  CLASSICAL PERIOD (Haydn, Mozart, early Beethoven)",
        "style_romantic": "9.2  ROMANTIC (Chopin, Liszt, Wagner, late Beethoven)",
        "style_baroque": "9.3  BAROQUE (Bach, Handel, Vivaldi)",
        "style_jazz": "9.4  JAZZ (Parker, Davis, Coltrane, Monk)",
        "style_minimalist": "9.5  MINIMALIST (Glass, Reich, Riley)",
        "style_film": "9.6  FILM SCORING (Williams, Zimmer, Horner)",
        "style_arabic": "9.7  ARABIC/TURKISH TRADITIONAL",
        "mistakes": "10. COMMON COMPOSITION MISTAKES TO AVOID",
    }

    ordered_titles = [
        "COMPREHENSIVE COMPOSITION REFERENCE FOR LLM MUSIC COMPOSERS",
        "1. INSTRUMENT-SPECIFIC NOTATION RULES",
        "2. HARMONY AND TONAL CENTERS",
        "3. COUNTERPOINT AND VOICE LEADING RULES",
        "4. MAQAM AND MICROTONAL SYSTEMS",
        "5. MUSICAL FORM AND STRUCTURE",
        "6. THEMATIC DEVELOPMENT",
        "7. RHYTHM AND METER",
        "8. DYNAMICS AND ARTICULATION GUIDANCE",
        "9.1  CLASSICAL PERIOD (Haydn, Mozart, early Beethoven)",
        "9.2  ROMANTIC (Chopin, Liszt, Wagner, late Beethoven)",
        "9.3  BAROQUE (Bach, Handel, Vivaldi)",
        "9.4  JAZZ (Parker, Davis, Coltrane, Monk)",
        "9.5  MINIMALIST (Glass, Reich, Riley)",
        "9.6  FILM SCORING (Williams, Zimmer, Horner)",
        "9.7  ARABIC/TURKISH TRADITIONAL",
        "10. COMMON COMPOSITION MISTAKES TO AVOID",
    ]

    seen = set()
    parts = []
    for title in ordered_titles:
        if title in seen:
            continue
        # Check if any selected key maps to this title
        relevant = any(
            title_map.get(k) == title for k in selected_keys
        )
        if relevant and title in _SKILL_SECTIONS:
            seen.add(title)
            parts.append(f"=============================================================================\n{title}\n=============================================================================\n")
            parts.append(_SKILL_SECTIONS[title])
            parts.append("\n")

    result = "\n".join(parts)

    # Rough token estimate: ~0.75 tokens per word
    words = len(result.split())
    if words > int(max_tokens_estimate / 0.75):
        # Fallback: truncate to compact core if still too long
        return _SKILL_SECTIONS.get(
            "COMPREHENSIVE COMPOSITION REFERENCE FOR LLM MUSIC COMPOSERS",
            COMPOSITION_SKILLS[:4000]
        )

    return result