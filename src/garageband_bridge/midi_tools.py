"""Editing existing MIDI files: transpose, change tempo, quantize, humanize.

Works on any standard MIDI file (type 0 or 1), not only ones this bridge wrote.
The original file is never changed; the result is returned as a new MidiFile.
Notes are paired note_on/note_off per channel and pitch (first in, first out), edited,
and written back; every other message (names, programs, controllers, meta events)
stays at its original time.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Iterable

import mido

DRUM_CHANNEL = 9


class MidiEditError(Exception):
    """Errors whose message is shown to the user as-is."""


@dataclass
class _Note:
    start: int
    end: int
    channel: int
    pitch: int
    velocity: int
    off_velocity: int = 0


@dataclass
class EditReport:
    notes_changed: int
    notes_dropped: int
    tracks_edited: list[int]
    tempo_bpm: float | None


def _split_track(track: mido.MidiTrack) -> tuple[list[_Note], list[tuple[int, mido.Message]], int]:
    """Absolute-time notes, all other messages, and the end tick (end_of_track)."""
    tick = 0
    open_notes: dict[tuple[int, int], list[tuple[int, int]]] = {}
    notes: list[_Note] = []
    other: list[tuple[int, mido.Message]] = []
    end = 0
    for msg in track:
        tick += msg.time
        if msg.type == "note_on" and msg.velocity > 0:
            open_notes.setdefault((msg.channel, msg.note), []).append((tick, msg.velocity))
        elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
            stack = open_notes.get((msg.channel, msg.note))
            if stack:
                start, vel = stack.pop(0)
                notes.append(_Note(start, tick, msg.channel, msg.note, vel, getattr(msg, "velocity", 0)))
        elif msg.type == "end_of_track":
            end = tick
        else:
            other.append((tick, msg))
    # Notes never switched off end at the last tick of the track.
    for (ch, pitch), stack in open_notes.items():
        for start, vel in stack:
            notes.append(_Note(start, max(tick, start + 1), ch, pitch, vel))
    return notes, other, max(end, tick)


def _join_track(notes: list[_Note], other: list[tuple[int, mido.Message]], end: int) -> mido.MidiTrack:
    events: list[tuple[int, int, mido.Message]] = [(t, 1, m) for t, m in other]
    for n in notes:
        events.append((n.start, 2, mido.Message("note_on", channel=n.channel, note=n.pitch, velocity=n.velocity)))
        events.append((n.end, 0, mido.Message("note_off", channel=n.channel, note=n.pitch, velocity=n.off_velocity)))
    # At the same tick: note_offs first, then other messages (programs etc.), then note_ons.
    events.sort(key=lambda e: (e[0], e[1]))
    last_tick = max([end] + [e[0] for e in events])
    out = mido.MidiTrack()
    prev = 0
    for t, _, m in events:
        out.append(m.copy(time=t - prev))
        prev = t
    out.append(mido.MetaMessage("end_of_track", time=last_tick - prev))
    return out


def _select_tracks(mf: mido.MidiFile, tracks: Iterable[int | str] | None) -> list[int]:
    if tracks is None:
        return list(range(len(mf.tracks)))
    names = {}
    for i, tr in enumerate(mf.tracks):
        for m in tr:
            if m.type == "track_name":
                names.setdefault(m.name.lower(), i)
                break
    chosen = []
    for t in tracks:
        if isinstance(t, int) or (isinstance(t, str) and t.isdigit()):
            i = int(t)
            if not 0 <= i < len(mf.tracks):
                raise MidiEditError(f"Track index {i} doesn't exist (the file has tracks 0-{len(mf.tracks) - 1}).")
            chosen.append(i)
        else:
            i = names.get(str(t).lower())
            if i is None:
                raise MidiEditError(f"No track named '{t}'. Tracks: {', '.join(names) or 'none are named'}.")
            chosen.append(i)
    return sorted(set(chosen))


def edit_midi(
    mf: mido.MidiFile,
    transpose: int = 0,
    tempo: float | None = None,
    quantize: float | None = None,
    quantize_strength: float = 1.0,
    humanize_ms: float = 0.0,
    humanize_velocity: int = 0,
    velocity_scale: float = 1.0,
    tracks: Iterable[int | str] | None = None,
    include_drums_in_transpose: bool = False,
    seed: int = 0,
) -> tuple[mido.MidiFile, EditReport]:
    """Return an edited copy of ``mf``.

    transpose: semitones (drums are left alone unless include_drums_in_transpose).
    tempo: new BPM; replaces every tempo event (or adds one) so the song plays faster/slower.
    quantize: grid in beats (1 = quarter, 0.5 = eighth, 0.25 = sixteenth, 1/3 = eighth triplet);
      note starts move toward the grid by quantize_strength (0-1), lengths are kept.
    humanize_ms / humanize_velocity: random +- timing (milliseconds at the file's tempo) and
      velocity, reproducible with ``seed``.
    velocity_scale: multiply velocities (0.5 = softer, 1.5 = louder), clamped to 1-127.
    tracks: indices or names to edit (default: all).
    """
    if mf.type == 2:
        raise MidiEditError("MIDI type 2 files (independent patterns) aren't supported.")
    if not -48 <= transpose <= 48:
        raise MidiEditError("transpose must be between -48 and 48 semitones.")
    if tempo is not None and not 20 <= tempo <= 300:
        raise MidiEditError("tempo must be between 20 and 300 BPM.")
    if quantize is not None and not 1 / 32 <= quantize <= 4:
        raise MidiEditError("quantize is a grid in beats between 1/32 and 4 (0.25 = sixteenth notes).")
    if not 0 <= quantize_strength <= 1:
        raise MidiEditError("quantize_strength must be between 0 and 1.")
    if not 0 <= humanize_ms <= 100:
        raise MidiEditError("humanize_ms must be between 0 and 100.")
    if not 0 <= humanize_velocity <= 40:
        raise MidiEditError("humanize_velocity must be between 0 and 40.")
    if not 0.1 <= velocity_scale <= 4:
        raise MidiEditError("velocity_scale must be between 0.1 and 4.")

    tpb = mf.ticks_per_beat
    selected = set(_select_tracks(mf, tracks))
    file_tempo = next((m.tempo for tr in mf.tracks for m in tr if m.type == "set_tempo"), 500000)
    ticks_per_ms = tpb / (file_tempo / 1000.0)
    rng = random.Random(seed)

    out = mido.MidiFile(type=mf.type, ticks_per_beat=tpb)
    changed = dropped = 0
    tempo_written = False
    for i, tr in enumerate(mf.tracks):
        notes, other, end = _split_track(tr)
        if tempo is not None:
            new_other = []
            for t, m in other:
                if m.type == "set_tempo":
                    if not tempo_written:
                        new_other.append((t, m.copy(tempo=mido.bpm2tempo(tempo))))
                        tempo_written = True
                    # later tempo changes are dropped: the whole song now plays at one tempo
                else:
                    new_other.append((t, m))
            other = new_other
        if i in selected and notes:
            kept = []
            for n in notes:
                orig = (n.start, n.end, n.pitch, n.velocity)
                length = n.end - n.start
                if transpose and (n.channel != DRUM_CHANNEL or include_drums_in_transpose):
                    n.pitch += transpose
                    if not 0 <= n.pitch <= 127:
                        dropped += 1
                        continue
                if quantize:
                    grid = quantize * tpb
                    target = round(n.start / grid) * grid
                    n.start = int(round(n.start + (target - n.start) * quantize_strength))
                if humanize_ms:
                    n.start = max(0, n.start + int(round(rng.uniform(-humanize_ms, humanize_ms) * ticks_per_ms)))
                n.end = n.start + max(1, length)
                if humanize_velocity:
                    n.velocity += rng.randint(-humanize_velocity, humanize_velocity)
                if velocity_scale != 1.0:
                    n.velocity = int(round(n.velocity * velocity_scale))
                n.velocity = min(127, max(1, n.velocity))
                if (n.start, n.end, n.pitch, n.velocity) != orig:
                    changed += 1
                kept.append(n)
            notes = kept
        out.tracks.append(_join_track(notes, other, end))
    if tempo is not None and not tempo_written:
        out.tracks[0].insert(0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(tempo), time=0))
    return out, EditReport(changed, dropped, sorted(selected), tempo)
