import pytest

from garageband_bridge.garageband import BUNDLE_ID, CommandResult, GarageBand, host_app_name


class FakeRunner:
    """Records commands; replies from a list of (predicate, CommandResult)."""

    def __init__(self, replies=None):
        self.calls = []
        self.replies = replies or []

    def __call__(self, cmd):
        self.calls.append(list(cmd))
        for pred, res in self.replies:
            if pred(cmd):
                return res
        return CommandResult(0, "", "")


def never_called(cmd):
    raise AssertionError(f"must not run commands off macOS: {cmd}")


@pytest.fixture
def midi_file(tmp_path):
    p = tmp_path / "song.mid"
    p.write_bytes(b"MThd")
    return p


def mac(runner, installed=True, env=None):
    return GarageBand(runner=runner, platform="darwin", path_exists=lambda p: installed, env=env or {})


def test_off_macos_never_runs_anything(midi_file):
    gb = GarageBand(runner=never_called, platform="linux")
    assert gb.status() == {"macos": False, "installed": False, "app_path": None, "running": None}
    o = gb.open_file(midi_file)
    assert not o.ok and "macOS" in o.message and o.data["path"] == str(midi_file)
    for action in ("activate", "play_stop", "record", "go_to_start"):
        o = gb.transport(action)
        assert not o.ok and "macOS" in o.message
    assert gb.find_app() is None and gb.is_running() is None
    with pytest.raises(RuntimeError):
        gb.osascript("beep")


def test_open_file_on_mac(midi_file):
    r = FakeRunner()
    o = mac(r).open_file(midi_file)
    assert o.ok, o.message
    assert r.calls == [["open", "-a", "GarageBand", str(midi_file)]]


def test_open_file_found_by_spotlight(midi_file):
    r = FakeRunner([(lambda c: c[0] == "mdfind", CommandResult(0, "/Volumes/Apps/GarageBand.app\n"))])
    o = mac(r, installed=False).open_file(midi_file)
    assert o.ok
    assert r.calls[0] == ["mdfind", f"kMDItemCFBundleIdentifier == '{BUNDLE_ID}'"]
    assert r.calls[1] == ["open", "-a", "/Volumes/Apps/GarageBand.app", str(midi_file)]


def test_open_file_not_installed(midi_file):
    r = FakeRunner([(lambda c: c[0] == "mdfind", CommandResult(0, ""))])
    o = mac(r, installed=False).open_file(midi_file)
    assert not o.ok and "isn't installed" in o.message
    assert not any(c[0] == "open" for c in r.calls)


def test_open_file_errors(tmp_path, midi_file):
    gb = mac(FakeRunner())
    assert "not found" in gb.open_file(tmp_path / "nope.mid").message
    txt = tmp_path / "a.txt"
    txt.write_text("x")
    assert "not a .mid" in gb.open_file(txt).message
    r = FakeRunner([(lambda c: c[0] == "open", CommandResult(1, "", "LSOpenURLsWithRole() failed"))])
    o = mac(r).open_file(midi_file)
    assert not o.ok and "LSOpen" in o.message


def test_status_on_mac():
    r = FakeRunner([(lambda c: c[0] == "osascript", CommandResult(0, "true\n"))])
    st = mac(r).status()
    assert st == {"macos": True, "installed": True, "app_path": "/Applications/GarageBand.app", "running": True}
    assert r.calls == [["osascript", "-e", f'application id "{BUNDLE_ID}" is running']]


@pytest.mark.parametrize(
    "action,keys",
    [("play_stop", "key code 49"), ("record", 'keystroke "r"'), ("go_to_start", "key code 36")],
)
def test_transport_keystrokes(action, keys):
    r = FakeRunner()
    o = mac(r).transport(action)
    assert o.ok
    script = r.calls[-1]
    assert script[0] == "osascript"
    assert f'tell application id "{BUNDLE_ID}" to activate' in script
    assert any(keys in part and "System Events" in part for part in script)


def test_transport_activate_and_unknown():
    r = FakeRunner()
    assert mac(r).transport("activate").ok
    assert r.calls[-1] == ["osascript", "-e", f'tell application id "{BUNDLE_ID}" to activate']
    o = mac(r).transport("rewind")
    assert not o.ok and "play_stop" in o.message


@pytest.mark.parametrize(
    "stderr",
    [
        "execution error: System Events got an error: osascript is not allowed assistive access. (-1719)",
        "execution error: System Events got an error: osascript is not allowed to send keystrokes. (-25211)",
    ],
)
def test_transport_accessibility_error(stderr):
    r = FakeRunner([(lambda c: any("System Events" in p for p in c), CommandResult(1, "", stderr))])
    o = mac(r, env={"__CFBundleIdentifier": "com.anthropic.claudefordesktop"}).transport("play_stop")
    assert not o.ok
    assert "Privacy & Security > Accessibility" in o.message
    assert "'Claude'" in o.message
    assert o.data == {"permission": "accessibility", "host_app": "Claude"}


def test_transport_automation_error():
    err = "Not authorized to send Apple events to System Events. (-1743)"
    r = FakeRunner([(lambda c: any("System Events" in p for p in c), CommandResult(1, "", err))])
    o = mac(r, env={"TERM_PROGRAM": "iTerm.app"}).transport("record")
    assert not o.ok and "Automation" in o.message and "'iTerm'" in o.message


def test_host_app_name():
    assert host_app_name({"TERM_PROGRAM": "Apple_Terminal"}) == "Terminal"
    assert "Claude" in host_app_name({})
