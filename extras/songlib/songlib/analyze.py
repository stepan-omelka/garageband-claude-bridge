"""Quality checks used by the tests and the build script."""
from __future__ import annotations

from .engine import Song


def clash_ratio(song: Song, grid: float = 0.25) -> float:
    """Share of sounding grid slots where some pair of notes is a minor second or minor ninth apart
    and both notes last at least a beat (passing tones are fine)."""
    end = song.length_beats
    n = int(end / grid) + 1
    slots = [[] for _ in range(n)]
    for t in song.tracks:
        if t.channel == 9:
            continue
        for note in t.notes:
            if note.dur < 0.9:
                continue
            a, b = int(note.start / grid + 0.5), int((note.start + note.dur) / grid)
            for i in range(max(0, a), min(n, b)):
                slots[i].append(note.pitch)
    bad = total = 0
    for s in slots:
        if len(s) < 2:
            continue
        total += 1
        ps = sorted(set(s))
        if any(abs(y - x) in (1, 13) for i, x in enumerate(ps) for y in ps[i + 1:]):
            bad += 1
    return bad / total if total else 0.0


def lead_chord_fit(song: Song, lead_names: tuple[str, ...], chord_track: str) -> float:
    """Duration-weighted share of lead notes on beats that belong to the chord sounding then."""
    leads = [t for t in song.tracks if t.name in lead_names]
    chords = next((t for t in song.tracks if t.name == chord_track), None)
    if not leads or not chords:
        return 1.0
    good = total = 0.0
    for lt in leads:
        for n in lt.notes:
            sounding = {c.pitch % 12 for c in chords.notes if c.start <= n.start + 0.05 < c.start + c.dur}
            if not sounding:
                continue
            total += n.dur
            if n.pitch % 12 in sounding:
                good += n.dur
    return good / total if total else 1.0
