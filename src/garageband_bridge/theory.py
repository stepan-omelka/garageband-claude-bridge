"""Music theory helpers: note names <-> MIDI numbers, keys, scales, chords and progressions.

Conventions
-----------
* Middle C is ``C4`` = MIDI 60 (so ``A4`` = 69 and ``C-1`` = 0).
* Accidentals: ``#`` / ``♯`` sharpen, ``b`` / ``♭`` flatten (up to two of either).
* A *pitch class* (pc) is 0..11 with C = 0.

Everything here is pure Python with no side effects, so it is easy to test and
safe for Claude to call while "checking its work".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = [
    "TheoryError",
    "parse_note",
    "parse_pitch_class",
    "midi_to_name",
    "Key",
    "parse_key",
    "SCALES",
    "scale_pitches",
    "Chord",
    "CHORD_QUALITIES",
    "parse_chord_symbol",
    "parse_roman",
    "parse_progression",
    "to_seventh",
    "to_triad",
    "pc_name",
]


class TheoryError(ValueError):
    """Raised for any invalid musical input. The message is meant for humans."""


_LETTER_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_SHARP_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_FLAT_NAMES = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]

_NOTE_RE = re.compile(r"^\s*([A-Ga-g])((?:#|b|♯|♭){0,2})(-?\d+)\s*$")
_PC_RE = re.compile(r"^\s*([A-Ga-g])((?:#|b|♯|♭){0,2})\s*$")


def _accidental_offset(acc: str) -> int:
    return sum(1 if ch in "#♯" else -1 for ch in acc)


def parse_pitch_class(name: str) -> int:
    """``"F#"`` -> 6, ``"Bb"`` -> 10. No octave allowed."""
    m = _PC_RE.match(str(name))
    if not m:
        raise TheoryError(
            f"'{name}' is not a note name. Use a letter A-G with optional # or b, e.g. C, F#, Bb."
        )
    letter, acc = m.groups()
    return (_LETTER_PC[letter.upper()] + _accidental_offset(acc)) % 12


def parse_note(value: str | int) -> int:
    """Convert a note name (``C4``, ``F#3``, ``Bb2``) or an int 0-127 to a MIDI number.

    Numeric strings such as ``"60"`` are accepted too. Raises :class:`TheoryError`
    with an explanation for anything else.
    """
    if isinstance(value, bool):  # bool is an int subclass; reject explicitly
        raise TheoryError(f"{value!r} is not a pitch.")
    if isinstance(value, int):
        midi = value
    elif isinstance(value, float) and value.is_integer():
        midi = int(value)
    elif isinstance(value, str):
        text = value.strip()
        if re.fullmatch(r"-?\d+", text):
            midi = int(text)
        else:
            m = _NOTE_RE.match(text)
            if not m:
                raise TheoryError(
                    f"'{value}' is not a valid pitch. Use a note name with an octave "
                    "(C4 = middle C = 60, F#3, Bb2) or a MIDI number 0-127."
                )
            letter, acc, octave = m.groups()
            midi = (int(octave) + 1) * 12 + _LETTER_PC[letter.upper()] + _accidental_offset(acc)
    else:
        raise TheoryError(f"{value!r} is not a pitch; expected a note name or an int 0-127.")
    if not 0 <= midi <= 127:
        raise TheoryError(f"Pitch {value!r} is MIDI {midi}, outside the MIDI range 0-127 (C-1..G9).")
    return midi


def midi_to_name(midi: int, prefer_flats: bool = False) -> str:
    """60 -> ``"C4"``; 70 -> ``"A#4"`` (or ``"Bb4"`` with ``prefer_flats``)."""
    if not 0 <= int(midi) <= 127:
        raise TheoryError(f"MIDI number {midi} is outside 0-127.")
    names = _FLAT_NAMES if prefer_flats else _SHARP_NAMES
    return f"{names[midi % 12]}{midi // 12 - 1}"


def pc_name(pc: int, prefer_flats: bool = False) -> str:
    return (_FLAT_NAMES if prefer_flats else _SHARP_NAMES)[pc % 12]


# --------------------------------------------------------------------------- scales

SCALES: dict[str, tuple[int, ...]] = {
    "major": (0, 2, 4, 5, 7, 9, 11),
    "minor": (0, 2, 3, 5, 7, 8, 10),  # natural minor / aeolian
    "harmonic_minor": (0, 2, 3, 5, 7, 8, 11),
    "melodic_minor": (0, 2, 3, 5, 7, 9, 11),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11),
    "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "locrian": (0, 1, 3, 5, 6, 8, 10),
    "major_pentatonic": (0, 2, 4, 7, 9),
    "minor_pentatonic": (0, 3, 5, 7, 10),
    "blues": (0, 3, 5, 6, 7, 10),
    "chromatic": tuple(range(12)),
}

_SCALE_ALIASES = {
    "maj": "major",
    "ionian": "major",
    "min": "minor",
    "m": "minor",
    "aeolian": "minor",
    "natural_minor": "minor",
    "harmonic": "harmonic_minor",
    "melodic": "melodic_minor",
    "pentatonic": "major_pentatonic",
}

# Keys whose names conventionally use flats.
_FLAT_KEYS_MAJOR = {5, 10, 3, 8, 1, 6}  # F Bb Eb Ab Db Gb
_FLAT_KEYS_MINOR = {2, 7, 0, 5, 10, 3}  # Dm Gm Cm Fm Bbm Ebm


def _normalise_scale_name(name: str) -> str:
    key = name.strip().lower().replace(" ", "_").replace("-", "_")
    key = _SCALE_ALIASES.get(key, key)
    if key not in SCALES:
        raise TheoryError(f"Unknown scale '{name}'. Known scales: {', '.join(SCALES)}.")
    return key


@dataclass(frozen=True)
class Key:
    tonic: int  # pitch class
    scale: str  # key into SCALES
    tonic_name: str

    @property
    def intervals(self) -> tuple[int, ...]:
        return SCALES[self.scale]

    @property
    def is_minor(self) -> bool:
        return self.intervals[2] == 3 if len(self.intervals) >= 3 else False

    @property
    def prefer_flats(self) -> bool:
        if "b" in self.tonic_name[1:] or "♭" in self.tonic_name:
            return True
        if "#" in self.tonic_name or "♯" in self.tonic_name:
            return False
        return self.tonic in (_FLAT_KEYS_MINOR if self.is_minor else _FLAT_KEYS_MAJOR)

    @property
    def pitch_classes(self) -> list[int]:
        return [(self.tonic + i) % 12 for i in self.intervals]

    def name(self) -> str:
        return f"{self.tonic_name} {self.scale.replace('_', ' ')}"

    def mido_key_signature(self) -> str | None:
        """Key name usable in a MIDI key_signature meta event (major/minor only)."""
        if self.scale == "major":
            suffix = ""
        elif self.scale in ("minor", "harmonic_minor", "melodic_minor"):
            suffix = "m"
        else:
            return None
        pc = self.tonic
        # mido only accepts the 15 standard spellings.
        major_names = {0: "C", 1: "Db", 2: "D", 3: "Eb", 4: "E", 5: "F", 6: "F#", 7: "G", 8: "Ab", 9: "A", 10: "Bb", 11: "B"}
        minor_names = {0: "C", 1: "C#", 2: "D", 3: "D#", 4: "E", 5: "F", 6: "F#", 7: "G", 8: "G#", 9: "A", 10: "Bb", 11: "B"}
        return (minor_names if suffix else major_names)[pc] + suffix


def parse_key(text: str) -> Key:
    """Parse ``"A minor"``, ``"Am"``, ``"F# major"``, ``"C"``, ``"D dorian"``, ``"Eb harmonic minor"``."""
    if not isinstance(text, str) or not text.strip():
        raise TheoryError("Key must be text such as 'A minor', 'C major', 'Am' or 'D dorian'.")
    raw = text.strip()
    m = re.match(r"^([A-Ga-g](?:#|b|♯|♭)?)\s*(.*)$", raw)
    if not m:
        raise TheoryError(f"Can't read key '{text}'. Try 'A minor', 'C major', 'Am' or 'D dorian'.")
    tonic_txt, rest = m.groups()
    tonic_txt = tonic_txt[0].upper() + tonic_txt[1:]
    rest = rest.strip()
    if rest in ("", "M"):
        scale = "major"
    elif rest in ("m", "min", "-"):
        scale = "minor"
    else:
        scale = _normalise_scale_name(rest)
    return Key(tonic=parse_pitch_class(tonic_txt), scale=scale, tonic_name=tonic_txt)


def scale_pitches(key: Key | str, octave: int = 4) -> list[int]:
    """MIDI numbers of one octave of the scale starting at the tonic in ``octave``, plus the octave."""
    if isinstance(key, str):
        key = parse_key(key)
    base = (octave + 1) * 12 + key.tonic
    notes = [base + i for i in key.intervals] + [base + 12]
    for n in notes:
        if not 0 <= n <= 127:
            raise TheoryError(f"Octave {octave} puts the scale outside the MIDI range.")
    return notes


# --------------------------------------------------------------------------- chords

CHORD_QUALITIES: dict[str, tuple[int, ...]] = {
    "maj": (0, 4, 7),
    "min": (0, 3, 7),
    "dim": (0, 3, 6),
    "aug": (0, 4, 8),
    "sus2": (0, 2, 7),
    "sus4": (0, 5, 7),
    "5": (0, 7),
    "6": (0, 4, 7, 9),
    "m6": (0, 3, 7, 9),
    "7": (0, 4, 7, 10),
    "maj7": (0, 4, 7, 11),
    "m7": (0, 3, 7, 10),
    "mmaj7": (0, 3, 7, 11),
    "m7b5": (0, 3, 6, 10),
    "dim7": (0, 3, 6, 9),
    "7sus4": (0, 5, 7, 10),
    "add9": (0, 4, 7, 14),
    "madd9": (0, 3, 7, 14),
    "9": (0, 4, 7, 10, 14),
    "maj9": (0, 4, 7, 11, 14),
    "m9": (0, 3, 7, 10, 14),
}

# Symbol suffix -> canonical quality. Order matters only for documentation.
_SUFFIX_ALIASES: dict[str, str] = {
    "": "maj",
    "M": "maj",
    "maj": "maj",
    "m": "min",
    "min": "min",
    "-": "min",
    "dim": "dim",
    "°": "dim",
    "o": "dim",
    "aug": "aug",
    "+": "aug",
    "sus2": "sus2",
    "sus4": "sus4",
    "sus": "sus4",
    "5": "5",
    "6": "6",
    "m6": "m6",
    "7": "7",
    "dom7": "7",
    "maj7": "maj7",
    "M7": "maj7",
    "Δ": "maj7",
    "Δ7": "maj7",
    "m7": "m7",
    "min7": "m7",
    "-7": "m7",
    "mmaj7": "mmaj7",
    "mM7": "mmaj7",
    "m7b5": "m7b5",
    "ø": "m7b5",
    "ø7": "m7b5",
    "dim7": "dim7",
    "°7": "dim7",
    "o7": "dim7",
    "7sus4": "7sus4",
    "7sus": "7sus4",
    "add9": "add9",
    "madd9": "madd9",
    "9": "9",
    "maj9": "maj9",
    "m9": "m9",
}

# What "seventh" voicing turns a triad-type quality into when no key tells us.
_SEVENTH_OF = {"maj": "maj7", "min": "m7", "dim": "m7b5", "aug": "maj7", "sus4": "7sus4", "sus2": "7sus4"}


@dataclass(frozen=True)
class Chord:
    """A chord as root pitch class + intervals (semitones above the root)."""

    symbol: str
    root: int
    quality: str
    intervals: tuple[int, ...]
    bass: int | None = None  # slash-chord bass pitch class
    source: str = ""  # the token the user wrote (e.g. "VI" or "Am7")
    prefer_flats: bool = False

    def pitches(self, octave: int = 3) -> list[int]:
        """Close-position voicing with the root in ``octave`` (C3 = 48)."""
        root_midi = (octave + 1) * 12 + self.root
        notes = [root_midi + i for i in self.intervals]
        if self.bass is not None and self.bass != self.root:
            bass_midi = (octave + 1) * 12 + self.bass
            while bass_midi >= root_midi:
                bass_midi -= 12
            notes = [bass_midi] + notes
        for n in notes:
            if not 0 <= n <= 127:
                raise TheoryError(f"Chord {self.symbol} in octave {octave} goes outside the MIDI range.")
        return notes

    def tones(self) -> list[int]:
        """Pitch classes in chord order (root first)."""
        return [(self.root + i) % 12 for i in self.intervals]

    def with_intervals(self, quality: str, intervals: tuple[int, ...]) -> "Chord":
        root_name = pc_name(self.root, self.prefer_flats)
        suffix = _display_suffix(quality)
        bass = f"/{pc_name(self.bass, self.prefer_flats)}" if self.bass is not None else ""
        return Chord(
            symbol=f"{root_name}{suffix}{bass}",
            root=self.root,
            quality=quality,
            intervals=intervals,
            bass=self.bass,
            source=self.source,
            prefer_flats=self.prefer_flats,
        )


_DISPLAY = {"maj": "", "min": "m", "dim": "dim", "aug": "aug"}


def _display_suffix(quality: str) -> str:
    return _DISPLAY.get(quality, quality)


_CHORD_RE = re.compile(r"^([A-G](?:#|b|♯|♭)?)([^/]*)(?:/([A-G](?:#|b|♯|♭)?))?$")


def parse_chord_symbol(symbol: str) -> Chord:
    """Parse chord symbols such as ``C``, ``Am``, ``F#m7``, ``Bbmaj7``, ``G7sus4``, ``C/E``, ``Bø7``."""
    token = str(symbol).strip()
    m = _CHORD_RE.match(token)
    if not m:
        raise TheoryError(
            f"'{symbol}' is not a chord symbol. Examples: C, Am, F#m7, Bbmaj7, G7, Dsus4, C/E."
        )
    root_txt, suffix, bass_txt = m.groups()
    quality = _SUFFIX_ALIASES.get(suffix)
    if quality is None:
        raise TheoryError(
            f"Unknown chord quality '{suffix}' in '{symbol}'. Known suffixes: "
            + ", ".join(repr(s) for s in sorted(_SUFFIX_ALIASES) if s)
        )
    root = parse_pitch_class(root_txt)
    flats = "b" in root_txt[1:] or "♭" in root_txt
    bass = parse_pitch_class(bass_txt) if bass_txt else None
    return Chord(
        symbol=token,
        root=root,
        quality=quality,
        intervals=CHORD_QUALITIES[quality],
        bass=bass,
        source=token,
        prefer_flats=flats,
    )


_ROMAN_VALUES = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}
_ROMAN_RE = re.compile(r"^(b|#|♭|♯)?(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)(.*)$")


def parse_roman(numeral: str, key: Key | str) -> Chord:
    """Resolve a roman numeral in a key.

    * Upper case = major, lower case = minor (``I``, ``vi``).
    * ``°``/``o`` = diminished, ``+`` = augmented, ``ø``/``ø7`` = half-diminished seventh.
    * ``7`` adds a seventh (dominant on upper case, minor 7th on lower case);
      ``maj7`` adds a major seventh; ``o7``/``°7`` is a fully diminished seventh.
    * Without an accidental the root is the scale degree **of the key's own scale**
      (so ``VII`` in A minor is G). With ``b``/``#`` the degree is taken from the
      parallel **major** scale and shifted, the usual borrowed-chord convention
      (``bVII`` is Bb in C major and G in A minor; ``bVI`` in C major is Ab).
    """
    if isinstance(key, str):
        key = parse_key(key)
    token = str(numeral).strip()
    m = _ROMAN_RE.match(token)
    if not m:
        raise TheoryError(
            f"'{numeral}' is not a roman numeral. Examples: I, ii, V7, vi, bVII, vii°, iiø7."
        )
    acc, roman, suffix = m.groups()
    degree = _ROMAN_VALUES[roman.upper()]
    upper = roman.isupper()

    if acc:
        major = SCALES["major"]
        root = (key.tonic + major[degree - 1] + _accidental_offset(acc)) % 12
    else:
        if len(key.intervals) != 7:
            raise TheoryError(
                f"Roman numerals need a 7-note key; '{key.name()}' has {len(key.intervals)} notes."
            )
        root = (key.tonic + key.intervals[degree - 1]) % 12

    s = suffix
    if s in ("°", "o", "dim"):
        quality = "dim"
    elif s in ("°7", "o7", "dim7"):
        quality = "dim7"
    elif s in ("ø", "ø7", "m7b5"):
        quality = "m7b5"
    elif s in ("+", "aug"):
        quality = "aug"
    elif s == "":
        quality = "maj" if upper else "min"
    elif s == "7":
        quality = "7" if upper else "m7"
    elif s in ("maj7", "M7", "Δ", "Δ7"):
        quality = "maj7" if upper else "mmaj7"
    elif s in ("6",):
        quality = "6" if upper else "m6"
    elif s in ("9",):
        quality = "9" if upper else "m9"
    elif s in ("sus2", "sus4", "sus", "7sus4", "add9"):
        quality = _SUFFIX_ALIASES[s]
    else:
        raise TheoryError(f"Unknown roman-numeral suffix '{s}' in '{numeral}'.")

    flats = key.prefer_flats or acc in ("b", "♭")
    name = pc_name(root, flats) + _display_suffix(quality)
    return Chord(
        symbol=name,
        root=root,
        quality=quality,
        intervals=CHORD_QUALITIES[quality],
        source=token,
        prefer_flats=flats,
    )


def _is_roman(token: str) -> bool:
    return bool(_ROMAN_RE.match(token)) and token[0] not in "ABCDEFG"


def parse_progression(progression: str | list[str], key: Key | str | None = None) -> list[Chord]:
    """Parse ``"i VI III VII"`` (needs a key) or ``"Am F C G"`` (key optional).

    Tokens may be separated by spaces, commas, ``|`` or `` - ``. Roman numerals and
    chord symbols can be mixed.
    """
    if isinstance(key, str):
        key = parse_key(key)
    if isinstance(progression, str):
        tokens = [t for t in re.split(r"[\s,|]+", progression) if t and t != "-"]
    else:
        tokens = [str(t).strip() for t in progression if str(t).strip()]
    if not tokens:
        raise TheoryError("The progression is empty. Example: 'i VI III VII' or 'Am F C G'.")
    chords: list[Chord] = []
    for tok in tokens:
        if _is_roman(tok):
            if key is None:
                raise TheoryError(
                    f"Roman numeral '{tok}' needs a key (e.g. key='A minor'); "
                    "or write chord symbols like 'Am F C G'."
                )
            chords.append(parse_roman(tok, key))
        else:
            chords.append(parse_chord_symbol(tok))
    return chords


def to_seventh(chord: Chord, key: Key | None = None) -> Chord:
    """Add a seventh to a triad. Diatonic to ``key`` when the root is in the key, else by quality."""
    if len(chord.intervals) >= 4:
        return chord
    if key is not None and len(key.intervals) == 7 and chord.root in key.pitch_classes:
        idx = key.pitch_classes.index(chord.root)
        seventh_pc = key.pitch_classes[(idx + 6) % 7]
        interval = (seventh_pc - chord.root) % 12
        third = chord.intervals[1] if len(chord.intervals) > 1 else 4
        fifth = chord.intervals[2] if len(chord.intervals) > 2 else 7
        lookup = {
            (4, 7, 11): "maj7",
            (4, 7, 10): "7",
            (3, 7, 10): "m7",
            (3, 7, 11): "mmaj7",
            (3, 6, 10): "m7b5",
            (3, 6, 9): "dim7",
        }
        quality = lookup.get((third, fifth, interval))
        if quality:
            return chord.with_intervals(quality, CHORD_QUALITIES[quality])
    quality = _SEVENTH_OF.get(chord.quality)
    if quality is None:
        return chord
    return chord.with_intervals(quality, CHORD_QUALITIES[quality])


def to_triad(chord: Chord) -> Chord:
    """Drop anything above the fifth (keeps sus/power chords as they are)."""
    if len(chord.intervals) <= 3:
        return chord
    base = {
        "7": "maj", "maj7": "maj", "6": "maj", "add9": "maj", "9": "maj", "maj9": "maj",
        "m7": "min", "mmaj7": "min", "m6": "min", "madd9": "min", "m9": "min",
        "m7b5": "dim", "dim7": "dim", "7sus4": "sus4",
    }.get(chord.quality)
    if base is None:
        return chord
    return chord.with_intervals(base, CHORD_QUALITIES[base])
