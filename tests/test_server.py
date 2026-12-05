"""Every tool is called through the MCP server: in-process via FastMCP and via the SDK's in-memory client."""

import json

import anyio
import mido
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from garageband_bridge import live
from garageband_bridge.garageband import CommandResult, GarageBand
from garageband_bridge.server import build_server, main, safe_stem, unique_path

EXPECTED_TOOLS = {
    "music_theory",
    "create_midi_file",
    "describe_midi_file",
    "open_in_garageband",
    "compose_and_open",
    "list_midi_outputs",
    "play_notes",
    "stop_playback",
    "play_midi_file",
    "garageband_transport",
    "bridge_status",
    "list_garageband_projects",
    "describe_garageband_project",
    "add_part_to_project",
    "list_library",
    "get_library_song",
    "compose_from_library",
    "style_presets",
    "edit_midi_file",
    "garageband_open_project",
    "garageband_new_project",
    "garageband_save",
    "garageband_export_audio",
    "garageband_menu",
    "garageband_window_info",
    "garageband_press_button",
    "import_midi_into_project",
    "setup_permissions",
}


class FakeMidiOut:
    instances = []

    def __init__(self, ports=("IAC Driver Bus 1", "USB Keyboard")):
        self.ports = list(ports)
        self.sent = []
        self.opened = None
        self.closed = False
        FakeMidiOut.instances.append(self)

    def get_ports(self):
        return self.ports

    def open_port(self, i):
        self.opened = i

    def send_message(self, msg):
        self.sent.append(list(msg))

    def close_port(self):
        self.closed = True


def no_rtmidi():
    raise live.LiveMidiError(live.RTMIDI_HELP)


def linux_gb():
    def never(cmd):
        raise AssertionError(cmd)

    return GarageBand(runner=never, platform="linux")


def call(server, name, args=None):
    """Call a tool in-process and return the CallToolResult-equivalent pieces."""
    return anyio.run(_call, server, name, args or {})


async def _call(server, name, args):
    async with create_connected_server_and_client_session(server) as client:
        return await client.call_tool(name, args)


def text(res):
    return "\n".join(c.text for c in res.content)


@pytest.fixture
def server():
    FakeMidiOut.instances.clear()
    return build_server(gb=linux_gb(), live_backend=FakeMidiOut, sleep=lambda s: None)


# ------------------------------------------------------------------------ listing


def test_lists_all_tools_and_prompt(server):
    async def go():
        async with create_connected_server_and_client_session(server) as client:
            tools = await client.list_tools()
            prompts = await client.list_prompts()
            prompt = await client.get_prompt("songwriting_session", {"idea": "lofi"})
            return tools, prompts, prompt

    tools, prompts, prompt = anyio.run(go)
    assert {t.name for t in tools.tools} == EXPECTED_TOOLS
    assert all(t.description for t in tools.tools)
    assert [p.name for p in prompts.prompts] == ["songwriting_session"]
    body = prompt.messages[0].content.text
    for word in ("bridge_status", "music_theory", "compose_and_open", "drag", "lofi"):
        assert word in body


def test_fastmcp_direct_call(server):
    """FastMCP's own in-process call_tool (no client session)."""
    res = anyio.run(server.call_tool, "music_theory", {"notes": ["C4"]})
    assert "C4=60" in str(res)


# ------------------------------------------------------------------------ theory


def test_music_theory(server):
    res = call(server, "music_theory", {"key": "A minor", "progression": "i VI III VII", "notes": ["C4", "Bb2", 69]})
    assert not res.isError
    t = text(res)
    assert "A minor: A4 B4 C5 D5 E5 F5 G5 A5" in t
    assert "VI = F" in t
    data = res.structuredContent
    assert [c["chord"] for c in data["progression"]] == ["Am", "F", "C", "G"]
    assert data["progression"][0]["midi"] == [57, 60, 64]
    assert [n["midi"] for n in data["notes"]] == [60, 46, 69]


def test_music_theory_errors(server):
    res = call(server, "music_theory", {"progression": "I IV V"})
    assert res.isError and "needs a key" in text(res)
    assert "Traceback" not in text(res)
    res = call(server, "music_theory", {"notes": ["H2"]})
    assert res.isError and "not a valid pitch" in text(res)
    assert call(server, "music_theory", {}).isError


# ------------------------------------------------------------------------ files


def test_create_midi_file_and_unique_names(server, demo_spec, _output_dir):
    r1 = call(server, "create_midi_file", {"song": demo_spec})
    assert not r1.isError, text(r1)
    p1 = r1.structuredContent["path"]
    assert p1 == str(_output_dir / "Night Drive.mid")
    assert r1.structuredContent["bars"] == 8
    assert [t["name"] for t in r1.structuredContent["tracks"]] == ["Keys", "Bass", "Lead", "Drums"]
    assert "8 bars" in text(r1)
    r2 = call(server, "create_midi_file", {"song": json.dumps(demo_spec)})  # JSON string accepted too
    r3 = call(server, "create_midi_file", {"song": demo_spec})
    assert r2.structuredContent["path"].endswith("Night Drive-2.mid")
    assert r3.structuredContent["path"].endswith("Night Drive-3.mid")
    r4 = call(server, "create_midi_file", {"song": demo_spec, "filename": "my/idea?.mid"})
    assert r4.structuredContent["path"] == str(_output_dir / "my-idea.mid")
    assert mido.MidiFile(p1).length == pytest.approx(32 * 60 / 92, abs=0.01)
    # never overwritten: first file unchanged
    assert (_output_dir / "Night Drive.mid").read_bytes() == (_output_dir / "Night Drive-3.mid").read_bytes()


def test_create_midi_file_errors(server):
    res = call(server, "create_midi_file", {"song": {"tracks": [{"name": "K", "instrument": "kazoo", "notes": []}]}})
    assert res.isError and "kazoo" in text(res) and "Traceback" not in text(res)
    res = call(server, "create_midi_file", {"song": "{not json"})
    assert res.isError and "valid JSON" in text(res)


def test_unique_path_and_safe_stem(tmp_path):
    assert unique_path(tmp_path, "a") == tmp_path / "a.mid"
    (tmp_path / "a.mid").write_bytes(b"")
    (tmp_path / "a-2.mid").write_bytes(b"")
    assert unique_path(tmp_path, "a") == tmp_path / "a-3.mid"
    assert safe_stem('Night: Drive/2 "final"') == "Night- Drive-2 -final"
    assert safe_stem("...") == "Untitled Sketch"
    assert safe_stem("x.mid") == "x"


def test_describe_midi_file(server, demo_spec):
    path = call(server, "create_midi_file", {"song": demo_spec}).structuredContent["path"]
    res = call(server, "describe_midi_file", {"path": path})
    assert not res.isError, text(res)
    d = res.structuredContent
    assert d["tempo_bpm"] == 92 and d["time_signature"] == [4, 4] and d["key_signature"] == "Am"
    assert d["bars"] == 8 and d["total_notes"] == 204
    assert [t["name"] for t in d["tracks"]] == ["Night Drive", "Keys", "Bass", "Lead", "Drums"]
    assert d["tracks"][4]["drums"] is True
    assert "Keys: 64 notes" in text(res)
    # relative names resolve in the output folder
    assert not call(server, "describe_midi_file", {"path": "Night Drive.mid"}).isError


def test_describe_midi_file_errors(server, tmp_path):
    assert "not found" in text(call(server, "describe_midi_file", {"path": str(tmp_path / "missing.mid")}))
    bad = tmp_path / "bad.mid"
    bad.write_bytes(b"not midi at all")
    res = call(server, "describe_midi_file", {"path": str(bad)})
    assert res.isError and "Couldn't read" in text(res)


# ------------------------------------------------------------------------ GarageBand (off macOS)


def test_open_in_garageband_off_macos(server, demo_spec):
    path = call(server, "create_midi_file", {"song": demo_spec}).structuredContent["path"]
    res = call(server, "open_in_garageband", {"path": path})
    assert res.isError and "macOS" in text(res)


def test_compose_and_open_off_macos(server, demo_spec, _output_dir):
    res = call(server, "compose_and_open", {"song": demo_spec})
    assert not res.isError  # the file was written; opening is reported, not fatal
    assert res.structuredContent["opened"] is False
    assert "macOS" in text(res)
    assert (_output_dir / "Night Drive.mid").exists()


def test_compose_and_open_on_fake_mac(demo_spec, _output_dir):
    calls = []

    def runner(cmd):
        calls.append(list(cmd))
        return CommandResult(0, "", "")

    gb = GarageBand(runner=runner, platform="darwin", path_exists=lambda p: True)
    srv = build_server(gb=gb, live_backend=FakeMidiOut)
    res = call(srv, "compose_and_open", {"song": demo_spec})
    assert not res.isError and res.structuredContent["opened"] is True
    assert calls[-1] == ["open", "-a", "GarageBand", str(_output_dir / "Night Drive.mid")]


def test_garageband_transport_off_macos(server):
    res = call(server, "garageband_transport", {"action": "play_stop"})
    assert res.isError and "macOS" in text(res)
    res = call(server, "garageband_transport", {"action": "dance"})
    assert res.isError and "Unknown action" in text(res)


def test_bridge_status(server, _output_dir):
    res = call(server, "bridge_status")
    assert not res.isError
    d = res.structuredContent
    assert d["macos"] is False and d["garageband_installed"] is False
    assert d["rtmidi"] is True and d["iac_ports"] == ["IAC Driver Bus 1"]
    assert d["output_dir"] == str(_output_dir)


def test_bridge_status_without_rtmidi():
    srv = build_server(gb=linux_gb(), live_backend=no_rtmidi)
    res = call(srv, "bridge_status")
    assert not res.isError
    assert res.structuredContent["rtmidi"] is False
    assert "python-rtmidi" in text(res)


# ------------------------------------------------------------------------ live MIDI (fake backend)


def test_list_midi_outputs(server):
    res = call(server, "list_midi_outputs")
    assert not res.isError
    assert "* IAC Driver Bus 1" in text(res)
    srv = build_server(gb=linux_gb(), live_backend=lambda: FakeMidiOut(ports=["USB Keyboard"]))
    res = call(srv, "list_midi_outputs")
    assert "IAC Driver" in text(res) and "Device is online" in text(res)
    res = call(build_server(gb=linux_gb(), live_backend=no_rtmidi), "list_midi_outputs")
    assert res.isError and "python-rtmidi" in text(res)


def test_play_notes(server):
    notes = [
        {"pitch": "C4", "start": 0, "duration": 1},
        {"pitch": "E4", "start": 0, "duration": 1},
        {"pitch": 67, "start": 1, "duration": 1, "velocity": 70},
    ]
    res = call(server, "play_notes", {"notes": notes, "tempo": 100})
    assert not res.isError, text(res)
    out = FakeMidiOut.instances[-1]
    assert out.opened == 0 and out.closed
    assert out.sent[:2] == [[0x90, 60, 90], [0x90, 64, 90]]
    assert [0x90, 67, 70] in out.sent
    assert out.sent[-1] == [0xBF, 123, 0]  # all-notes-off on every channel at the end
    assert sum(1 for m in out.sent if m[0] & 0xF0 == 0xB0 and m[1] == 123) == 16
    assert res.structuredContent["port"] == "IAC Driver Bus 1"


def test_play_notes_port_selection_and_errors(server):
    res = call(server, "play_notes", {"notes": [{"pitch": "C4", "start": 0, "duration": 1}], "port": "usb"})
    assert not res.isError and res.structuredContent["port"] == "USB Keyboard"
    res = call(server, "play_notes", {"notes": [{"pitch": "C4", "start": 0, "duration": 1}], "port": "nope"})
    assert res.isError and "Available ports" in text(res)
    res = call(server, "play_notes", {"notes": [{"pitch": "C4", "start": 256, "duration": 1}]})
    assert res.isError and "64 bars" in text(res)
    res = call(server, "play_notes", {"notes": [{"pitch": "Z9", "start": 0, "duration": 1}]})
    assert res.isError and "notes[0]" in text(res)


def test_play_notes_sends_all_notes_off_on_error():
    class Exploding(FakeMidiOut):
        def send_message(self, msg):
            if msg[0] & 0xF0 == 0x90 and len(self.sent) >= 1:
                self.sent.append(["boom"])
                raise OSError("device unplugged")
            super().send_message(msg)

    srv = build_server(gb=linux_gb(), live_backend=Exploding, sleep=lambda s: None)
    notes = [{"pitch": "C4", "start": 0, "duration": 2}, {"pitch": "E4", "start": 1, "duration": 1}]
    res = call(srv, "play_notes", {"notes": notes})
    assert res.isError and "device unplugged" in text(res)
    out = FakeMidiOut.instances[-1]
    assert [0x80, 60, 0] in out.sent  # the sounding note was released
    assert sum(1 for m in out.sent if m[:2] == [0xB0 | 15, 123]) == 1
    assert out.closed


def test_play_midi_file(server, demo_spec):
    path = call(server, "create_midi_file", {"song": demo_spec}).structuredContent["path"]
    res = call(server, "play_midi_file", {"path": path})
    assert not res.isError, text(res)
    out = FakeMidiOut.instances[-1]
    assert sum(1 for m in out.sent if m[0] & 0xF0 == 0x90 and m[2] > 0) == 204
    assert out.sent[-1] == [0xBF, 123, 0]


def test_play_midi_file_too_long(server):
    long_song = {"tempo": 200, "tracks": [{"name": "K", "notes": [{"pitch": 60, "start": 300, "duration": 1}]}]}
    path = call(server, "create_midi_file", {"song": long_song}).structuredContent["path"]
    res = call(server, "play_midi_file", {"path": path})
    assert res.isError and "64 bars" in text(res)
    assert FakeMidiOut.instances == []  # refused before opening any port


def test_live_module_does_not_import_rtmidi():
    import subprocess
    import sys

    code = "import sys, garageband_bridge.server, garageband_bridge.live; print('rtmidi' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


# ------------------------------------------------------------------------ CLI


def test_cli_demo(_output_dir, capsys):
    assert main(["demo", "--no-open"]) == 0
    assert (_output_dir / "Night Drive.mid").exists()
    assert "Wrote" in capsys.readouterr().out


def test_stdio_server_starts_and_lists_tools(tmp_path):
    """Spawn the real CLI entry point over stdio (as Claude Desktop/Code would) and list tools."""
    import os
    import sys

    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "garageband_bridge.server"],
        env={**os.environ, "GB_BRIDGE_OUTPUT_DIR": str(tmp_path)},
    )

    async def go():
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                status = await session.call_tool("bridge_status", {})
                return {t.name for t in tools.tools}, status

    names, status = anyio.run(go)
    assert names == EXPECTED_TOOLS
    assert not status.isError


def test_stop_playback_aborts_perform():
    import threading
    from garageband_bridge import live

    class FakeOut:
        def __init__(self):
            self.sent = []
        def get_ports(self):
            return ["IAC Driver Bus 1"]
        def open_port(self, i):
            pass
        def send_message(self, m):
            self.sent.append(m)
        def close_port(self):
            pass

    out = FakeOut()
    events, _ = live.notes_to_events(
        [{"pitch": "C4", "start": i, "duration": 1} for i in range(8)], 300, 0, 4
    )
    threading.Timer(0.15, live.request_stop).start()
    rep = live.perform(events, None, lambda: out)
    assert rep.stopped
    assert rep.notes == 8  # notes in the request
    # far fewer than all 16 note messages were sent, and all-notes-off was sent last
    note_msgs = [m for m in out.sent if (m[0] & 0xF0) in (0x80, 0x90)]
    assert len(note_msgs) < 16
    assert out.sent[-1][0] & 0xF0 == 0xB0


def test_stop_playback_tool(server):
    res = call(server, "stop_playback", {})
    assert not res.isError
