"""Compact melody format and the built-in song library."""

import io
import json

import anyio
import mido
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from garageband_bridge import library, theory
from garageband_bridge.composer import SpecError, compose, midi_bytes, parse_melody
from garageband_bridge.garageband import GarageBand
from garageband_bridge.server import build_server

# ------------------------------------------------------------------ melody format


def test_parse_melody_basic_rests_chords_velocity():
    notes = parse_melody("C4:1 r:0.5 E4+G4:1.5 | A4:2:110")
    assert [(n.pitch, n.start, n.duration, n.velocity) for n in notes] == [
        (60, 0, 1, 90),
        (64, 1.5, 1.5, 90),
        (67, 1.5, 1.5, 90),
        (69, 3.0, 2, 110),
    ]


def test_parse_melody_start_and_repeat():
    notes = parse_melody("C4:1 D4:1", start=4, repeat=3)
    assert [n.start for n in notes] == [4, 5, 6, 7, 8, 9]


@pytest.mark.parametrize(
    "bad, fragment",
    [
        ("", "empty"),
        ("C4", "PITCH:BEATS"),
        ("C4:x", "not a number"),
        ("C4:0", "more than 0"),
        ("C4:1:200", "1-127"),
        ("C4:1:loud", "whole number"),
        ("H9:1", "H9"),
    ],
)
def test_parse_melody_errors(bad, fragment):
    with pytest.raises(SpecError) as e:
        parse_melody(bad)
    assert fragment in str(e.value)


def test_melody_track_in_song():
    res = compose({"tempo": 120, "tracks": [{"name": "Lead", "melody": "C5:1 D5:1 E5:2", "melody_repeat": 2}]})
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes(res.midi)))
    ons = [m.note for m in mf.tracks[1] if m.type == "note_on" and m.velocity > 0]
    assert ons == [72, 74, 76, 72, 74, 76]
    assert res.bars == 2


def test_melody_counts_as_content():
    with pytest.raises(SpecError):
        compose({"tracks": [{"name": "Empty"}]})


# ------------------------------------------------------------------ library

SONGS = library.load_all()


def test_library_is_not_empty_and_ids_unique():
    assert len(SONGS) >= 8
    assert len({s.id for s in SONGS}) == len(SONGS)


@pytest.mark.parametrize("song", SONGS, ids=[s.id for s in SONGS])
def test_every_library_song_composes(song):
    assert song.license in library.ALLOWED_LICENSES, "only public-domain or CC0 material"
    assert song.source, "every song says where it comes from"
    assert song.tags
    res = compose(song.spec)
    assert res.bars >= 4
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes(res.midi)))
    assert len(mf.tracks) == len(song.spec["tracks"]) + 1


@pytest.mark.parametrize("song", SONGS, ids=[s.id for s in SONGS])
def test_library_melodies_stay_in_key(song):
    """Melody notes should belong to the song's key (accidentals allowed only where intended)."""
    if not song.spec.get("key"):
        pytest.skip("no key")
    key = theory.parse_key(song.spec["key"])
    scale = set(key.pitch_classes)
    allowed_extra = {"greensleeves": {8, 6}}.get(song.id, set())  # G# and F# (melodic minor)
    for t in song.spec["tracks"]:
        if "melody" in t:
            for n in parse_melody(t["melody"]):
                assert n.pitch % 12 in scale | allowed_extra, f"{song.id}/{t['name']}: {n.pitch}"


def test_find_by_id_title_and_errors():
    assert library.find("ode_to_joy").title == "Ode to Joy"
    assert library.find("Ode to Joy").id == "ode_to_joy"
    assert library.find("ode-to-joy").id == "ode_to_joy"
    with pytest.raises(library.LibraryError) as e:
        library.find("nope")
    assert "ode_to_joy" in str(e.value)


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


def test_list_library_tool(server):
    res = call(server, "list_library", {})
    assert not res.isError and "ode_to_joy" in txt(res) and "public-domain" in txt(res)
    res = call(server, "list_library", {"tag": "original"})
    ids = {s["id"] for s in res.structuredContent["songs"]}
    assert ids and all(library.find(i).license == "CC0-1.0" for i in ids)
    res = call(server, "list_library", {"tag": "zzz"})
    assert not res.isError and res.structuredContent["songs"] == []


def test_get_library_song_tool(server):
    res = call(server, "get_library_song", {"song_id": "greensleeves"})
    assert not res.isError
    assert json.loads(txt(res))["time_signature"] == [3, 4]


def test_compose_from_library_tool(server, _output_dir):
    res = call(server, "compose_from_library", {"song_id": "canon_in_d", "tempo": 80})
    assert not res.isError, txt(res)
    mf = mido.MidiFile(res.structuredContent["path"])
    tempos = [m.tempo for m in mf.tracks[0] if m.type == "set_tempo"]
    assert tempos == [mido.bpm2tempo(80)]
    assert "Pachelbel" in txt(res)
    res = call(server, "compose_from_library", {"song_id": "lofi_study", "open_in_garageband": True})
    assert res.isError and "macOS" in txt(res)  # file written, but this isn't a Mac


def test_cli_library(capsys, _output_dir):
    from garageband_bridge.server import main

    assert main(["library"]) == 0
    assert "ode_to_joy" in capsys.readouterr().out
    assert main(["library", "twinkle_twinkle", "--no-open"]) == 0
    assert "Wrote" in capsys.readouterr().out
    assert list(_output_dir.glob("*.mid"))
    assert main(["library", "nope", "--no-open"]) == 1
