"""Song specification -> standard MIDI file.

This module is pure and deterministic: the same spec always produces a
byte-identical file. It never touches the file system unless you call
:func:`save_midi` yourself.

File layout (MIDI type 1, 480 ticks per beat):

* track 0: song title, tempo, time signature (and key signature for major/minor keys)
* one track per song track: ``track_name`` meta, ``program_change`` at tick 0, notes
"""

from __future__ import annotations

import io
import math
from dataclasses import dataclass, field
from typing import Any, Literal, Union

import mido
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from . import styles, theory
from .theory import Chord, Key, TheoryError

TICKS_PER_BEAT = 480
DRUM_CHANNEL = 9  # "MIDI channel 10"
MAX_TRACKS = 16
MAX_BEATS = 4096  # 1024 bars of 4/4 - far beyond a sketch
MAX_NOTES = 50_000

__all__ = [
    "SpecError",
    "SongSpec",
    "TrackSpec",
    "NoteSpec",
    "INSTRUMENTS",
    "DRUM_MAP",
    "ComposeResult",
    "parse_song",
    "compose",
    "midi_bytes",
    "TICKS_PER_BEAT",
]


class SpecError(ValueError):
    """A problem with a song spec, phrased for the person (or Claude) who wrote it."""


# General MIDI programs (0-based, as sent in program_change messages).
INSTRUMENTS: dict[str, int] = {
    "piano": 0,
    "bright_piano": 1,
    "electric_grand": 2,
    "honky_tonk": 3,
    "electric_piano": 4,
    "electric_piano_2": 5,
    "harpsichord": 6,
    "clavinet": 7,
    "celesta": 8,
    "glockenspiel": 9,
    "music_box": 10,
    "vibraphone": 11,
    "marimba": 12,
    "xylophone": 13,
    "bells": 14,
    "organ": 16,
    "percussive_organ": 17,
    "rock_organ": 18,
    "church_organ": 19,
    "accordion": 21,
    "harmonica": 22,
    "nylon_guitar": 24,
    "acoustic_guitar": 25,
    "jazz_guitar": 26,
    "electric_guitar": 27,
    "muted_guitar": 28,
    "overdrive_guitar": 29,
    "distortion_guitar": 30,
    "acoustic_bass": 32,
    "bass": 33,
    "pick_bass": 34,
    "fretless_bass": 35,
    "slap_bass": 36,
    "synth_bass": 38,
    "violin": 40,
    "viola": 41,
    "cello": 42,
    "contrabass": 43,
    "pizzicato_strings": 45,
    "harp": 46,
    "timpani": 47,
    "strings": 48,
    "slow_strings": 49,
    "synth_strings": 50,
    "choir": 52,
    "voice": 53,
    "synth_voice": 54,
    "trumpet": 56,
    "trombone": 57,
    "tuba": 58,
    "muted_trumpet": 59,
    "french_horn": 60,
    "brass": 61,
    "synth_brass": 62,
    "soprano_sax": 64,
    "alto_sax": 65,
    "tenor_sax": 66,
    "baritone_sax": 67,
    "oboe": 68,
    "bassoon": 70,
    "clarinet": 71,
    "piccolo": 72,
    "flute": 73,
    "pan_flute": 75,
    "whistle": 78,
    "lead": 81,  # saw lead
    "square_lead": 80,
    "pad": 89,  # warm pad
    "new_age_pad": 88,
    "choir_pad": 91,
    "sitar": 104,
    "banjo": 105,
    "kalimba": 108,
    "steel_drums": 114,
}

# General MIDI percussion key map (channel 10).
DRUM_MAP: dict[str, int] = {
    "kick": 36,
    "snare": 38,
    "rimshot": 37,
    "clap": 39,
    "hihat": 42,
    "pedal_hat": 44,
    "open_hat": 46,
    "tom_low": 45,
    "tom_mid": 47,
    "tom_high": 50,
    "crash": 49,
    "ride": 51,
    "ride_bell": 53,
    "tambourine": 54,
    "cowbell": 56,
    "shaker": 70,
}
_DRUM_ALIASES = {
    "bd": "kick",
    "bass_drum": "kick",
    "sd": "snare",
    "hat": "hihat",
    "hh": "hihat",
    "closed_hat": "hihat",
    "oh": "open_hat",
    "open_hihat": "open_hat",
    "cymbal": "crash",
}

ACCENT_VELOCITY = 120
HIT_VELOCITY = 90


def drum_pitch(name: str) -> int:
    key = str(name).strip().lower().replace(" ", "_").replace("-", "_")
    key = _DRUM_ALIASES.get(key, key)
    if key in DRUM_MAP:
        return DRUM_MAP[key]
    raise SpecError(f"Unknown drum '{name}'. Known drums: {', '.join(DRUM_MAP)}.")


def instrument_program(name: str) -> int:
    key = str(name).strip().lower().replace(" ", "_").replace("-", "_")
    if key in INSTRUMENTS:
        return INSTRUMENTS[key]
    raise SpecError(f"Unknown instrument '{name}'. Choose one of: {', '.join(INSTRUMENTS)}.")


# --------------------------------------------------------------------------- spec models

_Strict = ConfigDict(extra="forbid")


class NoteSpec(BaseModel):
    model_config = _Strict

    pitch: Union[int, str] = Field(description="Note name (C4 = middle C = 60, F#3, Bb2) or MIDI number 0-127")
    start: float = Field(ge=0, description="Start time in beats (quarter notes) from the song start")
    duration: float = Field(gt=0, description="Length in beats")
    velocity: int = Field(default=90, ge=1, le=127)


class ChordsSpec(BaseModel):
    model_config = _Strict

    progression: Union[str, list[str]] = Field(description="Roman numerals ('i VI III VII') or chord symbols ('Am F C G')")
    bars_per_chord: float = Field(default=1, gt=0)
    voicing: Literal["triad", "seventh", "as_written"] = "triad"
    rhythm: Literal["whole", "half", "quarter", "eighth", "arpeggio"] = "whole"
    octave: int = Field(default=3, ge=0, le=7, description="Octave of the chord root (3 = C3..B3)")
    velocity: int = Field(default=80, ge=1, le=127)
    repeat: int = Field(default=1, ge=1, le=64, description="Play the progression this many times")
    start: float = Field(default=0, ge=0, description="Start time in beats")


class BasslineSpec(BaseModel):
    model_config = _Strict

    follow_chords_of: str = Field(description="Name of a track in this song that has a 'chords' helper")
    style: Literal["root", "root_fifth", "walking"] = "root"
    octave: int = Field(default=2, ge=0, le=5, description="Octave of the bass roots (2 = C2..B2)")
    velocity: int = Field(default=95, ge=1, le=127)


class TrackSpec(BaseModel):
    model_config = _Strict

    name: str = Field(min_length=1, max_length=64)
    instrument: str | None = None
    channel: int | None = Field(default=None, ge=0, le=15, description="0-15; 9 is drums")
    drums: bool = False
    notes: list[NoteSpec] = Field(default_factory=list)
    pattern: dict[str, str] | None = None
    groove: str | None = Field(
        default=None,
        description="Drum tracks: a ready-made groove instead of 'pattern' (rock, pop, hiphop, lofi, house, "
        "funk, reggae, trap, ballad, waltz, bossa, shuffle)",
    )
    bars: int | None = Field(default=None, ge=1, le=1024)
    steps_per_beat: int = Field(default=4, ge=1, le=8, description="Pattern resolution; 4 = 16th notes")
    pattern_start: float = Field(default=0, ge=0, description="Start of the drum pattern in beats")
    chords: ChordsSpec | None = None
    bassline: BasslineSpec | None = None
    melody: str | None = Field(
        default=None,
        description="Compact melody: space-separated PITCH:BEATS tokens played one after another, "
        "e.g. 'E4:1 E4:1 F4:1 G4:1 r:1 C5+E5:2'. 'r' is a rest, '+' stacks a chord, an optional "
        "third part is velocity (G4:1:110), '|' bar lines are ignored.",
    )
    melody_start: float = Field(default=0, ge=0, description="Start of the melody in beats")
    melody_repeat: int = Field(default=1, ge=1, le=64, description="Play the melody this many times")

    @field_validator("instrument")
    @classmethod
    def _check_instrument(cls, v: str | None) -> str | None:
        if v is not None:
            try:
                instrument_program(v)
            except SpecError as e:
                raise ValueError(str(e)) from None
        return v

    @model_validator(mode="after")
    def _check_content(self) -> "TrackSpec":
        if self.drums:
            if self.chords or self.bassline:
                raise ValueError(f"track '{self.name}': drum tracks can't use 'chords' or 'bassline'")
            if self.instrument:
                raise ValueError(
                    f"track '{self.name}': drum tracks don't take an 'instrument' (they always use the GM drum kit)"
                )
            if self.channel is not None and self.channel != DRUM_CHANNEL:
                raise ValueError(f"track '{self.name}': drum tracks always use channel 9 (MIDI channel 10)")
            if self.groove:
                if self.pattern:
                    raise ValueError(f"track '{self.name}': use either 'groove' or 'pattern', not both")
                try:
                    g = styles.groove(self.groove)
                except KeyError as e:
                    raise ValueError(str(e.args[0])) from None
                self.pattern = dict(g.pattern)
                self.steps_per_beat = g.steps_per_beat
            if not self.pattern and not self.notes:
                raise ValueError(f"track '{self.name}': a drum track needs a 'pattern', 'groove' or 'notes'")
        else:
            if self.groove:
                raise ValueError(f"track '{self.name}': 'groove' is only for drum tracks (set \"drums\": true)")
            if self.pattern:
                raise ValueError(f"track '{self.name}': 'pattern' is only for drum tracks (set \"drums\": true)")
            if self.channel == DRUM_CHANNEL:
                raise ValueError(
                    f"track '{self.name}': channel 9 (MIDI channel 10) is the drum channel; "
                    "set \"drums\": true or pick another channel"
                )
            if not (self.notes or self.chords or self.bassline or self.melody):
                raise ValueError(f"track '{self.name}' is empty: give it 'notes', 'melody', 'chords' or 'bassline'")
            if self.chords and self.bassline:
                raise ValueError(f"track '{self.name}': use either 'chords' or 'bassline', not both")
        return self


class SongSpec(BaseModel):
    model_config = _Strict

    title: str = Field(default="Untitled Sketch", min_length=1, max_length=120)
    tempo: float = Field(default=120, ge=20, le=300, description="Beats (quarter notes) per minute")
    time_signature: tuple[int, int] = (4, 4)
    key: str | None = Field(default=None, description="e.g. 'A minor', 'C major', 'D dorian'")
    tracks: list[TrackSpec] = Field(min_length=1, max_length=MAX_TRACKS)

    @field_validator("time_signature")
    @classmethod
    def _check_ts(cls, v: tuple[int, int]) -> tuple[int, int]:
        num, den = v
        if not 1 <= num <= 32:
            raise ValueError("time signature numerator must be 1-32")
        if den not in (1, 2, 4, 8, 16, 32):
            raise ValueError("time signature denominator must be 1, 2, 4, 8, 16 or 32")
        return v

    @model_validator(mode="after")
    def _check_tracks(self) -> "SongSpec":
        names = [t.name for t in self.tracks]
        dupes = sorted({n for n in names if names.count(n) > 1})
        if dupes:
            raise ValueError(f"track names must be unique; duplicated: {', '.join(dupes)}")
        by_name = {t.name: t for t in self.tracks}
        for t in self.tracks:
            if t.bassline:
                target = by_name.get(t.bassline.follow_chords_of)
                if target is None:
                    raise ValueError(
                        f"track '{t.name}': follow_chords_of='{t.bassline.follow_chords_of}' "
                        f"is not a track name (tracks: {', '.join(names)})"
                    )
                if target.chords is None:
                    raise ValueError(
                        f"track '{t.name}': track '{target.name}' has no 'chords' helper to follow"
                    )
        return self

    @property
    def beats_per_bar(self) -> float:
        num, den = self.time_signature
        return num * 4 / den


def format_validation_error(err: ValidationError) -> str:
    lines = []
    for e in err.errors():
        loc = ""
        for part in e["loc"]:
            loc += f"[{part}]" if isinstance(part, int) else (f".{part}" if loc else str(part))
        msg = e["msg"].removeprefix("Value error, ")
        if e["type"] == "extra_forbidden":
            msg = "unknown field (check spelling)"
        lines.append(f"- {loc or 'song'}: {msg}")
    return "The song spec has problems:\n" + "\n".join(lines)


def parse_song(spec: dict[str, Any] | SongSpec) -> SongSpec:
    """Validate a song dict. Raises :class:`SpecError` with readable messages."""
    if isinstance(spec, SongSpec):
        return spec
    if not isinstance(spec, dict):
        raise SpecError("The song spec must be a JSON object with at least a 'tracks' list.")
    try:
        return SongSpec.model_validate(spec)
    except ValidationError as err:
        raise SpecError(format_validation_error(err)) from None


# --------------------------------------------------------------------------- realisation


@dataclass(frozen=True)
class Note:
    pitch: int
    start: float  # beats
    duration: float  # beats
    velocity: int


@dataclass
class TrackSummary:
    name: str
    channel: int
    program: int
    instrument: str
    drums: bool
    note_count: int
    lowest: str | None
    highest: str | None

    def as_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass
class ComposeResult:
    midi: mido.MidiFile
    title: str
    tempo: float
    time_signature: tuple[int, int]
    key: str | None
    tracks: list[TrackSummary]
    total_beats: float
    bars: int
    duration_seconds: float
    warnings: list[str] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "tempo": self.tempo,
            "time_signature": list(self.time_signature),
            "key": self.key,
            "bars": self.bars,
            "beats": self.total_beats,
            "duration_seconds": round(self.duration_seconds, 2),
            "tracks": [t.as_dict() for t in self.tracks],
            "warnings": self.warnings,
        }


def _pitch(value: int | str, drums: bool, where: str) -> int:
    if drums and isinstance(value, str) and not value.strip()[:1].isdigit():
        try:
            return drum_pitch(value)
        except SpecError:
            pass  # fall through: maybe it's a note name like "C2"
    try:
        return theory.parse_note(value)
    except TheoryError as e:
        extra = f" (or a drum name: {', '.join(DRUM_MAP)})" if drums else ""
        raise SpecError(f"{where}: {e}{extra}") from None


def _explicit_notes(track: TrackSpec, idx: int) -> list[Note]:
    out = []
    for n_i, n in enumerate(track.notes):
        where = f"tracks[{idx}] '{track.name}' notes[{n_i}]"
        out.append(Note(_pitch(n.pitch, track.drums, where), n.start, n.duration, n.velocity))
    return out


def parse_melody(text: str, start: float = 0.0, repeat: int = 1, default_velocity: int = 90, where: str = "melody") -> list[Note]:
    """Parse the compact melody format (see TrackSpec.melody) into notes."""
    tokens = [t for t in text.replace("|", " ").split() if t]
    if not tokens:
        raise SpecError(f"{where}: the melody is empty")
    one: list[tuple[list[int], float, float, int]] = []
    pos = 0.0
    for i, tok in enumerate(tokens):
        parts = tok.split(":")
        if len(parts) not in (2, 3):
            raise SpecError(f"{where}: token {i + 1} '{tok}' should look like PITCH:BEATS (e.g. E4:1, r:0.5)")
        try:
            dur = float(parts[1])
        except ValueError:
            raise SpecError(f"{where}: token {i + 1} '{tok}': '{parts[1]}' is not a number of beats") from None
        if not dur > 0:
            raise SpecError(f"{where}: token {i + 1} '{tok}': the length must be more than 0 beats")
        vel = default_velocity
        if len(parts) == 3:
            try:
                vel = int(parts[2])
            except ValueError:
                raise SpecError(f"{where}: token {i + 1} '{tok}': velocity must be a whole number") from None
            if not 1 <= vel <= 127:
                raise SpecError(f"{where}: token {i + 1} '{tok}': velocity must be 1-127")
        if parts[0].lower() not in ("r", "rest", "-"):
            pitches = []
            for name in parts[0].split("+"):
                try:
                    pitches.append(theory.parse_note(name))
                except TheoryError as e:
                    raise SpecError(f"{where}: token {i + 1} '{tok}': {e}") from None
            one.append((pitches, pos, dur, vel))
        pos += dur
    out: list[Note] = []
    for r in range(repeat):
        offset = start + r * pos
        for pitches, p0, dur, vel in one:
            out.extend(Note(p, offset + p0, dur, vel) for p in pitches)
    return out


def _pattern_notes(track: TrackSpec, idx: int, bars: int, beats_per_bar: float) -> list[Note]:
    assert track.pattern is not None
    step = 1 / track.steps_per_beat
    steps_per_bar = beats_per_bar * track.steps_per_beat
    if abs(steps_per_bar - round(steps_per_bar)) > 1e-9:
        raise SpecError(
            f"track '{track.name}': a bar of this time signature isn't a whole number of steps; "
            "change steps_per_beat"
        )
    total_steps = int(round(steps_per_bar)) * bars
    notes = []
    for drum, raw in sorted(track.pattern.items(), key=lambda kv: (drum_pitch_safe(kv[0]), kv[0])):
        pitch = drum_pitch(drum)
        steps = "".join(ch for ch in raw if ch not in " |")
        if not steps:
            raise SpecError(f"track '{track.name}': pattern for '{drum}' is empty")
        bad = sorted({ch for ch in steps if ch not in "xX.-"})
        if bad:
            raise SpecError(
                f"track '{track.name}': pattern for '{drum}' has invalid characters {bad}; "
                "use x (hit), X (accent) and . (rest)"
            )
        for i in range(total_steps):
            ch = steps[i % len(steps)]
            if ch in "xX":
                vel = ACCENT_VELOCITY if ch == "X" else HIT_VELOCITY
                notes.append(Note(pitch, track.pattern_start + i * step, step, vel))
    return notes


def drum_pitch_safe(name: str) -> int:
    try:
        return drum_pitch(name)
    except SpecError:
        return 999


@dataclass(frozen=True)
class ChordEvent:
    chord: Chord
    start: float
    duration: float


def _chord_timeline(track: TrackSpec, key: Key | None, beats_per_bar: float) -> list[ChordEvent]:
    spec = track.chords
    assert spec is not None
    try:
        chords = theory.parse_progression(spec.progression, key)
    except TheoryError as e:
        raise SpecError(f"track '{track.name}' chords: {e}") from None
    if spec.voicing == "triad":
        chords = [theory.to_triad(c) for c in chords]
    elif spec.voicing == "seventh":
        chords = [theory.to_seventh(c, key) for c in chords]
    length = spec.bars_per_chord * beats_per_bar
    events = []
    t = spec.start
    for _ in range(spec.repeat):
        for c in chords:
            events.append(ChordEvent(c, t, length))
            t += length
    return events


def _hits(start: float, length: float, hit: float) -> list[tuple[float, float]]:
    """Split [start, start+length) into hits of size ``hit`` (last one truncated)."""
    out = []
    t = 0.0
    while t < length - 1e-9:
        d = min(hit, length - t)
        out.append((start + t, d))
        t += hit
    return out


def _chord_notes(track: TrackSpec, timeline: list[ChordEvent], beats_per_bar: float) -> list[Note]:
    spec = track.chords
    assert spec is not None
    notes = []
    for ev in timeline:
        try:
            pitches = ev.chord.pitches(spec.octave)
        except TheoryError as e:
            raise SpecError(f"track '{track.name}': {e}") from None
        if spec.rhythm == "arpeggio":
            # eighth notes up the chord, cycling, a bit softer
            for i, (t, d) in enumerate(_hits(ev.start, ev.duration, 0.5)):
                notes.append(Note(pitches[i % len(pitches)], t, d, spec.velocity))
            continue
        hit = {"whole": beats_per_bar, "half": 2.0, "quarter": 1.0, "eighth": 0.5}[spec.rhythm]
        for t, d in _hits(ev.start, ev.duration, hit):
            for p in pitches:
                notes.append(Note(p, t, d, spec.velocity))
    return notes


def _bass_notes(track: TrackSpec, timeline: list[ChordEvent], beats_per_bar: float) -> list[Note]:
    spec = track.bassline
    assert spec is not None
    base = (spec.octave + 1) * 12

    def place(pc: int) -> int:
        n = base + pc % 12
        if not 0 <= n <= 127:
            raise SpecError(f"track '{track.name}': bass octave {spec.octave} is outside the MIDI range")
        return n

    notes = []
    for i, ev in enumerate(timeline):
        c = ev.chord
        root_pc = c.bass if c.bass is not None else c.root
        root = place(root_pc)
        tones = c.tones()
        fifth_pc = tones[2] if len(tones) > 2 else (c.root + 7) % 12
        fifth = root + ((fifth_pc - root_pc) % 12)
        if spec.style == "root":
            for t, d in _hits(ev.start, ev.duration, beats_per_bar):
                notes.append(Note(root, t, d, spec.velocity))
        elif spec.style == "root_fifth":
            half = beats_per_bar / 2
            for j, (t, d) in enumerate(_hits(ev.start, ev.duration, half)):
                notes.append(Note(root if j % 2 == 0 else fifth, t, d, spec.velocity))
        else:  # walking: quarter notes, chord tones then an approach note into the next chord
            third = root + ((tones[1] - root_pc) % 12) if len(tones) > 1 else fifth
            cycle = [root, third, fifth, root + 12 if root + 12 <= 127 else root]
            beats = _hits(ev.start, ev.duration, 1.0)
            nxt = timeline[i + 1].chord if i + 1 < len(timeline) else timeline[0].chord
            next_root = place(nxt.bass if nxt.bass is not None else nxt.root)
            for j, (t, d) in enumerate(beats):
                if j == len(beats) - 1 and len(beats) > 1:
                    # chromatic approach: a semitone below the next root if it lies above, else above
                    p = next_root - 1 if next_root > root else next_root + 1
                else:
                    p = cycle[j % len(cycle)]
                notes.append(Note(max(0, min(127, p)), t, d, spec.velocity))
    return notes


def _fix_overlaps(notes: list[Note]) -> list[Note]:
    """Same pitch re-struck while still sounding: end the earlier note at the new start."""
    by_pitch: dict[int, list[Note]] = {}
    for n in sorted(notes, key=lambda n: (n.pitch, n.start, -n.duration, -n.velocity)):
        by_pitch.setdefault(n.pitch, []).append(n)
    fixed = []
    for pitch_notes in by_pitch.values():
        for i, n in enumerate(pitch_notes):
            end = n.start + n.duration
            if i + 1 < len(pitch_notes) and pitch_notes[i + 1].start < end:
                end = pitch_notes[i + 1].start
            if end - n.start > 1e-9:
                fixed.append(Note(n.pitch, n.start, end - n.start, n.velocity))
    return fixed


def _ticks(beats: float) -> int:
    return int(round(beats * TICKS_PER_BEAT))


def _track_messages(notes: list[Note], channel: int) -> list[tuple[int, int, mido.Message]]:
    events: list[tuple[int, int, int, mido.Message]] = []
    for n in notes:
        on = _ticks(n.start)
        off = max(on + 1, _ticks(n.start + n.duration))
        # sort key: tick, note_off (0) before note_on (1), pitch
        events.append((on, 1, n.pitch, mido.Message("note_on", channel=channel, note=n.pitch, velocity=n.velocity)))
        events.append((off, 0, n.pitch, mido.Message("note_off", channel=channel, note=n.pitch, velocity=0)))
    events.sort(key=lambda e: (e[0], e[1], e[2]))
    return [(tick, kind, msg) for tick, kind, _p, msg in events]


def _to_delta(abs_events: list[tuple[int, mido.Message | mido.MetaMessage]], end_tick: int) -> mido.MidiTrack:
    track = mido.MidiTrack()
    last = 0
    for tick, msg in abs_events:
        track.append(msg.copy(time=tick - last))
        last = tick
    track.append(mido.MetaMessage("end_of_track", time=max(0, end_tick - last)))
    return track


def compose(spec: dict[str, Any] | SongSpec) -> ComposeResult:
    """Validate ``spec`` and build a :class:`mido.MidiFile` (nothing is written to disk)."""
    song = parse_song(spec)
    warnings: list[str] = []
    try:
        key = theory.parse_key(song.key) if song.key else None
    except TheoryError as e:
        raise SpecError(f"key: {e}") from None
    bpb = song.beats_per_bar

    # Channels: explicit ones are kept, the rest get the next free melodic channel.
    used = {t.channel for t in song.tracks if t.channel is not None}
    free = [c for c in range(16) if c != DRUM_CHANNEL and c not in used]
    channels: list[int] = []
    for t in song.tracks:
        if t.drums:
            channels.append(DRUM_CHANNEL)
        elif t.channel is not None:
            channels.append(t.channel)
        else:
            if not free:
                raise SpecError("Too many melodic tracks for 15 MIDI channels; set channels explicitly.")
            channels.append(free.pop(0))
    melodic_channels = [c for t, c in zip(song.tracks, channels) if not t.drums]
    shared = sorted({c for c in melodic_channels if melodic_channels.count(c) > 1})
    if shared:
        warnings.append(
            f"Channel(s) {shared} are shared by several tracks; they will share one instrument on playback."
        )

    # Pass 1: chord timelines, explicit notes, chords and bass (everything except drum patterns).
    timelines: dict[str, list[ChordEvent]] = {}
    for t in song.tracks:
        if t.chords:
            timelines[t.name] = _chord_timeline(t, key, bpb)

    track_notes: list[list[Note]] = []
    for i, t in enumerate(song.tracks):
        notes = _explicit_notes(t, i)
        if t.melody:
            notes += parse_melody(t.melody, t.melody_start, t.melody_repeat, where=f"tracks[{i}] '{t.name}' melody")
        if t.chords:
            notes += _chord_notes(t, timelines[t.name], bpb)
        if t.bassline:
            notes += _bass_notes(t, timelines[t.bassline.follow_chords_of], bpb)
        track_notes.append(notes)

    non_pattern_end = max((n.start + n.duration for ns in track_notes for n in ns), default=0.0)
    song_bars_so_far = math.ceil(non_pattern_end / bpb - 1e-9) if non_pattern_end else 0

    # Pass 2: drum patterns. Without 'bars', a pattern fills the song (or plays once if the song is empty).
    for i, t in enumerate(song.tracks):
        if t.pattern:
            bars = t.bars
            if bars is None:
                longest = max(len("".join(ch for ch in p if ch not in " |")) for p in t.pattern.values())
                pattern_bars = max(1, math.ceil(longest / (bpb * t.steps_per_beat) - 1e-9))
                bars = song_bars_so_far or pattern_bars
            track_notes[i] += _pattern_notes(t, i, bars, bpb)

    total_notes = sum(len(ns) for ns in track_notes)
    if total_notes == 0:
        raise SpecError("The song has no notes.")
    if total_notes > MAX_NOTES:
        raise SpecError(f"The song has {total_notes} notes; the limit is {MAX_NOTES}.")

    track_notes = [_fix_overlaps(ns) for ns in track_notes]
    total_beats = max(n.start + n.duration for ns in track_notes for n in ns)
    if total_beats > MAX_BEATS:
        raise SpecError(f"The song is {total_beats:g} beats long; the limit is {MAX_BEATS} beats.")
    bars = max(1, math.ceil(total_beats / bpb - 1e-9))
    end_tick = _ticks(bars * bpb)

    midi = mido.MidiFile(type=1, ticks_per_beat=TICKS_PER_BEAT)

    # Conductor / meta track
    meta: list[tuple[int, mido.MetaMessage]] = [
        (0, mido.MetaMessage("track_name", name=song.title)),
        (
            0,
            mido.MetaMessage(
                "time_signature",
                numerator=song.time_signature[0],
                denominator=song.time_signature[1],
                clocks_per_click=24,
                notated_32nd_notes_per_beat=8,
            ),
        ),
        (0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(song.tempo))),
    ]
    if key is not None and key.mido_key_signature():
        meta.append((0, mido.MetaMessage("key_signature", key=key.mido_key_signature())))
    elif key is not None:
        warnings.append(f"Key '{key.name()}' can't be written as a MIDI key signature (modes aren't supported); skipped.")
    midi.tracks.append(_to_delta(meta, end_tick))

    summaries = []
    for t, ch, notes in zip(song.tracks, channels, track_notes):
        if t.drums:
            program, inst_name = 0, "drum_kit"
        else:
            inst_name = t.instrument or ("bass" if t.bassline else "piano")
            program = instrument_program(inst_name)
        events: list[tuple[int, mido.Message | mido.MetaMessage]] = [
            (0, mido.MetaMessage("track_name", name=t.name)),
            (0, mido.Message("program_change", channel=ch, program=program)),
        ]
        events += [(tick, msg) for tick, _k, msg in _track_messages(notes, ch)]
        midi.tracks.append(_to_delta(events, end_tick))
        pitches = [n.pitch for n in notes]
        summaries.append(
            TrackSummary(
                name=t.name,
                channel=ch,
                program=program,
                instrument=inst_name,
                drums=t.drums,
                note_count=len(notes),
                lowest=theory.midi_to_name(min(pitches)) if pitches else None,
                highest=theory.midi_to_name(max(pitches)) if pitches else None,
            )
        )

    return ComposeResult(
        midi=midi,
        title=song.title,
        tempo=song.tempo,
        time_signature=tuple(song.time_signature),
        key=key.name() if key else None,
        tracks=summaries,
        total_beats=total_beats,
        bars=bars,
        duration_seconds=bars * bpb * 60.0 / song.tempo,
        warnings=warnings,
    )


def midi_bytes(midi: mido.MidiFile) -> bytes:
    buf = io.BytesIO()
    midi.save(file=buf)
    return buf.getvalue()
