"""GarageBand app control through UI scripting (all osascript calls mocked)."""

import anyio
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from garageband_bridge.composer import compose
from garageband_bridge.garageband import CommandResult, GarageBand, as_str
from garageband_bridge.server import build_server


class Runner:
    def __init__(self, fail_on=None, stdout="", side_effect=None):
        self.calls = []
        self.fail_on = fail_on
        self.stdout = stdout
        self.side_effect = side_effect

    def __call__(self, cmd):
        self.calls.append(list(cmd))
        joined = " ".join(cmd)
        if self.side_effect:
            self.side_effect(joined)
        if self.fail_on and self.fail_on in joined:
            return CommandResult(1, "", "execution error: System Events got an error: osascript is not allowed assistive access. (-1719)")
        return CommandResult(0, self.stdout, "")

    def scripts(self):
        return [c[-1] for c in self.calls if c[0] == "osascript"]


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


def mac(runner, ax=lambda prompt: None):
    # ax=None result -> fall back to the osascript check, so tests never ask the real system
    return GarageBand(runner=runner, platform="darwin", path_exists=lambda p: True, env={}, ax_check=ax)


def server_for(runner, sleeps=None):
    FakeOut.instances.clear()
    return build_server(gb=mac(runner), live_backend=FakeOut, sleep=(sleeps.append if sleeps is not None else (lambda s: None)))


def call(server, name, args=None):
    async def go():
        async with create_connected_server_and_client_session(server) as c:
            return await c.call_tool(name, args or {})

    return anyio.run(go)


def txt(res):
    return "\n".join(c.text for c in res.content)


def test_as_str_escapes():
    assert as_str('My "Song" \\ 1') == '"My \\"Song\\" \\\\ 1"'


def test_menu_click_and_list():
    r = Runner(stdout="Clicked Track > New Track.")
    s = server_for(r)
    res = call(s, "garageband_menu", {"menu": "Track", "item": "New Track"})
    assert not res.isError and "Clicked" in txt(res)
    script = r.scripts()[-1]
    assert 'menu bar item "Track"' in script and 'whose name starts with "New Track"' in script
    assert 'tell process "GarageBand"' in script
    call(s, "garageband_menu", {"menu": "File"})
    assert "name of every menu item" in r.scripts()[-1]
    call(s, "garageband_menu", {})
    assert "every menu bar item" in r.scripts()[-1]


def test_menu_quotes_are_escaped():
    r = Runner()
    call(server_for(r), "garageband_menu", {"menu": 'Fi"le', "item": "x"})
    assert 'menu bar item "Fi\\"le"' in r.scripts()[-1]


def test_accessibility_error_is_explained():
    res = call(server_for(Runner(fail_on="System Events")), "garageband_new_project")
    assert res.isError and "Accessibility" in txt(res)


def test_new_project_window_info_press_button():
    r = Runner(stdout="ok")
    s = server_for(r)
    assert not call(s, "garageband_new_project").isError
    assert 'starts with "New"' in r.scripts()[-1] and '"Create"' in r.scripts()[-1]
    assert not call(s, "garageband_window_info").isError
    assert "sheets of w" in r.scripts()[-1]
    assert not call(s, "garageband_press_button", {"name": "Don't Save"}).isError
    assert '"Don\'t Save"' in r.scripts()[-1]


def test_open_project(tmp_path):
    p = tmp_path / "Song.band"
    p.mkdir()
    r = Runner()
    res = call(server_for(r), "garageband_open_project", {"path": str(p)})
    assert not res.isError and r.calls[-1][-1] == str(p)
    res = call(server_for(Runner()), "garageband_open_project", {"path": str(tmp_path / "x.mid")})
    assert res.isError


def test_save_plain_and_save_as(tmp_path):
    r = Runner()
    s = server_for(r)
    assert not call(s, "garageband_save").isError
    assert 'keystroke "s" using {command down}' in r.scripts()[-1]

    def make_band(joined):
        if "Save As" in joined:
            (tmp_path / "My Song.band").mkdir()

    r2 = Runner(side_effect=make_band)
    res = call(server_for(r2), "garageband_save", {"name": "My Song", "folder": str(tmp_path)})
    assert not res.isError, txt(res)
    assert str(tmp_path) in r2.scripts()[-1]
    res = call(server_for(Runner()), "garageband_save", {"name": "Missing", "folder": str(tmp_path)})
    assert res.isError and "didn't confirm" in txt(res)


def test_export_audio_waits_for_file(tmp_path):
    def make_file(joined):
        if "Export Song to Disk" in joined:
            (tmp_path / "Demo.mp3").write_bytes(b"x" * 2048)

    r = Runner(side_effect=make_file)
    res = call(server_for(r), "garageband_export_audio", {"name": "Demo", "folder": str(tmp_path), "format": "mp3"})
    assert not res.isError, txt(res)
    assert res.structuredContent["path"].endswith("Demo.mp3")
    assert '"MP3"' in r.scripts()[-1]
    res = call(server_for(Runner()), "garageband_export_audio", {"name": "Nope", "folder": str(tmp_path), "wait_seconds": 3})
    assert res.isError and "didn't produce" in txt(res)
    res = call(server_for(Runner()), "garageband_export_audio", {"name": "x", "folder": str(tmp_path), "format": "ogg"})
    assert res.isError and "Unknown format" in txt(res)


def test_ui_tools_off_mac():
    def never(cmd):
        raise AssertionError(cmd)

    s = build_server(gb=GarageBand(runner=never, platform="linux"), sleep=lambda x: None)
    for tool in ("garageband_new_project", "garageband_window_info", "garageband_menu"):
        res = call(s, tool)
        assert res.isError and "macOS" in txt(res)


def test_import_midi_records_each_track(tmp_path):
    spec = {"tempo": 120, "tracks": [
        {"name": "Keys", "melody": "C4:1 E4:1 G4:2"},
        {"name": "Bass", "melody": "C2:4"},
        {"name": "Drums", "drums": True, "groove": "rock", "bars": 1},
    ]}
    mid = tmp_path / "song.mid"
    compose(spec).midi.save(str(mid))
    r = Runner()
    sleeps = []
    res = call(server_for(r, sleeps), "import_midi_into_project", {"midi_path": str(mid), "tracks": ["Keys", "Bass"]})
    assert not res.isError, txt(res)
    assert res.structuredContent["imported"] == ["Keys", "Bass"]
    new_tracks = [c for c in r.scripts() if "option down, command down" in c]
    records = [c for c in r.scripts() if 'keystroke "r"' in c]
    assert len(new_tracks) == 2 and len(records) == 2
    played = [o for o in FakeOut.instances if o.sent]
    ons = [[m[1] for m in o.sent if m[0] & 0xF0 == 0x90 and m[2] > 0] for o in played]
    assert ons == [[60, 64, 67], [36]]
    assert pytest.approx(2.1) in sleeps  # one-bar count-in at 120 BPM


def test_import_midi_all_tracks_and_errors(tmp_path):
    mid = tmp_path / "song.mid"
    compose({"tracks": [{"name": "A", "melody": "C4:1"}, {"name": "B", "melody": "D4:1"}]}).midi.save(str(mid))
    res = call(server_for(Runner()), "import_midi_into_project", {"midi_path": str(mid)})
    assert res.structuredContent["imported"] == ["A", "B"]
    res = call(server_for(Runner()), "import_midi_into_project", {"midi_path": str(mid), "tracks": [0]})
    assert res.isError and "has notes" in txt(res)
    res = call(server_for(Runner(fail_on="option down")), "import_midi_into_project", {"midi_path": str(mid)})
    assert res.isError and "Accessibility" in txt(res)


# ------------------------------------------------------------------ setup_permissions


class PermRunner(Runner):
    def __init__(self, ui_enabled="true", automation_ok=True):
        super().__init__()
        self.ui_enabled = ui_enabled
        self.automation_ok = automation_ok

    def __call__(self, cmd):
        self.calls.append(list(cmd))
        joined = " ".join(cmd)
        if "UI elements enabled" in joined:
            return CommandResult(0, self.ui_enabled + "\n", "")
        if ("get name" in joined) and not self.automation_ok:
            return CommandResult(1, "", "Not authorized to send Apple events to System Events. (-1743)")
        return CommandResult(0, "GarageBand\n", "")


def test_setup_permissions_all_good():
    r = PermRunner()
    res = call(server_for(r), "setup_permissions")
    assert not res.isError, txt(res)
    assert "Everything is set up" in txt(res)
    assert all(c["ok"] for c in res.structuredContent["checks"])
    assert not any(c[0] == "open" and "systempreferences" in c[-1] for c in r.calls)


def test_setup_permissions_opens_accessibility_pane():
    r = PermRunner(ui_enabled="false")
    res = call(server_for(r), "setup_permissions")
    assert res.isError and "Accessibility" in txt(res)
    assert ["open", GarageBand.SETTINGS_PANES["accessibility"]] in r.calls


def test_setup_permissions_automation_and_no_ask():
    r = PermRunner(automation_ok=False)
    res = call(server_for(r), "setup_permissions")
    assert res.isError and "Automation" in txt(res)
    assert ["open", GarageBand.SETTINGS_PANES["automation"]] in r.calls
    r2 = PermRunner(automation_ok=False)
    call(server_for(r2), "setup_permissions", {"ask": False})
    assert not any(c[0] == "open" for c in r2.calls)


def test_setup_permissions_missing_iac_opens_audio_midi_setup():
    class NoIAC(FakeOut):
        def get_ports(self):
            return ["USB Keyboard"]

    r = PermRunner()
    s = build_server(gb=mac(r), live_backend=NoIAC, sleep=lambda x: None)
    res = call(s, "setup_permissions")
    assert res.isError and "IAC" in txt(res)
    assert ["open", "-a", "Audio MIDI Setup"] in r.calls


def test_setup_permissions_off_mac():
    def never(cmd):
        raise AssertionError(cmd)

    res = call(build_server(gb=GarageBand(runner=never, platform="linux"), sleep=lambda x: None), "setup_permissions")
    assert res.isError and "only matter on macOS" in txt(res)


def test_native_accessibility_check_is_used_with_prompt():
    asked = []

    def ax(prompt):
        asked.append(prompt)
        return False

    r = PermRunner(ui_enabled="true")
    s = build_server(gb=mac(r, ax=ax), live_backend=FakeOut, sleep=lambda x: None)
    res = call(s, "setup_permissions")
    assert res.isError and asked == [True]
    assert not any("UI elements enabled" in " ".join(c) for c in r.calls)
    asked.clear()
    call(s, "setup_permissions", {"ask": False})
    assert asked == [False]
