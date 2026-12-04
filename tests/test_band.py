"""Existing-project support: reading .band metadata and the add_part_to_project workflow (all mocked)."""

import plistlib

import anyio
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from garageband_bridge import band
from garageband_bridge.garageband import CommandResult, GarageBand
from garageband_bridge.server import build_server


def make_band(root, name="My Song", meta=None, layout="Alternatives/000/MetaData.plist"):
    p = root / f"{name}.band"
    (p / "Alternatives" / "000").mkdir(parents=True)
    (p / "Alternatives" / "000" / "ProjectData").write_bytes(b"\x00opaque")
    if meta is not None:
        f = p / layout
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(plistlib.dumps(meta))
    return p


GB_META = {
    "BeatsPerMinute": 96,
    "SongKey": "A",
    "SongGenderKey": "minor",
    "SongSignatureNumerator": 3,
    "SongSignatureDenominator": 4,
    "NumberOfTracks": 5,
    "SampleRate": 44100,
    "AudioFiles": ["Audio Files/Vox#01.wav", "Audio Files/Gtr#02.wav"],
}


def test_read_band_metadata(tmp_path):
    info = band.read_band(make_band(tmp_path, meta=GB_META))
    assert info.tempo == 96
    assert info.key == "A minor"
    assert info.time_signature == [3, 4]
    assert info.track_count == 5
    assert info.sample_rate == 44100
    assert info.audio_files == ["Vox#01.wav", "Gtr#02.wav"]
    assert info.metadata_file == "Alternatives/000/MetaData.plist"
    assert "96 BPM" in info.summary() and "A minor" in info.summary() and "3/4" in info.summary()


def test_read_band_older_layout_and_missing_metadata(tmp_path):
    info = band.read_band(make_band(tmp_path, "Old", {"Tempo": 120}, layout="Output/metadata.plist"))
    assert info.tempo == 120 and info.key is None
    bare = band.read_band(make_band(tmp_path, "Bare"))
    assert bare.tempo is None and bare.metadata_file is None


def test_read_band_rejects_non_projects(tmp_path):
    with pytest.raises(band.BandError):
        band.read_band(tmp_path / "nope.band")
    f = tmp_path / "x.mid"
    f.write_bytes(b"MThd")
    with pytest.raises(band.BandError):
        band.read_band(f)


def test_corrupt_plist_is_skipped(tmp_path):
    p = make_band(tmp_path, "Broken")
    (p / "Alternatives/000/MetaData.plist").write_bytes(b"not a plist")
    assert band.read_band(p).tempo is None


def test_find_bands(tmp_path):
    make_band(tmp_path, "A", GB_META)
    (tmp_path / "sub").mkdir()
    make_band(tmp_path / "sub", "B", {"BeatsPerMinute": 70})
    names = {b.name for b in band.find_bands([str(tmp_path)])}
    assert names == {"A", "B"}
    assert band.find_bands([str(tmp_path / "missing")]) == []


# ---------------------------------------------------------------- server tools


class FakeOut:
    instances = []

    def __init__(self):
        self.sent = []
        FakeOut.instances.append(self)

    def get_ports(self):
        return ["IAC Driver Bus 1"]

    def open_port(self, i):
        pass

    def send_message(self, m):
        self.sent.append(list(m))

    def close_port(self):
        pass


class Runner:
    def __init__(self, fail_on=None):
        self.calls = []
        self.fail_on = fail_on

    def __call__(self, cmd):
        self.calls.append(list(cmd))
        joined = " ".join(cmd)
        if self.fail_on and self.fail_on in joined:
            return CommandResult(1, "", "System Events got an error: osascript is not allowed assistive access. (-1719)")
        return CommandResult(0, "", "")


def call(server, name, args):
    async def go():
        async with create_connected_server_and_client_session(server) as c:
            return await c.call_tool(name, args)

    return anyio.run(go)


def txt(res):
    return "\n".join(c.text for c in res.content)


def mac_server(runner, sleeps):
    gb = GarageBand(runner=runner, platform="darwin", path_exists=lambda p: True, env={})
    FakeOut.instances.clear()
    return build_server(gb=gb, live_backend=FakeOut, sleep=sleeps.append)


NOTES = [{"pitch": "A4", "start": 0, "duration": 1}, {"pitch": "C5", "start": 1, "duration": 1}]


def test_list_and_describe_tools(tmp_path):
    p = make_band(tmp_path, "Demo", GB_META)
    s = mac_server(Runner(), [])
    res = call(s, "list_garageband_projects", {"folder": str(tmp_path)})
    assert not res.isError and "Demo" in txt(res) and "96 BPM" in txt(res)
    res = call(s, "describe_garageband_project", {"path": str(p)})
    assert not res.isError and "A minor" in txt(res)
    res = call(s, "describe_garageband_project", {"path": str(tmp_path / "x.band")})
    assert res.isError and "not found" in txt(res)


def test_add_part_records_into_project(tmp_path):
    p = make_band(tmp_path, "Demo", {"BeatsPerMinute": 120})
    runner, sleeps = Runner(), []
    res = call(mac_server(runner, sleeps), "add_part_to_project", {"project": str(p), "notes": NOTES, "save": True})
    assert not res.isError, txt(res)
    cmds = [" ".join(c) for c in runner.calls]
    order = [
        next(i for i, c in enumerate(cmds) if c.startswith("open -a GarageBand") and c.endswith("Demo.band")),
        next(i for i, c in enumerate(cmds) if "option down, command down" in c),
        next(i for i, c in enumerate(cmds) if "key code 36" in c),
        next(i for i, c in enumerate(cmds) if 'keystroke "r"' in c),
        next(i for i, c in enumerate(cmds) if "key code 49" in c),
        next(i for i, c in enumerate(cmds) if 'keystroke "s" using {command down}' in c),
    ]
    assert order == sorted(order)
    out = FakeOut.instances[-1]
    assert sum(1 for m in out.sent if m[0] & 0xF0 == 0x90 and m[2] > 0) == 2
    # count-in of one 4/4 bar at the project's 120 BPM = 2 s (+0.1) before the notes
    assert pytest.approx(2.1) in sleeps
    assert "Saved" in txt(res) and res.structuredContent["tempo"] == 120


def test_add_part_without_new_track_and_no_count_in(tmp_path):
    p = make_band(tmp_path, "Demo", {"BeatsPerMinute": 90})
    runner, sleeps = Runner(), []
    res = call(mac_server(runner, sleeps), "add_part_to_project",
               {"project": str(p), "notes": NOTES, "new_track": False, "count_in_bars": 0, "tempo": 100})
    assert not res.isError
    assert not any("option down" in " ".join(c) for c in runner.calls)
    assert not any("command down}" in " ".join(c) and 'keystroke "s"' in " ".join(c) for c in runner.calls)
    assert pytest.approx(0.1) in sleeps and res.structuredContent["tempo"] == 100


def test_add_part_reports_missing_accessibility(tmp_path):
    p = make_band(tmp_path, "Demo", {"BeatsPerMinute": 120})
    res = call(mac_server(Runner(fail_on="option down"), []), "add_part_to_project", {"project": str(p), "notes": NOTES})
    assert res.isError and "Accessibility" in txt(res)
    assert all(o.sent == [] for o in FakeOut.instances)  # nothing was played


def test_add_part_checks_midi_before_touching_garageband(tmp_path):
    p = make_band(tmp_path, "Demo", {"BeatsPerMinute": 120})
    runner = Runner()
    s = mac_server(runner, [])
    res = call(s, "add_part_to_project", {"project": str(p), "notes": NOTES, "port": "nonexistent"})
    assert res.isError and "nonexistent" in txt(res)
    assert runner.calls == []


def test_add_part_off_mac(tmp_path):
    p = make_band(tmp_path, "Demo", {"BeatsPerMinute": 120})

    def never(cmd):
        raise AssertionError(cmd)

    FakeOut.instances.clear()
    s = build_server(gb=GarageBand(runner=never, platform="linux"), live_backend=FakeOut, sleep=lambda x: None)
    res = call(s, "add_part_to_project", {"project": str(p), "notes": NOTES})
    assert res.isError and "macOS" in txt(res)
