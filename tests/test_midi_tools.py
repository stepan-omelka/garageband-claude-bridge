"""Editing existing MIDI files, style presets and the 'groove' field."""

import anyio
import mido
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from garageband_bridge import styles, theory
from garageband_bridge.composer import SpecError, compose
from garageband_bridge.garageband import GarageBand
from garageband_bridge.midi_tools import MidiEditError, edit_midi
from garageband_bridge.server import build_server


def song():
    return compose({
        "tempo": 100,
        "tracks": [
            {"name": "Lead", "melody": "C4:1 E4:1 G4:2"},
            {"name": "Drums", "drums": True, "groove": "rock", "bars": 1},
        ],
    }).midi


def notes(mf, track):
    tick, out, on = 0, [], {}
    for m in mf.tracks[track]:
        tick += m.time
        if m.type == "note_on" and m.velocity > 0:
            on[(m.channel, m.note)] = (tick, m.velocity)
        elif m.type in ("note_off", "note_on") and (m.channel, m.note) in on:
            s, v = on.pop((m.channel, m.note))
            out.append((m.note, s, tick - s, v))
    return sorted(out, key=lambda n: (n[1], n[0]))


def test_transpose_leaves_drums_alone():
    mf = song()
    out, rep = edit_midi(mf, transpose=5)
    assert [n[0] for n in notes(out, 1)] == [65, 69, 72]
    assert notes(out, 2) == notes(mf, 2)
    assert rep.notes_changed == 3


def test_transpose_out_of_range_drops_notes():
    out, rep = edit_midi(song(), transpose=48, tracks=["Lead"])
    assert rep.notes_dropped == 0
    out, rep = edit_midi(out, transpose=13, tracks=["Lead"])
    assert rep.notes_dropped == 1  # G4 + 61 = 128 > 127
    assert [n[0] for n in notes(out, 1)] == [121, 125]


def test_tempo_replaces_tempo_events():
    out, _ = edit_midi(song(), tempo=140)
    tempos = [m.tempo for tr in out.tracks for m in tr if m.type == "set_tempo"]
    assert tempos == [mido.bpm2tempo(140)]


def test_tempo_added_when_missing():
    mf = mido.MidiFile()
    tr = mido.MidiTrack([mido.Message("note_on", note=60, velocity=80), mido.Message("note_off", note=60, time=480)])
    mf.tracks.append(tr)
    out, _ = edit_midi(mf, tempo=90)
    assert out.tracks[0][0].type == "set_tempo"


def sloppy():
    mf = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack()
    tr.append(mido.MetaMessage("track_name", name="Keys"))
    t = 0
    for start in (0, 470, 1000, 1430):
        tr.append(mido.Message("note_on", note=60, velocity=80, time=start - t))
        tr.append(mido.Message("note_off", note=60, time=200))
        t = start + 200
    mf.tracks.append(tr)
    return mf


def test_quantize_full_and_partial():
    out, _ = edit_midi(sloppy(), quantize=0.5)
    assert [n[1] for n in notes(out, 0)] == [0, 480, 960, 1440]
    assert all(n[2] == 200 for n in notes(out, 0))  # lengths kept
    out, _ = edit_midi(sloppy(), quantize=0.5, quantize_strength=0.5)
    assert [n[1] for n in notes(out, 0)] == [0, 475, 980, 1435]


def test_humanize_is_seeded_and_bounded():
    a, _ = edit_midi(song(), humanize_ms=20, humanize_velocity=10, seed=1)
    b, _ = edit_midi(song(), humanize_ms=20, humanize_velocity=10, seed=1)
    c, _ = edit_midi(song(), humanize_ms=20, humanize_velocity=10, seed=2)
    assert notes(a, 1) == notes(b, 1) != notes(c, 1)
    orig = notes(song(), 1)
    max_ticks = 20 * 480 / (mido.bpm2tempo(100) / 1000) + 1
    for (p, s, d, v), (_, s0, _, v0) in zip(notes(a, 1), orig):
        assert abs(s - s0) <= max_ticks and abs(v - v0) <= 10 and 1 <= v <= 127


def test_velocity_scale_clamps():
    out, _ = edit_midi(song(), velocity_scale=4, tracks=[1])
    assert {n[3] for n in notes(out, 1)} == {127}


def test_other_messages_survive():
    out, _ = edit_midi(song(), transpose=2)
    names = [m.name for tr in out.tracks for m in tr if m.type == "track_name"]
    assert "Lead" in names and "Drums" in names
    assert any(m.type == "program_change" for m in out.tracks[1])


@pytest.mark.parametrize("kwargs, msg", [
    ({"transpose": 99}, "transpose"), ({"tempo": 5}, "tempo"), ({"quantize": 8}, "quantize"),
    ({"quantize": 0.5, "quantize_strength": 2}, "strength"), ({"humanize_ms": 500}, "humanize_ms"),
    ({"humanize_velocity": 90}, "humanize_velocity"), ({"velocity_scale": 0}, "velocity_scale"),
    ({"tracks": [9]}, "doesn't exist"), ({"tracks": ["Nope"]}, "No track named"),
])
def test_edit_errors(kwargs, msg):
    with pytest.raises(MidiEditError) as e:
        edit_midi(song(), **kwargs)
    assert msg in str(e.value)


# ------------------------------------------------------------------ styles


@pytest.mark.parametrize("g", list(styles.GROOVES.values()), ids=list(styles.GROOVES))
def test_every_groove_fills_whole_bars(g):
    num, den = g.time_signature
    steps = int(num * 4 / den * g.steps_per_beat)
    assert all(len(p) == steps for p in g.pattern.values())
    res = compose({"time_signature": list(g.time_signature), "tracks": [{"name": "D", "drums": True, "groove": g.name, "bars": 2}]})
    assert res.bars == 2


@pytest.mark.parametrize("mood", list(styles.PROGRESSIONS))
def test_every_progression_parses_in_major_and_minor(mood):
    for prog, _ in styles.suggest(mood):
        for key in ("C major", "A minor", "F# major"):
            assert theory.parse_progression(prog, theory.parse_key(key))


def test_groove_errors():
    with pytest.raises(SpecError, match="Unknown groove"):
        compose({"tracks": [{"name": "D", "drums": True, "groove": "polka"}]})
    with pytest.raises(SpecError, match="either 'groove' or 'pattern'"):
        compose({"tracks": [{"name": "D", "drums": True, "groove": "rock", "pattern": {"kick": "x..."}}]})
    with pytest.raises(SpecError, match="only for drum tracks"):
        compose({"tracks": [{"name": "K", "groove": "rock", "melody": "C4:1"}]})
    with pytest.raises(KeyError):
        styles.suggest("grumpy")


# ------------------------------------------------------------------ tools


def call(server, name, args):
    async def go():
        async with create_connected_server_and_client_session(server) as c:
            return await c.call_tool(name, args)

    return anyio.run(go)


def txt(res):
    return "\n".join(c.text for c in res.content)


@pytest.fixture
def server():
    def never(cmd):
        raise AssertionError(cmd)

    return build_server(gb=GarageBand(runner=never, platform="linux"), sleep=lambda s: None)


def test_style_presets_tool(server):
    res = call(server, "style_presets", {})
    assert not res.isError and "lofi" in txt(res) and "happy" in txt(res)
    res = call(server, "style_presets", {"mood": "sad"})
    assert "vi IV I V" in txt(res)
    res = call(server, "style_presets", {"mood": "grumpy"})
    assert res.isError and "Moods" in txt(res)


def test_edit_midi_file_tool(server, _output_dir, tmp_path):
    src = tmp_path / "in.mid"
    song().save(str(src))
    res = call(server, "edit_midi_file", {"path": str(src), "transpose": -12, "tempo": 80})
    assert not res.isError, txt(res)
    assert res.structuredContent["tempo_bpm"] == 80
    assert "transposed -12" in txt(res) and src.exists()
    res = call(server, "edit_midi_file", {"path": str(src)})
    assert res.isError and "Nothing to do" in txt(res)
    bad = tmp_path / "bad.mid"
    bad.write_bytes(b"nope")
    res = call(server, "edit_midi_file", {"path": str(bad), "transpose": 1})
    assert res.isError and "Couldn't read" in txt(res)
