import mido
import pytest

from songlib import songs_original, songs_pd
from songlib.analyze import clash_ratio
from songlib.arrange import build
from songlib.engine import note_number, parse_chord, parse_melody, parse_progression, voice_chord

ALL = songs_pd.ALL + songs_original.ALL


def test_note_names():
    assert note_number("C4") == 60 and note_number("A4") == 69 and note_number("Bb3") == 58
    assert note_number("E#4") == 65


def test_melody_parser():
    m = parse_melody("C4 D4:2 r/2 E4/4 G3+B3+D4:1")
    assert m == [(60, 1.0), (62, 2.0), (None, 0.5), (64, 0.25), ((55, 59, 62), 1.0)]


def test_chords_and_progressions():
    assert parse_chord("Am7").pcs == [0, 4, 7, 9]
    assert parse_chord("C/E").bass == 4
    prog = parse_progression("C G | Am | %", 4)
    assert [(s, l, c.symbol) for s, l, c in prog] == [(0, 2, "C"), (2, 2, "G"), (4, 4, "Am"), (8, 4, "Am")]


def test_voicing_in_range_and_no_rubs():
    v = voice_chord(parse_chord("Cmaj7"), None, 52, 74)
    assert all(52 <= p <= 74 for p in v)
    assert not any(b - a == 1 for a in v for b in v)


def test_unique_ids_and_titles():
    assert len({s["id"] for s in ALL}) == len(ALL)
    assert len({s["title"] for s in ALL}) == len(ALL)


@pytest.mark.parametrize("spec", ALL, ids=lambda s: s["id"])
def test_song_builds_and_is_musical(spec, tmp_path):
    song = build(spec)
    assert 30 <= song.duration_seconds() <= 240
    assert all(0 <= n.pitch <= 127 for t in song.tracks for n in t.notes)
    assert all(t.notes for t in song.tracks), "no empty tracks"
    assert clash_ratio(song) < 0.15
    path = tmp_path / "x.mid"
    song.save(str(path))
    mf = mido.MidiFile(str(path))
    assert mf.type == 1 and len(mf.tracks) == len(song.tracks) + 1
    names = [m.name for tr in mf.tracks[1:] for m in tr if m.type == "track_name"]
    assert names == [t.name for t in song.tracks]


@pytest.mark.parametrize("spec", songs_pd.ALL, ids=lambda s: s["id"])
def test_public_domain_sources_are_old(spec):
    assert spec["year"] < 1929  # published before 1929 and composer long dead
    assert "Public domain" in spec["licence"]


def test_builds_are_deterministic():
    a, b = build(songs_original.ALL[0]), build(songs_original.ALL[0])
    assert [(n.start, n.pitch) for t in a.tracks for n in t.notes] == \
           [(n.start, n.pitch) for t in b.tracks for n in t.notes]
