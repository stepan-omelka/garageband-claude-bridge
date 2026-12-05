"""Accompaniment, bass, drum and melody generators that write into Tracks."""
from __future__ import annotations

import random

from .engine import (Chord, Track, bass_note, chord_at, fit_to_chord, pitch_class,
                     scale_notes, voice_chord)

Prog = list[tuple[float, float, Chord]]

# ------------------------------------------------------------------ drums

DRUM = {
    "K": 36, "S": 38, "C": 39, "Rim": 37, "H": 42, "P": 44, "O": 46, "R": 51, "Bell": 53,
    "Y": 49, "Y2": 57, "T": 54, "Sh": 70, "Cb": 56, "LT": 45, "MT": 47, "HT": 50, "FT": 41,
    "Tri": 81, "Snap": 39, "Cl": 75, "Wb": 76,
}

# step strings: x normal, X accent, o ghost, r = 32nd roll (2 hits), t = triplet roll
GROOVES: dict[str, dict[str, str]] = {
    "lofi": {"K": "x......x..x.....", "S": "....x.......x...", "H": "x.x.xox.x.x.xoxo"},
    "lofi2": {"K": "x.....x...x..x..", "Rim": "....x.......x...", "H": "x.xox.x.x.xox.x."},
    "pop": {"K": "x.......x.x.....", "S": "....x.......x...", "H": "x.x.x.x.x.x.x.x."},
    "four": {"K": "x...x...x...x...", "C": "....x.......x...", "O": "..x...x...x...x.",
             "H": "x.o.x.o.x.o.x.o."},
    "rock": {"K": "x.....x.x.....x.", "S": "....X.......X...", "H": "x.x.x.x.x.x.x.x."},
    "halftime": {"K": "x.........x.....", "S": "........X.......", "H": "x.x.x.x.x.x.x.x."},
    "trap": {"K": "x......x..x.....", "C": "........X.......", "H": "x.x.x.xrx.x.xtx."},
    "trap2": {"K": "x.....x...x.x...", "C": "........X.......", "H": "xxx.x.x.xrxxx.xt"},
    "funk": {"K": "x.....x...x..x..", "S": "....X..o.o..X..o", "H": "xxxxxxxxxxxxxxxx"},
    "jazz": {"R": "x...x.x.x...x.x.", "P": "....x.......x...", "K": "o.......o......."},
    "brush": {"S": "o.o.o.o.o.o.o.o.", "K": "o.......o.......", "P": "....x.......x..."},
    "shuffle": {"K": "x.......x.......", "S": "....x.......x...", "H": "x..xx..xx..xx..x"},
    "tropical": {"K": "x...x...x...x...", "Rim": "...x..x....x..x.", "Sh": "xoxoxoxoxoxoxoxo"},
    "march": {"S": "X.oox.o.X.oox.x.", "K": "x.......x......."},
    "shanty": {"K": "x...x...x...x...", "S": "....x.......x...", "T": "..x...x...x...x."},
    "cinematic": {"K": "x.......x.....x.", "LT": "x..x..x.x..x..x.", "S": "........X......."},
    "epic": {"K": "x..x..x.x..x..x.", "S": "....X.......X...", "LT": "..x...x...x..xxx",
             "Y2": "x..............."},
    "soft": {"K": "x.......x.......", "Rim": "....x.......x...", "Sh": "x.x.x.x.x.x.x.x."},
    "claps": {"K": "x.......x.......", "C": "....x.......x...", "T": "x.x.x.x.x.x.x.x."},
    "chip": {"K": "x...x...x...x...", "S": "....x.......x...", "H": "x.x.x.x.x.x.x.x."},
    "disco": {"K": "x...x...x...x...", "S": "....x.......x...", "O": "..x...x...x...x."},
    "dembow": {"K": "x...x...x...x...", "S": "...x..x....x..x."},
    # 3/4 (12 sixteenth steps)
    "waltz": {"K": "x...........", "S": "....o...o...", "H": "x...x...x..."},
    "waltz_brush": {"K": "o...........", "S": "o.o.o.o.o.o.", "P": "....x...x..."},
    # 6/8 (12 sixteenth steps, felt in two)
    "sixeight": {"K": "x.....x.....", "S": "......x.....", "H": "x.x.x.x.x.x."},
    "sixeight_soft": {"K": "x...........", "Rim": "......x.....", "Sh": "x.x.x.x.x.x."},
    # 2/4 (8 steps)
    "galop": {"K": "x...x...", "S": "..x...x.", "H": "x.x.x.x."},
    "polka": {"K": "x...x...", "S": "..X...X."},
}

VEL = {"X": 118, "x": 96, "o": 52}


def drums(track: Track, groove: str, start_bar: int, bars: int, bar_beats: float,
          vel_scale: float = 1.0, fill_last: bool = False, crash_first: bool = False,
          rng: random.Random | None = None):
    pat = GROOVES[groove]
    steps = len(next(iter(pat.values())))
    step = bar_beats / steps
    for b in range(bars):
        t0 = (start_bar + b) * bar_beats
        is_fill = fill_last and b == bars - 1 and bar_beats >= 2
        for inst, s in pat.items():
            for i, ch in enumerate(s):
                if ch == ".":
                    continue
                t = t0 + i * step
                if is_fill and t >= t0 + bar_beats - 1 and inst in ("S", "C", "Rim", "H", "O"):
                    continue
                v = int(VEL.get(ch, 96) * vel_scale)
                if ch == "r":
                    for k in range(2):
                        track.add(t + k * step / 2, step / 2, DRUM[inst], int(80 * vel_scale))
                elif ch == "t":
                    for k in range(3):
                        track.add(t + k * step / 3, step / 3, DRUM[inst], int(78 * vel_scale))
                else:
                    track.add(t, step, DRUM[inst], v)
        if is_fill:
            ft = t0 + bar_beats - 1
            toms = [DRUM["S"], DRUM["S"], DRUM["HT"], DRUM["MT"]] if groove not in ("lofi", "lofi2", "soft", "jazz", "brush") else [DRUM["S"]] * 2
            n = 4
            for k in range(n):
                track.add(ft + k * 0.25, 0.25, toms[k % len(toms)], int((70 + k * 12) * vel_scale))
        if crash_first and b == 0:
            track.add(t0, 1.0, DRUM["Y"], int(105 * vel_scale))


# ------------------------------------------------------------ comp (chords)


def comp(track: Track, prog: Prog, style: str, offset: float = 0.0, bar_beats: float = 4,
         low: int = 52, high: int = 74, vel: int = 78, rng: random.Random | None = None,
         max_notes: int = 4, avoid=None):
    """`avoid(t, length) -> set of pitch classes` (the melody): chord colour tones a
    semitone away from those are left out so the accompaniment never rubs the tune."""
    rng = rng or random.Random(0)
    prev = None
    for st, ln, ch in prog:
        if avoid is not None:
            ch = _thin(ch, avoid(st + offset, ln))
        if style == "pad" and any(i in ch.intervals for i in (11, 14)):
            # pads sustain under everything: keep them to plain triads / b7
            ch = Chord(ch.root, tuple(i for i in ch.intervals if i not in (11, 14)), ch.bass, ch.symbol)
        v = voice_chord(ch, prev, low, high, max_notes=max_notes)
        prev = v
        t0 = st + offset

        def hit(t, d, vv=vel, notes=v, strum=0.0):
            for i, p in enumerate(notes):
                track.add(t + i * strum, max(0.05, d - i * strum), p, vv)

        if style in ("block", "pad"):
            hit(t0, ln, vel if style == "block" else int(vel * 0.8))
        elif style == "halves":
            k = 0.0
            while k < ln - 1e-9:
                hit(t0 + k, min(2, ln - k) * 0.95, vel if k == 0 else vel - 10)
                k += 2
        elif style == "pulse8":
            k = 0.0
            while k < ln - 1e-9:
                hit(t0 + k, 0.45, vel + (8 if k % 1 == 0 else -8))
                k += 0.5
        elif style == "pulse4":
            k = 0.0
            while k < ln - 1e-9:
                hit(t0 + k, 0.9, vel + (6 if k % 2 == 0 else -6))
                k += 1
        elif style == "lofi":
            hit(t0, min(1.4, ln), vel, strum=0.03)
            if ln >= 3:
                hit(t0 + 1.5, 1.0, vel - 14, strum=0.03)
                if ln >= 4:
                    hit(t0 + 3.5, 0.45, vel - 22, notes=v[1:], strum=0.02)
        elif style == "jazz":
            hit(t0, 0.6, vel)
            if ln >= 2:
                hit(t0 + 1.5, 0.4, vel - 10)
            if ln >= 4:
                hit(t0 + 3, 0.5, vel - 16)
        elif style == "waltz":
            k = 1.0
            while k < ln - 1e-9:
                hit(t0 + k, 0.8, vel - (0 if k % 3 == 1 else 8))
                k += 1 if (k % 3) else 2
        elif style == "oompah":
            k = 0.5 if bar_beats == 2 else 1.0
            step = 1.0 if bar_beats == 2 else 2.0
            while k < ln - 1e-9:
                hit(t0 + k, 0.4 if bar_beats == 2 else 0.8, vel - 6)
                k += step
        elif style == "offbeat":
            k = 0.5
            while k < ln - 1e-9:
                hit(t0 + k, 0.3, vel)
                k += 1
        elif style == "strum":
            pattern = [(0, 0.95, 0), (1, 0.45, 0), (1.5, 0.9, 1), (2.5, 0.45, 1), (3, 0.45, 0), (3.5, 0.45, 1)]
            gv = _guitar_voicing(ch)
            for pos, d, up in pattern:
                if pos >= ln - 1e-9:
                    continue
                notes = list(reversed(gv)) if up else gv
                hit(t0 + pos, d, vel - (12 if up else 0), notes=notes, strum=0.018)
        elif style == "strum34":
            gv = _guitar_voicing(ch)
            for pos, d, up in [(0, 0.95, 0), (1, 0.45, 0), (1.5, 0.45, 1), (2, 0.95, 0)]:
                if pos < ln:
                    hit(t0 + pos, d, vel - (12 if up else 0), notes=list(reversed(gv)) if up else gv, strum=0.018)
        elif style in ("arp8", "arp16", "arp_updown", "arp3"):
            step = 0.25 if style == "arp16" else (1 / 3 if style == "arp3" else 0.5)
            pool = v + [v[0] + 12, v[1] + 12] if style != "arp3" else v + [v[0] + 12]
            seq = pool + pool[-2:0:-1] if style in ("arp_updown", "arp16") else pool
            k, i = 0.0, 0
            while k < ln - 1e-9:
                track.add(t0 + k, step * 0.95, seq[i % len(seq)], vel - (0 if i % 2 == 0 else 10))
                k += step
                i += 1
        elif style == "alberti":
            lo, mid, hi = v[0], v[1] if len(v) > 1 else v[0] + 4, v[-1]
            seq = [lo, hi, mid, hi]
            k, i = 0.0, 0
            while k < ln - 1e-9:
                track.add(t0 + k, 0.45, seq[i % 4], vel - (0 if i % 4 == 0 else 12))
                k += 0.5
                i += 1
        elif style == "power":
            r = bass_note(ch, 40, 52, 45)
            k = 0.0
            while k < ln - 1e-9:
                for p in (r, r + 7, r + 12):
                    track.add(t0 + k, 0.42, p, vel + (10 if k % 1 == 0 else 0))
                k += 0.5
        elif style == "ragtime":  # oom-pah in 2/4: bass on 1 & 2 (from bass track), chords on offbeats
            k = 0.5
            while k < ln - 1e-9:
                hit(t0 + k, 0.4, vel - 4)
                k += 1
        elif style == "swell":
            n = max(1, int(ln))
            for i in range(n):
                hit(t0 + i, 1.0, int(vel * (0.6 + 0.4 * i / max(1, n - 1))))
        else:
            raise ValueError(f"unknown comp style {style}")


def _thin(ch: Chord, mel_pcs: set[int]) -> Chord:
    keep = []
    for i in ch.intervals:
        pc = (ch.root + i) % 12
        rub = any((pc - m) % 12 in (1, 11) for m in mel_pcs)
        if i in (0, 3, 4) or not rub:
            keep.append(i)
    if len(keep) == len(ch.intervals):
        return ch
    if 7 not in keep and len(keep) < 3:
        keep.append(7)
    return Chord(ch.root, tuple(sorted(keep)), ch.bass, ch.symbol)


def melody_avoider(notes, min_dur: float = 0.5):
    """Build an `avoid` callback from absolute (t, dur, pitch) melody notes."""
    longs = [(t, d, p) for t, d, p in notes if d >= min_dur]

    def avoid(t0, ln):
        return {p % 12 for t, d, p in longs if t < t0 + ln - 1e-6 and t + d > t0 + 1e-6}
    return avoid


def _guitar_voicing(ch: Chord) -> list[int]:
    root = bass_note(ch, 40, 52, 45)
    pcs = ch.pcs
    notes = [root]
    n = root
    while len(notes) < 6:
        n += 1
        if n % 12 in pcs and n - notes[-1] >= 3:
            notes.append(n)
    return notes


# -------------------------------------------------------------------- bass


def bassline(track: Track, prog: Prog, style: str, offset: float = 0.0, bar_beats: float = 4,
             vel: int = 92, low: int = 33, high: int = 52, rng: random.Random | None = None):
    rng = rng or random.Random(0)
    for idx, (st, ln, ch) in enumerate(prog):
        t0 = st + offset
        r = bass_note(ch, low, high, (low + high) // 2)
        fifth = r + 7 if r + 7 <= high + 5 else r - 5
        nxt = prog[idx + 1][2] if idx + 1 < len(prog) else ch
        nr = bass_note(nxt, low, high, (low + high) // 2)
        if style == "whole":
            track.add(t0, ln * 0.98, r, vel)
        elif style == "root5":
            track.add(t0, min(ln, 2) * 0.95, r, vel)
            if ln >= 3:
                track.add(t0 + 2, (ln - 2) * 0.95, fifth, vel - 8)
        elif style == "pulse8":
            k = 0.0
            while k < ln - 1e-9:
                track.add(t0 + k, 0.42, r, vel + (6 if k % 1 == 0 else -6))
                k += 0.5
        elif style == "octave8":
            k, i = 0.0, 0
            while k < ln - 1e-9:
                track.add(t0 + k, 0.4, r + (12 if i % 2 else 0), vel - (10 if i % 2 else 0))
                k += 0.5
                i += 1
        elif style == "lofi":
            track.add(t0, 1.3, r, vel)
            if ln >= 3:
                track.add(t0 + 1.75, 0.6, r, vel - 16)
                track.add(t0 + 2.5, 1.0, fifth if rng.random() < 0.5 else r + 12, vel - 10)
                if ln >= 4:
                    track.add(t0 + 3.5, 0.45, nr - 1 if nr - 1 >= low else nr + 2, vel - 22)
        elif style == "walk":
            tones = [r, r + ch.intervals[1] if len(ch.intervals) > 1 else r + 4,
                     r + 7, nr - 1 if nr > r else nr + 1]
            beats = int(round(ln))
            for i in range(beats):
                p = tones[i % 4] if i < beats - 1 else (nr - 1 if nr > r else nr + 1)
                if i == 0:
                    p = r
                track.add(t0 + i, 0.9, p, vel - (0 if i == 0 else 8))
        elif style == "waltz":
            track.add(t0, 0.95, r, vel)
            k = bar_beats
            alt = 0
            while k < ln - 1e-9:
                track.add(t0 + k, 0.95, fifth if alt % 2 == 0 else r, vel - 6)
                k += bar_beats
                alt += 1
        elif style == "oompah":
            step = 1.0 if bar_beats == 2 else 2.0
            k, i = 0.0, 0
            while k < ln - 1e-9:
                track.add(t0 + k, step * 0.45, r if i % 2 == 0 else fifth - 12 if fifth - 12 >= low else fifth, vel)
                k += step
                i += 1
        elif style == "funk":
            pat = [(0, .4, 0), (.75, .2, 12), (1.5, .4, 0), (2.25, .2, 0), (2.5, .4, 10), (3.25, .2, 12), (3.5, .4, 7)]
            for pos, d, iv in pat:
                if pos < ln:
                    track.add(t0 + pos, d, r + iv, vel + (8 if pos == 0 else -6))
        elif style == "808":
            for pos, d in [(0, 1.6), (1.75, 0.6), (2.5, 1.4)]:
                if pos < ln:
                    track.add(t0 + pos, d, r if pos != 2.5 else (r if rng.random() < .6 else r + 12), vel)
        elif style == "tropical":
            for pos, d, iv in [(0, .9, 0), (1.5, .4, 0), (2, .9, 7), (3.5, .4, 12)]:
                if pos < ln:
                    track.add(t0 + pos, d, r + iv, vel - (0 if pos == 0 else 10))
        elif style == "synth16":
            k, i = 0.0, 0
            while k < ln - 1e-9:
                track.add(t0 + k, 0.22, r + (12 if i % 4 == 2 else 0), vel - (0 if i % 2 == 0 else 14))
                k += 0.25
                i += 1
        elif style == "rock8":
            k = 0.0
            while k < ln - 1e-9:
                track.add(t0 + k, 0.45, r, vel + (6 if k % 1 == 0 else 0))
                k += 0.5
        elif style == "sixeight":
            k = 0.0
            while k < ln - 1e-9:
                track.add(t0 + k, 1.0, r, vel)
                track.add(t0 + k + 1.0, 0.45, fifth, vel - 12)
                k += 1.5
        elif style == "drone":
            track.add(t0, ln, r - 12 if r - 12 >= 24 else r, vel - 10)
        else:
            raise ValueError(f"unknown bass style {style}")


# --------------------------------------------------------- melody from text


def play_melody(track: Track, notes: list[tuple[int | None, float]], start: float = 0.0,
                vel: int = 92, transpose: int = 0, legato: float = 0.95, bar_beats: float = 4,
                accent: int = 8):
    t = start
    for pitch, d in notes:
        if pitch is not None:
            on_beat = abs(((t - start) % bar_beats)) < 1e-6
            for p in (pitch if isinstance(pitch, tuple) else (pitch,)):
                track.add(t, d * legato, p + transpose, vel + (accent if on_beat else 0))
        t += d
    return t


# ------------------------------------------------------ generated melodies

RHYTHMS_44 = {
    "sparse": [[(0, 1.5), (1.5, .5), (2, 2)], [(0, 1), (1, 1), (2, 2)], [(.5, 1), (1.5, 1.5), (3, 1)],
               [(0, 3), (3, 1)], [(0, 2), (2.5, 1.5)], [(0, 1.5), (1.5, 2.5)]],
    "medium": [[(0, .5), (.5, .5), (1, 1), (2, .5), (2.5, .5), (3, 1)],
               [(0, 1), (1, .5), (1.5, 1), (2.5, .5), (3, 1)],
               [(0, .75), (.75, .75), (1.5, .5), (2, 1), (3, .5), (3.5, .5)],
               [(0, 1.5), (1.5, .5), (2, .5), (2.5, .5), (3, 1)],
               [(.5, .5), (1, .5), (1.5, 1), (2.5, 1.5)],
               [(0, 1), (1, 1), (2, 1.5), (3.5, .5)]],
    "busy": [[(i * .5, .5) for i in range(8)],
             [(0, .25), (.25, .25), (.5, .5), (1, .5), (1.5, .5), (2, .25), (2.25, .25), (2.5, .5), (3, 1)],
             [(0, .5), (.5, .25), (.75, .75), (1.5, .5), (2, .5), (2.5, .5), (3, .5), (3.5, .5)],
             [(0, .75), (.75, .25), (1, .5), (1.5, .5), (2, .75), (2.75, .25), (3, 1)]],
}
RHYTHMS_3 = {
    "sparse": [[(0, 2), (2, 1)], [(0, 3)], [(0, 1.5), (1.5, .5), (2, 1)]],
    "medium": [[(0, 1), (1, 1), (2, 1)], [(0, 1.5), (1.5, .5), (2, 1)], [(0, .5), (.5, .5), (1, 2)],
               [(0, 1), (1, .5), (1.5, .5), (2, 1)]],
    "busy": [[(i * .5, .5) for i in range(6)], [(0, .5), (.5, .5), (1, 1), (2, .5), (2.5, .5)]],
}


class MelodyGen:
    """Phrase-based melody: 8-bar periods built as A A' B cadence."""

    def __init__(self, key: str, mode: str, low: int, high: int, density: str, rng: random.Random,
                 bar_beats: float = 4):
        self.key, self.mode = key, mode
        self.scale = scale_notes(key, mode, low, high)
        self.low, self.high = low, high
        self.density = density
        self.rng = rng
        self.bar_beats = bar_beats
        self.tonic_pc = pitch_class(key)

    def _rhythms(self):
        table = RHYTHMS_3 if abs(self.bar_beats - 3) < 1e-6 else RHYTHMS_44
        return table[self.density]

    def _step(self, p: int, k: int) -> int:
        if p not in self.scale:
            p = min(self.scale, key=lambda s: abs(s - p))
        i = self.scale.index(p) + k
        i = max(0, min(len(self.scale) - 1, i))
        return self.scale[i]

    def _pick(self, prev: int, chord: Chord, strong: bool, dur: float = 0.5) -> int:
        center = (self.low + self.high) / 2
        if strong:
            cands = [n for n in range(prev - 7, prev + 8)
                     if n % 12 in chord.pcs and self.low <= n <= self.high]
            if not cands:
                return fit_to_chord(prev, chord)
            w = [1.0 / (1 + abs(n - prev)) + 0.15 / (1 + abs(n - center) / 6) for n in cands]
            return self.rng.choices(cands, w)[0]
        k = self.rng.choice([-2, -1, -1, 1, 1, 2, 0])
        if prev > center + 5:
            k = -abs(k) or -1
        elif prev < center - 5:
            k = abs(k) or 1
        p = self._step(prev, k)
        if dur >= 0.5 and self._rubs(p, chord):
            for alt in (k + 1, k - 1, k + 2, k - 2):
                q = self._step(prev, alt)
                if not self._rubs(q, chord):
                    return q
        return p

    @staticmethod
    def _rubs(p: int, chord: Chord) -> bool:
        """True if p is a semitone from a chord tone without being one."""
        pc = p % 12
        return pc not in chord.pcs and any((pc - c) % 12 in (1, 11) for c in chord.pcs)

    def _cell(self, prog: Prog, t0: float, bars: int, start_pitch: int, rhythm=None):
        rhythms = rhythm or [self.rng.choice(self._rhythms()) for _ in range(bars)]
        notes = []
        p = start_pitch
        for b, rh in enumerate(rhythms):
            for pos, d in rh:
                t = t0 + b * self.bar_beats + pos
                ch = chord_at(prog, t)
                strong = pos in (0, self.bar_beats / 2) or d >= 0.75
                p = self._pick(p, ch, strong, d)
                notes.append((t, d, p))
        return notes, rhythms

    def _refit(self, cell, shift_t: float, prog: Prog):
        out = []
        for t, d, p in cell:
            nt = t + shift_t
            ch = chord_at(prog, nt)
            strong = ((nt % self.bar_beats) in (0, self.bar_beats / 2)) or d >= 0.75
            np_ = fit_to_chord(p, ch) if strong else (p if p in self.scale else self._step(p, 0))
            if not strong and d >= 0.5 and self._rubs(np_, ch):
                np_ = fit_to_chord(np_, ch)
            np_ = max(self.low, min(self.high, np_))
            out.append((nt, d, np_))
        return out

    def period(self, prog: Prog, t0: float, bars: int = 8):
        """Return [(t, dur, pitch)] for `bars` bars starting at t0."""
        bb = self.bar_beats
        center = (self.low + self.high) // 2
        start = fit_to_chord(center, chord_at(prog, t0))
        notes = []
        if bars < 4:
            cell, _ = self._cell(prog, t0, bars, start)
            return cell
        half = bars // 2
        cell_len = max(1, half // 2)
        a, rh = self._cell(prog, t0, cell_len, start)
        notes += a
        notes += self._refit(a, cell_len * bb, prog)
        b, _ = self._cell(prog, t0 + 2 * cell_len * bb, cell_len, a[-1][2])
        notes += b
        rest = bars - 3 * cell_len
        # cadence: reuse first rhythm bar(s), end on a long tonic/chord tone
        cad_t = t0 + 3 * cell_len * bb
        if rest > 1:
            c, _ = self._cell(prog, cad_t, rest - 1, b[-1][2], rhythm=rh[: rest - 1] if len(rh) >= rest - 1 else None)
            notes += c
        end_t = t0 + (bars - 1) * bb
        last_ch = chord_at(prog, end_t)
        prev = notes[-1][2] if notes else center
        tonic_opts = [n for n in range(prev - 7, prev + 8) if n % 12 == self.tonic_pc and self.low <= n <= self.high]
        if not tonic_opts or self.tonic_pc not in last_ch.pcs:
            tonic_opts = [n for n in range(prev - 7, prev + 8) if n % 12 in last_ch.pcs and self.low <= n <= self.high] or [prev]
        final = min(tonic_opts, key=lambda n: abs(n - prev))
        notes.append((end_t, bb * 0.9, final))
        return notes


def write_notes(track: Track, notes, vel: int = 90, legato: float = 0.95, transpose: int = 0):
    for t, d, p in notes:
        track.add(t, d * legato, p + transpose, vel + (6 if abs(t % 1) < 1e-6 else -4))
