import mido
import pytest

from garageband_bridge.composer import (
    DRUM_CHANNEL,
    TICKS_PER_BEAT,
    SpecError,
    compose,
    midi_bytes,
)


def note_events(track, kinds=("note_on", "note_off")):
    """(abs_tick, type, note, velocity, channel) for note messages; note_on vel 0 counts as off."""
    out, t = [], 0
    for m in track:
        t += m.time
        if m.type in ("note_on", "note_off"):
            kind = "note_off" if m.type == "note_off" or m.velocity == 0 else "note_on"
            if kind in kinds:
                out.append((t, kind, m.note, m.velocity, m.channel))
    return out


def song(*tracks, **kw):
    return {"title": kw.pop("title", "T"), "tempo": kw.pop("tempo", 120), "tracks": list(tracks), **kw}


def roundtrip(result, tmp_path):
    p = tmp_path / "x.mid"
    result.midi.save(str(p))
    return mido.MidiFile(str(p))


def test_deterministic(demo_spec):
    assert midi_bytes(compose(demo_spec).midi) == midi_bytes(compose(demo_spec).midi)


def test_file_structure_and_roundtrip(demo_spec, tmp_path):
    res = compose(demo_spec)
    mf = roundtrip(res, tmp_path)
    assert mf.type == 1
    assert mf.ticks_per_beat == TICKS_PER_BEAT == 480
    assert len(mf.tracks) == 1 + len(demo_spec["tracks"])
    meta = mf.tracks[0]
    assert not any(not m.is_meta for m in meta), "track 0 is a pure meta track"
    tempo = next(m for m in meta if m.type == "set_tempo")
    assert round(mido.tempo2bpm(tempo.tempo)) == 92
    ts = next(m for m in meta if m.type == "time_signature")
    assert (ts.numerator, ts.denominator) == (4, 4)
    assert next(m for m in meta if m.type == "key_signature").key == "Am"
    assert next(m for m in meta if m.type == "track_name").name == "Night Drive"
    names = [next(m.name for m in tr if m.type == "track_name") for tr in mf.tracks[1:]]
    assert names == ["Keys", "Bass", "Lead", "Drums"]
    for tr, summary in zip(mf.tracks[1:], res.tracks):
        pcs = [m for m in tr if m.type == "program_change"]
        assert len(pcs) == 1 and pcs[0].program == summary.program
        # program change at tick 0, before any note
        idx = tr.index(pcs[0])
        assert sum(m.time for m in tr[: idx + 1]) == 0
        ons = note_events(tr, ("note_on",))
        assert len(ons) == summary.note_count
        assert len(note_events(tr, ("note_off",))) == summary.note_count
    total = sum(len(note_events(tr, ("note_on",))) for tr in mf.tracks)
    assert total == sum(t.note_count for t in res.tracks) == 64 + 16 + 12 + 112
    assert res.bars == 8
    assert res.duration_seconds == pytest.approx(32 * 60 / 92)
    # every track ends at the same (full-bar) tick
    ends = {sum(m.time for m in tr) for tr in mf.tracks}
    assert ends == {8 * 4 * 480}


def test_explicit_notes_and_note_names(tmp_path):
    res = compose(song({"name": "Keys", "instrument": "electric_piano", "channel": 3, "notes": [
        {"pitch": "A3", "start": 0, "duration": 1, "velocity": 80},
        {"pitch": 64, "start": 0.5, "duration": 0.25},
    ]}))
    mf = roundtrip(res, tmp_path)
    ev = note_events(mf.tracks[1])
    assert ev == [
        (0, "note_on", 57, 80, 3),
        (240, "note_on", 64, 90, 3),
        (360, "note_off", 64, 0, 3),
        (480, "note_off", 57, 0, 3),
    ]
    assert res.tracks[0].program == 4


def test_note_off_before_note_on_at_same_tick(tmp_path):
    res = compose(song({"name": "P", "notes": [
        {"pitch": "C4", "start": 0, "duration": 1},
        {"pitch": "C4", "start": 1, "duration": 1},
        {"pitch": "E4", "start": 1, "duration": 1},
        {"pitch": "D4", "start": 0, "duration": 1},
    ]}))
    ev = note_events(roundtrip(res, tmp_path).tracks[1])
    at_480 = [e for e in ev if e[0] == 480]
    kinds = [e[1] for e in at_480]
    assert kinds == ["note_off", "note_off", "note_on", "note_on"]


def test_overlapping_same_pitch_is_truncated(tmp_path):
    res = compose(song({"name": "P", "notes": [
        {"pitch": "C4", "start": 0, "duration": 4},
        {"pitch": "C4", "start": 1, "duration": 1},
    ]}))
    ev = note_events(roundtrip(res, tmp_path).tracks[1])
    assert ev == [(0, "note_on", 60, 90, 0), (480, "note_off", 60, 0, 0), (480, "note_on", 60, 90, 0), (960, "note_off", 60, 0, 0)]


def test_drum_pattern(tmp_path):
    res = compose(song({"name": "Drums", "drums": True, "bars": 2, "pattern": {
        "kick": "x...x...x...x...",
        "snare": "....X.......X...",
        "hihat": "x.x.x.x.x.x.x.x.",
        "open_hat": "...............x",
    }}))
    tr = roundtrip(res, tmp_path).tracks[1]
    ons = note_events(tr, ("note_on",))
    assert {e[4] for e in ons} == {DRUM_CHANNEL} == {9}
    kicks = [e[0] for e in ons if e[2] == 36]
    assert kicks == [i * 480 for i in range(8)]
    snares = [(e[0], e[3]) for e in ons if e[2] == 38]
    assert snares == [(480, 120), (1440, 120), (2400, 120), (3360, 120)]  # X = accent
    hats = [e for e in ons if e[2] == 42]
    assert len(hats) == 16 and hats[1][0] == 240 and hats[0][3] == 90
    assert [e[0] for e in ons if e[2] == 46] == [15 * 120, 31 * 120]
    assert res.bars == 2
    # each hit lasts one 16th step
    offs = note_events(tr, ("note_off",))
    assert offs[0][0] == 120


def test_drum_pattern_fills_song_and_names_as_notes(tmp_path):
    res = compose(song(
        {"name": "Keys", "chords": {"progression": "C G", "bars_per_chord": 2}},
        {"name": "Drums", "drums": True, "pattern": {"kick": "x... x... x... x..."},
         "notes": [{"pitch": "crash", "start": 0, "duration": 1}]},
    ))
    assert res.bars == 4
    tr = roundtrip(res, tmp_path).tracks[2]
    ons = note_events(tr, ("note_on",))
    assert sum(1 for e in ons if e[2] == 36) == 16
    assert sum(1 for e in ons if e[2] == 49) == 1


def test_drum_pattern_three_four(tmp_path):
    res = compose(song({"name": "D", "drums": True, "bars": 2, "pattern": {"kick": "x...........", "hihat": "x.x.x.x.x.x."}},
                       time_signature=[3, 4]))
    ons = note_events(roundtrip(res, tmp_path).tracks[1], ("note_on",))
    assert [e[0] for e in ons if e[2] == 36] == [0, 3 * 480]
    assert res.bars == 2


def test_chords_helper(tmp_path):
    res = compose(song({"name": "Keys", "chords": {"progression": "i VI III VII", "rhythm": "whole"}}, key="A minor"))
    ons = note_events(roundtrip(res, tmp_path).tracks[1], ("note_on",))
    by_tick = {}
    for t, _k, n, _v, _c in ons:
        by_tick.setdefault(t, []).append(n)
    assert by_tick == {0: [57, 60, 64], 1920: [53, 57, 60], 3840: [48, 52, 55], 5760: [55, 59, 62]}
    assert res.bars == 4


def test_chords_seventh_half_and_arpeggio(tmp_path):
    res = compose(song(
        {"name": "Keys", "chords": {"progression": "Am F", "voicing": "seventh", "rhythm": "half"}},
        {"name": "Arp", "chords": {"progression": "Am", "rhythm": "arpeggio", "octave": 4}},
        key="A minor",
    ))
    mf = roundtrip(res, tmp_path)
    keys = note_events(mf.tracks[1], ("note_on",))
    assert len(keys) == 2 * 2 * 4  # 2 chords x 2 half-note hits x 4 notes
    assert sorted(n for t, _, n, _, _ in keys if t == 0) == [57, 60, 64, 67]  # Am7
    arp = note_events(mf.tracks[2], ("note_on",))
    assert [n for _, _, n, _, _ in arp] == [69, 72, 76, 69, 72, 76, 69, 72]
    assert [t for t, *_ in arp] == [i * 240 for i in range(8)]


def test_chords_repeat_and_bars_per_chord():
    res = compose(song({"name": "K", "chords": {"progression": "C G", "bars_per_chord": 2, "repeat": 2}}))
    assert res.bars == 8


@pytest.mark.parametrize(
    "style,expected",
    [
        ("root", [(0, 45), (1920, 41)]),
        ("root_fifth", [(0, 45), (960, 52), (1920, 41), (2880, 48)]),
        ("walking", [(0, 45), (480, 48), (960, 52), (1440, 42), (1920, 41), (2400, 45), (2880, 48), (3360, 44)]),
    ],
)
def test_bassline(style, expected, tmp_path):
    res = compose(song(
        {"name": "Keys", "chords": {"progression": "Am F"}},
        {"name": "Bass", "bassline": {"follow_chords_of": "Keys", "style": style}},
        key="A minor",
    ))
    ons = note_events(roundtrip(res, tmp_path).tracks[2], ("note_on",))
    assert [(t, n) for t, _, n, _, _ in ons] == expected
    assert res.tracks[1].instrument == "bass" and res.tracks[1].program == 33


def test_channels_auto_assigned_skip_drums():
    tracks = [{"name": f"T{i}", "notes": [{"pitch": 60, "start": 0, "duration": 1}]} for i in range(11)]
    tracks.insert(0, {"name": "D", "drums": True, "pattern": {"kick": "x"}})
    res = compose(song(*tracks))
    chans = [t.channel for t in res.tracks]
    assert chans[0] == 9
    assert chans[1:] == [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11]


@pytest.mark.parametrize(
    "spec,match",
    [
        (song({"name": "K", "instrument": "kazoo", "notes": [{"pitch": 60, "start": 0, "duration": 1}]}), "Unknown instrument 'kazoo'.*piano"),
        (song({"name": "K", "notes": [{"pitch": "H4", "start": 0, "duration": 1}]}), "notes\\[0\\].*not a valid pitch"),
        (song({"name": "K", "notes": [{"pitch": 60, "start": 0, "duration": 0}]}), "duration"),
        (song({"name": "K", "notes": [{"pitch": 60, "start": 0, "duration": 1, "vel": 3}]}), "unknown field"),
        (song({"name": "D", "drums": True, "pattern": {"cowbel": "x..."}}), "Unknown drum 'cowbel'"),
        (song({"name": "D", "drums": True, "pattern": {"kick": "x..o"}}), "invalid characters"),
        (song({"name": "K", "pattern": {"kick": "x"}}), "only for drum tracks"),
        (song({"name": "K", "channel": 9, "notes": [{"pitch": 60, "start": 0, "duration": 1}]}), "drum channel"),
        (song({"name": "K"}), "empty"),
        (song({"name": "K", "chords": {"progression": "I IV"}}), "needs a key"),
        (song({"name": "B", "bassline": {"follow_chords_of": "Nope"}}), "not a track name"),
        ({"tracks": []}, "tracks"),
        (song({"name": "A", "notes": [{"pitch": 60, "start": 0, "duration": 1}]},
              {"name": "A", "notes": [{"pitch": 60, "start": 0, "duration": 1}]}), "unique"),
        (song({"name": "K", "notes": [{"pitch": 60, "start": 0, "duration": 1}]}, time_signature=[4, 3]), "denominator"),
        (song({"name": "K", "notes": [{"pitch": 60, "start": 0, "duration": 1}]}, key="Q major"), "key"),
        ("not a dict", "JSON object"),
    ],
)
def test_validation_errors(spec, match):
    with pytest.raises(SpecError, match=match):
        compose(spec)
