"""Tiny composition engine: notes, chords, patterns -> multi-track MIDI.

Everything is measured in beats (quarter notes). A Song holds Tracks; a
Track holds Notes. `Song.save()` writes a Type-1 MIDI file that GarageBand
(and any DAW) opens directly: one named track per instrument, drums on
channel 10, tempo / key / time signature meta events included.
"""
from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field

import mido

TPB = 480  # ticks per beat

NOTE_INDEX = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# ---------------------------------------------------------------- pitches


def pitch_class(name: str) -> int:
    """'C#' -> 1, 'Bb' -> 10."""
    name = name.strip()
    pc = NOTE_INDEX[name[0].upper()]
    for ch in name[1:]:
        if ch == "#":
            pc += 1
        elif ch == "b":
            pc -= 1
    return pc % 12


_NOTE_RE = re.compile(r"^([A-Ga-g])([#b]*)(-?\d)$")


def note_number(name: str) -> int:
    """'C4' -> 60 (middle C), 'A4' -> 69, 'Bb3' -> 58."""
    m = _NOTE_RE.match(name.strip())
    if not m:
        raise ValueError(f"bad note name: {name!r}")
    letter, acc, octave = m.groups()
    pc = NOTE_INDEX[letter.upper()] + acc.count("#") - acc.count("b")
    return 12 * (int(octave) + 1) + pc


_TOKEN_RE = re.compile(r"^(r|[A-Ga-g][#b]*-?\d(?:\+[A-Ga-g][#b]*-?\d)*)(?::([\d.]+)|/(\d+))?$")


def parse_melody(text: str, default: float = 1.0) -> list[tuple]:
    """Parse 'E4 E4 F4:2 r/2 G4/4 | ...' into (pitch or None, beats).

    Duration suffixes: ':1.5' = 1.5 beats, '/2' = half a beat, '/4' = a
    sixteenth. A token without a suffix reuses the previous duration.
    Bar lines '|' are only for readability. 'G2+B3+D4:2' is a chord.
    """
    out: list[tuple[int | None, float]] = []
    dur = default
    for tok in text.replace("|", " ").split():
        m = _TOKEN_RE.match(tok)
        if not m:
            raise ValueError(f"bad melody token: {tok!r}")
        name, colon, slash = m.groups()
        if colon:
            dur = float(colon)
        elif slash:
            dur = 1.0 / int(slash)
        if name == "r":
            out.append((None, dur))
        elif "+" in name:
            out.append((tuple(note_number(x) for x in name.split("+")), dur))
        else:
            out.append((note_number(name), dur))
    return out


# ------------------------------------------------------------------ chords

CHORD_QUALITIES = {
    "": (0, 4, 7),
    "maj": (0, 4, 7),
    "m": (0, 3, 7),
    "min": (0, 3, 7),
    "5": (0, 7),
    "dim": (0, 3, 6),
    "aug": (0, 4, 8),
    "sus2": (0, 2, 7),
    "sus4": (0, 5, 7),
    "6": (0, 4, 7, 9),
    "m6": (0, 3, 7, 9),
    "7": (0, 4, 7, 10),
    "maj7": (0, 4, 7, 11),
    "m7": (0, 3, 7, 10),
    "m7b5": (0, 3, 6, 10),
    "dim7": (0, 3, 6, 9),
    "7sus4": (0, 5, 7, 10),
    "add9": (0, 4, 7, 14),
    "madd9": (0, 3, 7, 14),
    "9": (0, 4, 7, 10, 14),
    "maj9": (0, 4, 7, 11, 14),
    "m9": (0, 3, 7, 10, 14),
}

_CHORD_RE = re.compile(r"^([A-G][#b]?)([^/]*)(?:/([A-G][#b]?))?$")


@dataclass(frozen=True)
class Chord:
    root: int          # pitch class
    intervals: tuple   # semitones above root
    bass: int          # pitch class of the bass note
    symbol: str

    @property
    def pcs(self) -> list[int]:
        return sorted({(self.root + i) % 12 for i in self.intervals})


def parse_chord(symbol: str) -> Chord:
    m = _CHORD_RE.match(symbol.strip())
    if not m:
        raise ValueError(f"bad chord symbol: {symbol!r}")
    root_s, qual, bass_s = m.groups()
    if qual not in CHORD_QUALITIES:
        raise ValueError(f"unknown chord quality {qual!r} in {symbol!r}")
    root = pitch_class(root_s)
    bass = pitch_class(bass_s) if bass_s else root
    return Chord(root, CHORD_QUALITIES[qual], bass, symbol)


def parse_progression(text: str, beats_per_bar: float) -> list[tuple[float, float, Chord]]:
    """'C G | Am F' -> [(start, length, Chord)], chords in a bar split it evenly.

    '%' repeats the previous bar, '.' holds the previous chord.
    """
    out: list[tuple[float, float, Chord]] = []
    t = 0.0
    prev_bar: list[str] = []
    for bar in text.split("|"):
        syms = bar.split()
        if not syms:
            continue
        if syms == ["%"]:
            syms = prev_bar
        prev_bar = syms
        each = beats_per_bar / len(syms)
        for s in syms:
            if s == "." and out:
                st, ln, ch = out[-1]
                out[-1] = (st, ln + each, ch)
            else:
                out.append((t, each, parse_chord(s)))
            t += each
    return out


def voice_chord(chord: Chord, prev: list[int] | None, low: int = 52, high: int = 74,
                max_notes: int = 4) -> list[int]:
    """Close-position voicing inside [low, high], nearest to the previous one."""
    pcs = [(chord.root + i) % 12 for i in chord.intervals]
    # drop the fifth first when there are too many notes
    seen: list[int] = []
    for pc in pcs:
        if pc not in seen:
            seen.append(pc)
    if len(seen) > max_notes:
        fifth = (chord.root + 7) % 12
        if fifth in seen:
            seen.remove(fifth)
    seen = seen[:max_notes]
    import itertools
    options = [[n for n in range(low, high + 1) if n % 12 == pc] for pc in seen]
    candidates = []
    for combo in itertools.product(*options):
        v = sorted(combo)
        if v[-1] - v[0] <= 16:
            candidates.append(v)
    if not candidates:
        return sorted(low + ((pc - low) % 12) for pc in seen)

    def rub(v):  # semitone / minor-ninth rubs inside a voicing sound muddy
        return sum(1 for a in v for b in v if b - a in (1, 13))

    best_rub = min(rub(v) for v in candidates)
    good = [v for v in candidates if rub(v) == best_rub]
    if not prev:
        mid = (low + high) / 2
        return min(good, key=lambda v: (abs(sum(v) / len(v) - mid), v[-1] - v[0]))
    pm = sum(prev) / len(prev)
    return min(good, key=lambda v: (round(abs(sum(v) / len(v) - pm)),
                                    sum(min(abs(a - b) for b in prev) for a in v)))


def bass_note(chord: Chord, low: int = 36, high: int = 52, center: int = 40) -> int:
    pc = chord.bass
    options = [n for n in range(low, high + 1) if n % 12 == pc]
    return min(options, key=lambda n: abs(n - center))


SCALES = {
    "major": (0, 2, 4, 5, 7, 9, 11),
    "minor": (0, 2, 3, 5, 7, 8, 10),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "harmonic_minor": (0, 2, 3, 5, 7, 8, 11),
    "pentatonic": (0, 2, 4, 7, 9),
    "minor_pentatonic": (0, 3, 5, 7, 10),
    "blues": (0, 3, 5, 6, 7, 10),
}


def scale_notes(key: str, mode: str, low: int = 0, high: int = 127) -> list[int]:
    tonic = pitch_class(key)
    steps = SCALES[mode]
    return [n for n in range(low, high + 1) if (n - tonic) % 12 in steps]


# ------------------------------------------------------------- data model


@dataclass
class Note:
    start: float
    dur: float
    pitch: int
    vel: int = 90


@dataclass
class Track:
    name: str
    program: int = 0          # General MIDI program (0-based)
    channel: int = 0          # 9 = drums
    notes: list[Note] = field(default_factory=list)
    volume: int = 100
    pan: int = 64
    reverb: int = 40

    def add(self, start, dur, pitch, vel=90):
        if pitch is None:
            return
        self.notes.append(Note(float(start), float(dur), int(pitch), int(vel)))


@dataclass
class Song:
    title: str
    bpm: float
    beats_per_bar: int = 4
    beat_unit: int = 4
    key: str = "C"            # e.g. 'C', 'Am', 'F#m'
    tracks: list[Track] = field(default_factory=list)
    tempo_changes: list[tuple[float, float]] = field(default_factory=list)  # (beat, bpm)
    meta: dict = field(default_factory=dict)

    def track(self, name, program=0, channel=None, **kw) -> Track:
        if channel is None:
            used = {t.channel for t in self.tracks}
            channel = next(c for c in range(16) if c != 9 and c not in used)
        t = Track(name, program, channel, **kw)
        self.tracks.append(t)
        return t

    @property
    def length_beats(self) -> float:
        return max((n.start + n.dur for t in self.tracks for n in t.notes), default=0.0)

    @property
    def bar_beats(self) -> float:
        return self.beats_per_bar * 4 / self.beat_unit

    def duration_seconds(self) -> float:
        changes = sorted([(0.0, self.bpm)] + list(self.tempo_changes))
        end = self.length_beats
        total = 0.0
        for i, (b, bpm) in enumerate(changes):
            nb = changes[i + 1][0] if i + 1 < len(changes) else end
            if nb > b:
                total += (min(nb, end) - b) * 60.0 / bpm
        return total

    # -------------------------------------------------------------- export
    def to_midi(self) -> mido.MidiFile:
        mf = mido.MidiFile(type=1, ticks_per_beat=TPB)
        meta = mido.MidiTrack()
        mf.tracks.append(meta)
        meta.append(mido.MetaMessage("track_name", name=self.title, time=0))
        meta.append(mido.MetaMessage("time_signature", numerator=self.beats_per_bar,
                                     denominator=self.beat_unit, time=0))
        try:
            meta.append(mido.MetaMessage("key_signature", key=_mido_key(self.key), time=0))
        except Exception:  # pragma: no cover - unusual keys are just skipped
            pass
        events = [(0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(self.bpm)))]
        for beat, bpm in sorted(self.tempo_changes):
            events.append((round(beat * TPB), mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm))))
        last = 0
        for tick, msg in sorted(events, key=lambda e: e[0]):
            meta.append(msg.copy(time=tick - last))
            last = tick
        meta.append(mido.MetaMessage("end_of_track", time=0))

        for tr in self.tracks:
            mt = mido.MidiTrack()
            mf.tracks.append(mt)
            ch = tr.channel
            mt.append(mido.MetaMessage("track_name", name=tr.name, time=0))
            if ch != 9:
                mt.append(mido.Message("program_change", channel=ch, program=tr.program, time=0))
            else:
                mt.append(mido.Message("program_change", channel=ch, program=tr.program, time=0))
            mt.append(mido.Message("control_change", channel=ch, control=7, value=tr.volume, time=0))
            mt.append(mido.Message("control_change", channel=ch, control=10, value=tr.pan, time=0))
            mt.append(mido.Message("control_change", channel=ch, control=91, value=tr.reverb, time=0))
            evs = []
            for n in tr.notes:
                if not (0 <= n.pitch <= 127):
                    continue
                on = max(0, round(n.start * TPB))
                off = max(on + 1, round((n.start + n.dur) * TPB))
                vel = max(1, min(127, n.vel))
                # offs sort before ons at the same tick so repeated notes retrigger
                evs.append((off, 0, mido.Message("note_off", channel=ch, note=n.pitch, velocity=0)))
                evs.append((on, 1, mido.Message("note_on", channel=ch, note=n.pitch, velocity=vel)))
            evs.sort(key=lambda e: (e[0], e[1]))
            last = 0
            for tick, _, msg in evs:
                mt.append(msg.copy(time=tick - last))
                last = tick
            mt.append(mido.MetaMessage("end_of_track", time=0))
        return mf

    def save(self, path: str) -> str:
        self.to_midi().save(path)
        return path


def _mido_key(key: str) -> str:
    k = key.strip()
    minor = k.endswith("m")
    root = k[:-1] if minor else k
    return root + ("m" if minor else "")


# ------------------------------------------------------------ performance


def humanize(track: Track, rng: random.Random, timing: float = 0.012, vel: int = 6):
    for n in track.notes:
        if n.start > 0:
            n.start = max(0.0, n.start + rng.uniform(-timing, timing))
        n.vel = max(1, min(127, n.vel + rng.randint(-vel, vel)))


def swing(track: Track, amount: float = 0.08, grid: float = 0.5):
    """Delay every off-beat on `grid` by amount*grid*2 beats (0.08 ≈ light swing)."""
    for n in track.notes:
        pos = n.start / grid
        if abs(pos - round(pos)) < 1e-6 and int(round(pos)) % 2 == 1:
            shift = amount * grid * 2
            n.start += shift
            n.dur = max(0.05, n.dur - shift * 0.5)


def chord_at(prog: list[tuple[float, float, Chord]], t: float) -> Chord:
    for st, ln, ch in prog:
        if st <= t + 1e-9 < st + ln:
            return ch
    return prog[-1][2]


def fit_to_chord(pitch: int, chord: Chord) -> int:
    pcs = chord.pcs
    best = min(range(pitch - 6, pitch + 7), key=lambda n: (n % 12 not in pcs, abs(n - pitch)))
    return best


def gm_name(program: int) -> str:
    return GM_NAMES[program] if 0 <= program < len(GM_NAMES) else str(program)


GM_NAMES = [
    "Acoustic Grand Piano", "Bright Acoustic Piano", "Electric Grand Piano", "Honky-tonk Piano",
    "Electric Piano 1", "Electric Piano 2", "Harpsichord", "Clavinet", "Celesta", "Glockenspiel",
    "Music Box", "Vibraphone", "Marimba", "Xylophone", "Tubular Bells", "Dulcimer",
    "Drawbar Organ", "Percussive Organ", "Rock Organ", "Church Organ", "Reed Organ", "Accordion",
    "Harmonica", "Tango Accordion", "Nylon Guitar", "Steel Guitar", "Jazz Guitar", "Clean Guitar",
    "Muted Guitar", "Overdriven Guitar", "Distortion Guitar", "Guitar Harmonics", "Acoustic Bass",
    "Fingered Bass", "Picked Bass", "Fretless Bass", "Slap Bass 1", "Slap Bass 2", "Synth Bass 1",
    "Synth Bass 2", "Violin", "Viola", "Cello", "Contrabass", "Tremolo Strings", "Pizzicato Strings",
    "Harp", "Timpani", "String Ensemble 1", "String Ensemble 2", "Synth Strings 1",
    "Synth Strings 2", "Choir Aahs", "Voice Oohs", "Synth Voice", "Orchestra Hit", "Trumpet",
    "Trombone", "Tuba", "Muted Trumpet", "French Horn", "Brass Section", "Synth Brass 1",
    "Synth Brass 2", "Soprano Sax", "Alto Sax", "Tenor Sax", "Baritone Sax", "Oboe", "English Horn",
    "Bassoon", "Clarinet", "Piccolo", "Flute", "Recorder", "Pan Flute", "Blown Bottle", "Shakuhachi",
    "Whistle", "Ocarina", "Square Lead", "Saw Lead", "Calliope Lead", "Chiff Lead", "Charang Lead",
    "Voice Lead", "Fifths Lead", "Bass + Lead", "New Age Pad", "Warm Pad", "Polysynth Pad",
    "Choir Pad", "Bowed Pad", "Metallic Pad", "Halo Pad", "Sweep Pad", "Rain FX", "Soundtrack FX",
    "Crystal FX", "Atmosphere FX", "Brightness FX", "Goblins FX", "Echoes FX", "Sci-fi FX", "Sitar",
    "Banjo", "Shamisen", "Koto", "Kalimba", "Bagpipe", "Fiddle", "Shanai", "Tinkle Bell", "Agogo",
    "Steel Drums", "Woodblock", "Taiko Drum", "Melodic Tom", "Synth Drum", "Reverse Cymbal",
    "Guitar Fret Noise", "Breath Noise", "Seashore", "Bird Tweet", "Telephone Ring", "Helicopter",
    "Applause", "Gunshot",
]
