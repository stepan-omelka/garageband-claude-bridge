"""Turn song specs (plain dicts) into multi-track Songs."""
from __future__ import annotations

import random

from .engine import (Song, Track, bass_note, humanize, parse_chord, parse_melody,
                     parse_progression, swing, voice_chord)
from .patterns import MelodyGen, bassline, comp, drums, melody_avoider, play_melody, write_notes

DRUM_KITS = {"standard": 0, "room": 8, "power": 16, "electronic": 24, "808": 25, "jazz": 32,
             "brush": 40, "orchestra": 48}


class _Tracks:
    def __init__(self, song: Song):
        self.song = song
        self.by_name: dict[str, Track] = {}

    def get(self, name: str, program: int, drums_: bool = False, **kw) -> Track:
        if name not in self.by_name:
            self.by_name[name] = self.song.track(name, program, channel=9 if drums_ else None, **kw)
        return self.by_name[name]


def _shift_prog(prog, offset):
    return [(st + offset, ln, ch) for st, ln, ch in prog]


def _repeat_prog(text: str, bars: int, bb: float):
    base = parse_progression(text, bb)
    base_len = base[-1][0] + base[-1][1]
    out, t = [], 0.0
    while t < bars * bb - 1e-9:
        for st, ln, ch in base:
            if t + st >= bars * bb - 1e-9:
                break
            out.append((t + st, min(ln, bars * bb - (t + st)), ch))
        t += base_len
    return out


def _finish(song: Song, tr: _Tracks, final_chord: str, at: float, bars: float, layers: dict,
            bb: float):
    """Ring out the final chord on the chord/pad/bass tracks."""
    ch = parse_chord(final_chord)
    dur = bars * bb
    for role, (name, program, *_rest) in layers.items():
        if role.startswith("comp") or role.startswith("pad"):
            t = tr.get(name, program)
            for p in voice_chord(ch, None, 52, 72):
                t.add(at, dur, p, 70)
        elif role.startswith("bass"):
            t = tr.get(name, program)
            t.add(at, dur, bass_note(ch, 33, 50, 40), 85)
        elif role.startswith("drums"):
            t = tr.get(name, program, drums_=True)
            t.add(at, 1.0, 36, 100)
            t.add(at, 2.0, 49 if program != DRUM_KITS["brush"] else 51, 90)


# ---------------------------------------------------------------------------
# Public-domain melody arrangements
# ---------------------------------------------------------------------------

def build_arrangement(spec: dict) -> Song:
    bpb, unit = spec.get("meter", (4, 4))
    song = Song(spec["title"], spec["bpm"], bpb, unit, spec["key"], meta=dict(spec))
    bb = song.bar_beats
    rng = random.Random(spec.get("seed", spec["id"]))
    tr = _Tracks(song)
    melody = parse_melody(spec["melody"])
    pickup = spec.get("pickup", 0.0)
    # anacrusis convention: the last bar is short by the pickup, so the
    # melody (pickup included) always spans a whole number of bars
    mel_len = sum(d for _, d in melody)
    prog = parse_progression(spec["chords"], bb)
    prog_len = prog[-1][0] + prog[-1][1]
    if abs(prog_len - mel_len) > 1e-6:
        raise ValueError(f"{spec['id']}: chords cover {prog_len} beats but melody {mel_len}")

    layer_names = {}
    t = 0.0
    intro = spec.get("intro_bars", 2)
    intro_layers = spec.get("intro_layers") or spec["passes"][0]["layers"]
    if intro:
        iprog = _repeat_prog(spec.get("intro_chords", spec["chords"].split("|")[0]), intro, bb)
        _layers(song, tr, iprog, intro_layers, t, intro, bb, rng, crash=False, fill=False)
        layer_names.update(intro_layers)
        t += intro * bb
    for i, ps in enumerate(spec["passes"]):
        bars = int(round(mel_len / bb))
        layers = ps["layers"]
        layer_names.update(layers)
        avoid = melody_avoider(_abs_melody(melody, t - pickup))
        _layers(song, tr, _shift_prog(prog, t), layers, t, bars, bb, rng,
                crash=i > 0 and "drums" in layers,
                fill=i + 1 < len(spec["passes"]) and "drums" in spec["passes"][i + 1]["layers"],
                avoid=avoid)
        name, program = ps["lead"][:2]
        lead = tr.get(name, program)
        play_melody(lead, melody, start=t - pickup, vel=ps.get("lead_vel", 96),
                    transpose=ps.get("transpose", 0), legato=ps.get("legato", 0.94), bar_beats=bb)
        if ps.get("double"):
            dname, dprog, dtrans = ps["double"]
            play_melody(tr.get(dname, dprog), melody, start=t - pickup, vel=78,
                        transpose=ps.get("transpose", 0) + dtrans, legato=0.94, bar_beats=bb)
        t += bars * bb
        tempo = ps.get("tempo_after")
        if tempo:
            song.tempo_changes.append((t, tempo))
    if spec.get("tempo_ramp"):
        start_bpm, end_bpm = spec["bpm"], spec["tempo_ramp"]
        steps = 32
        for k in range(1, steps + 1):
            song.tempo_changes.append((t * k / steps, start_bpm + (end_bpm - start_bpm) * k / steps))
    final = spec.get("final", prog[-1][2].symbol)
    _finish(song, tr, final, t, spec.get("outro_bars", 1), layer_names, bb)
    _perform(song, spec, rng)
    return song


def _abs_melody(melody, start, transpose=0):
    out, t = [], start
    for p, d in melody:
        if p is not None:
            for q in (p if isinstance(p, tuple) else (p,)):
                out.append((t, d, q + transpose))
        t += d
    return out


def _layers(song, tr, prog, layers, t0, bars, bb, rng, crash=False, fill=False, avoid=None):
    for role, cfg in layers.items():
        name, program, style = cfg[0], cfg[1], cfg[2]
        opts = cfg[3] if len(cfg) > 3 else {}
        if role.startswith("drums"):
            dt = tr.get(name, program, drums_=True, volume=opts.get("volume", 95))
            drums(dt, style, int(round(t0 / bb)), bars, bb, vel_scale=opts.get("vel", 1.0),
                  fill_last=fill and opts.get("fills", True), crash_first=crash, rng=rng)
        elif role.startswith("bass"):
            bassline(tr.get(name, program), prog, style, bar_beats=bb, vel=opts.get("vel", 90),
                     low=opts.get("low", 33), high=opts.get("high", 52), rng=rng)
        elif role.startswith("comp") or role.startswith("pad"):
            comp(tr.get(name, program, volume=opts.get("volume", 100)), prog, style, bar_beats=bb,
                 low=opts.get("low", 52 if role.startswith("comp") else 48),
                 high=opts.get("high", 74 if role.startswith("comp") else 72),
                 vel=opts.get("vel", 76 if role.startswith("comp") else 60), rng=rng,
                 max_notes=opts.get("max_notes", 4), avoid=avoid)
        else:
            raise ValueError(f"unknown layer role {role}")


def _perform(song: Song, spec: dict, rng: random.Random):
    sw = spec.get("swing", 0.0)
    for t in song.tracks:
        if sw:
            swing(t, sw, grid=spec.get("swing_grid", 0.5))
        if spec.get("humanize", True):
            humanize(t, rng, timing=0.01 if t.channel != 9 else 0.006, vel=6)
        t.notes.sort(key=lambda n: (n.start, n.pitch))


# ---------------------------------------------------------------------------
# Original, generated tracks
# ---------------------------------------------------------------------------

def build_original(spec: dict) -> Song:
    bpb, unit = spec.get("meter", (4, 4))
    song = Song(spec["title"], spec["bpm"], bpb, unit, spec["key"] + ("m" if spec["mode"] in ("minor", "dorian", "harmonic_minor", "minor_pentatonic") else ""),
                meta=dict(spec))
    bb = song.bar_beats
    rng = random.Random(spec["seed"])
    tr = _Tracks(song)
    inst = spec["instruments"]
    tonic = spec["key"]
    melodies: dict[tuple, list] = {}
    t = 0.0
    sections = spec["sections"]
    used = {r for sec in sections for r in sec[3]}
    for role, cfg in inst.items():  # create tracks in a tidy order: rhythm section first
        if role in used:
            tr.get(cfg[0], cfg[1], drums_=role.startswith("drums"))
    for si, (sname, pkey, bars, layers) in enumerate(sections):
        prog = _shift_prog(_repeat_prog(spec["progressions"][pkey], bars, bb), t)
        nxt_layers = sections[si + 1][3] if si + 1 < len(sections) else []
        active = {}
        for role in layers:
            if role in ("lead", "lead2"):
                continue
            active[role] = inst[role]
        section_melody = []
        for role in ("lead", "lead2"):
            if role not in layers:
                continue
            name, program, density, low, high = inst[role][:5]
            opts = inst[role][5] if len(inst[role]) > 5 else {}
            key = (role, sname.rstrip("0123456789"), pkey, bars)
            if key not in melodies:
                mrng = random.Random(f"{spec['seed']}-{role}-{key}")
                gen = MelodyGen(tonic, spec["mode"], low, high, density, mrng, bb)
                notes = []
                for k in range(0, bars, 8):
                    seg = min(8, bars - k)
                    notes += gen.period(_shift_prog(prog, -t), k * bb, seg)
                melodies[key] = notes
            notes = [(nt + t, d, p) for nt, d, p in melodies[key]]
            section_melody += notes
            write_notes(tr.get(name, program, volume=opts.get("volume", 100)), notes,
                        vel=opts.get("vel", 92), legato=opts.get("legato", 0.92),
                        transpose=opts.get("transpose", 0))
        _layers(song, tr, prog, active, t, bars, bb, rng,
                crash=any(r.startswith("drums") for r in layers) and si > 0 and sname.startswith(("chorus", "drop", "B")),
                fill=any(r.startswith("drums") for r in nxt_layers) and any(r.startswith("drums") for r in layers),
                avoid=melody_avoider(section_melody) if section_melody else None)
        t += bars * bb
    final_layers = {r: inst[r] for r in sections[-1][3] if r not in ("lead", "lead2")}
    _finish(song, tr, spec.get("final", parse_progression(spec["progressions"][sections[-1][1]], bb)[0][2].symbol),
            t, spec.get("outro_bars", 1), final_layers, bb)
    _perform(song, spec, rng)
    return song


def build_score(spec: dict) -> Song:
    """Literal multi-voice score: spec['voices'] = [(name, program, text, vel), ...]."""
    bpb, unit = spec.get("meter", (4, 4))
    song = Song(spec["title"], spec["bpm"], bpb, unit, spec["key"], meta=dict(spec))
    rng = random.Random(spec.get("seed", spec["id"]))
    tr = _Tracks(song)
    lengths = []
    for name, program, text, vel in spec["voices"]:
        notes = parse_melody(text)
        lengths.append(sum(d for _, d in notes))
        play_melody(tr.get(name, program), notes, start=0.0, vel=vel, legato=spec.get("legato", 0.97),
                    bar_beats=song.bar_beats, accent=4)
    if max(lengths) - min(lengths) > 1e-6:
        raise ValueError(f"{spec['id']}: voices differ in length {lengths}")
    for beat, bpm in spec.get("tempo_changes", []):
        song.tempo_changes.append((beat, bpm))
    _perform(song, spec, rng)
    return song


def build(spec: dict) -> Song:
    if "voices" in spec:
        return build_score(spec)
    return build_arrangement(spec) if "melody" in spec else build_original(spec)
