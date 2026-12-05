"""Talking to GarageBand on macOS through ``open``, ``mdfind`` and ``osascript``.

GarageBand has no scripting dictionary or public API. What works:

* ``open -a GarageBand song.mid`` - GarageBand imports the MIDI file as a new project.
* ``open -a GarageBand project.band`` opens an existing project.
* ``osascript`` can activate the app and, *only with Accessibility permission*, send
  keystrokes (Space = play/stop, R = record, Return = go to start, Option-Command-S =
  new software instrument track, Command-S = save). That is UI scripting: fragile,
  optional, and every failure is reported plainly.

Together with live MIDI over the IAC bus this lets the bridge *add* a part to an
existing project: open it, make a new track, press Record and play the part in.

All commands go through an injectable ``runner`` so tests never execute anything,
and nothing is executed at all when not running on macOS.
"""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence

BUNDLE_ID = "com.apple.garageband10"
DEFAULT_APP_PATH = "/Applications/GarageBand.app"


@dataclass
class CommandResult:
    returncode: int
    stdout: str = ""
    stderr: str = ""


Runner = Callable[[Sequence[str]], CommandResult]


def subprocess_runner(cmd: Sequence[str], timeout: float = 20.0) -> CommandResult:
    try:
        p = subprocess.run(list(cmd), capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as e:
        return CommandResult(127, "", str(e))
    except subprocess.TimeoutExpired:
        return CommandResult(124, "", f"'{cmd[0]}' timed out after {timeout:.0f}s")
    return CommandResult(p.returncode, p.stdout, p.stderr)


@dataclass
class Outcome:
    ok: bool
    message: str
    data: dict[str, Any] = field(default_factory=dict)


NOT_MAC = (
    "This needs macOS with GarageBand; the bridge is running on {os}. "
    "The .mid files still work: copy them to a Mac and drag them into GarageBand."
)

ASSISTIVE_ERRORS = ("-1719", "-25211", "not allowed assistive access", "assistive access")
AUTOMATION_ERRORS = ("-1743", "not authorized to send apple events", "not allowed to send apple events")

TRANSPORT_ACTIONS = {
    "activate": None,
    "play_stop": ("key code 49", "Space (play/stop)"),
    "record": ('keystroke "r"', "R (record)"),
    "go_to_start": ("key code 36", "Return (go to start)"),
}


def host_app_name(env: dict[str, str] | None = None) -> str:
    """Best guess at the app macOS will ask Accessibility permission for."""
    env = dict(os.environ if env is None else env)
    bundle = env.get("__CFBundleIdentifier", "")
    known = {
        "com.anthropic.claudefordesktop": "Claude",
        "com.apple.Terminal": "Terminal",
        "com.googlecode.iterm2": "iTerm",
        "com.microsoft.VSCode": "Visual Studio Code",
        "dev.warp.Warp-Stable": "Warp",
        "com.mitchellh.ghostty": "Ghostty",
    }
    if bundle in known:
        return known[bundle]
    term = env.get("TERM_PROGRAM", "")
    by_term = {"Apple_Terminal": "Terminal", "iTerm.app": "iTerm", "vscode": "Visual Studio Code", "WarpTerminal": "Warp"}
    if term in by_term:
        return by_term[term]
    if bundle:
        return bundle
    return "the app that runs this bridge (Claude for Claude Desktop, or your terminal app for Claude Code)"


def ax_is_trusted(prompt: bool) -> bool | None:
    """AXIsProcessTrustedWithOptions via ctypes (macOS only). None if it can't be called."""
    if sys.platform != "darwin":
        return None
    try:
        import ctypes
        import ctypes.util

        ax = ctypes.cdll.LoadLibrary(ctypes.util.find_library("ApplicationServices"))
        cf = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreFoundation"))
        cf.CFStringCreateWithCString.restype = ctypes.c_void_p
        cf.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
        cf.CFDictionaryCreate.restype = ctypes.c_void_p
        cf.CFDictionaryCreate.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
                                          ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p]
        ax.AXIsProcessTrustedWithOptions.restype = ctypes.c_bool
        ax.AXIsProcessTrustedWithOptions.argtypes = [ctypes.c_void_p]
        key = cf.CFStringCreateWithCString(None, b"AXTrustedCheckOptionPrompt", 0x08000100)
        value = ctypes.c_void_p.in_dll(cf, "kCFBooleanTrue" if prompt else "kCFBooleanFalse")
        keys = (ctypes.c_void_p * 1)(key)
        values = (ctypes.c_void_p * 1)(value.value)
        opts = cf.CFDictionaryCreate(None, keys, values, 1, None, None)
        return bool(ax.AXIsProcessTrustedWithOptions(opts))
    except Exception:
        return None


def as_str(text: str) -> str:
    """Quote ``text`` as an AppleScript string literal."""
    return '"' + str(text).replace("\\", "\\\\").replace('"', '\\"') + '"'


class GarageBand:
    def __init__(
        self,
        runner: Runner | None = None,
        platform: str | None = None,
        path_exists: Callable[[str], bool] | None = None,
        env: dict[str, str] | None = None,
        ax_check: Callable[[bool], bool | None] | None = None,
    ) -> None:
        self.runner = runner or subprocess_runner
        self.platform = platform or sys.platform
        self.path_exists = path_exists or (lambda p: Path(p).exists())
        self.env = env
        self.ax_check = ax_check or ax_is_trusted

    # ------------------------------------------------------------------ basics
    @property
    def is_macos(self) -> bool:
        return self.platform == "darwin"

    def _not_mac(self) -> Outcome:
        return Outcome(False, NOT_MAC.format(os=self.platform), {"macos": False})

    def _run(self, *cmd: str) -> CommandResult:
        if not self.is_macos:  # belt and braces: never run AppleScript off macOS
            raise RuntimeError("refusing to run macOS commands on a non-macOS platform")
        return self.runner(list(cmd))

    def osascript(self, *lines: str) -> CommandResult:
        args: list[str] = ["osascript"]
        for line in lines:
            args += ["-e", line]
        return self._run(*args)

    # ------------------------------------------------------------------ discovery
    def find_app(self) -> str | None:
        if not self.is_macos:
            return None
        if self.path_exists(DEFAULT_APP_PATH):
            return DEFAULT_APP_PATH
        r = self._run("mdfind", f"kMDItemCFBundleIdentifier == '{BUNDLE_ID}'")
        if r.returncode == 0:
            for line in r.stdout.splitlines():
                if line.strip().endswith(".app"):
                    return line.strip()
        return None

    def is_running(self) -> bool | None:
        if not self.is_macos:
            return None
        r = self.osascript(f'application id "{BUNDLE_ID}" is running')
        if r.returncode != 0:
            return None
        return r.stdout.strip().lower() == "true"

    def status(self) -> dict[str, Any]:
        if not self.is_macos:
            return {"macos": False, "installed": False, "app_path": None, "running": None}
        app = self.find_app()
        return {"macos": True, "installed": app is not None, "app_path": app, "running": self.is_running() if app else False}

    # ------------------------------------------------------------------ actions
    def open_file(self, path: str | os.PathLike[str]) -> Outcome:
        p = Path(path).expanduser()
        if not p.exists():
            return Outcome(False, f"File not found: {p}")
        if p.suffix.lower() not in (".mid", ".midi"):
            return Outcome(False, f"'{p.name}' is not a .mid file; GarageBand can only import MIDI files this way.")
        if not self.is_macos:
            o = self._not_mac()
            o.data["path"] = str(p)
            return o
        app = self.find_app()
        if app is None:
            return Outcome(
                False,
                "GarageBand isn't installed (not in /Applications and Spotlight can't find it). "
                "It's free in the Mac App Store. The file is ready at: " + str(p),
                {"path": str(p)},
            )
        target = "GarageBand" if app == DEFAULT_APP_PATH else app
        r = self._run("open", "-a", target, str(p))
        if r.returncode != 0:
            return Outcome(False, f"macOS couldn't open the file in GarageBand: {r.stderr.strip() or r.stdout.strip()}", {"path": str(p)})
        return Outcome(
            True,
            f"Opened '{p.name}' in GarageBand. It imports as a new project with one software-instrument "
            "track per MIDI track (GarageBand may ask you to save the current project first).",
            {"path": str(p), "app_path": app},
        )

    def transport(self, action: str) -> Outcome:
        if action not in TRANSPORT_ACTIONS:
            return Outcome(False, f"Unknown action '{action}'. Use one of: {', '.join(TRANSPORT_ACTIONS)}.")
        if not self.is_macos:
            return self._not_mac()
        if self.find_app() is None:
            return Outcome(False, "GarageBand isn't installed, so there's nothing to control.")
        activate = f'tell application id "{BUNDLE_ID}" to activate'
        if action == "activate":
            r = self.osascript(activate)
            if r.returncode != 0:
                return self._explain_failure(r, "activate GarageBand")
            return Outcome(True, "GarageBand is now in front.")
        keys, label = TRANSPORT_ACTIONS[action]  # type: ignore[misc]
        r = self.osascript(
            activate,
            "delay 0.4",
            f'tell application "System Events" to tell process "GarageBand" to {keys}',
        )
        if r.returncode != 0:
            return self._explain_failure(r, f"press {label}")
        return Outcome(
            True,
            f"Sent {label} to GarageBand. (UI scripting can't confirm what GarageBand did; "
            "check the window.)",
        )

    def open_project(self, path: str | os.PathLike[str]) -> Outcome:
        """Open an existing .band project in GarageBand (it becomes the front document)."""
        p = Path(path).expanduser()
        if not p.exists() or p.suffix.lower() != ".band":
            return Outcome(False, f"Not a GarageBand project: {p}")
        if not self.is_macos:
            return self._not_mac()
        app = self.find_app()
        if app is None:
            return Outcome(False, "GarageBand isn't installed.")
        target = "GarageBand" if app == DEFAULT_APP_PATH else app
        r = self._run("open", "-a", target, str(p))
        if r.returncode != 0:
            return Outcome(False, f"macOS couldn't open the project: {r.stderr.strip() or r.stdout.strip()}")
        return Outcome(True, f"Opened '{p.stem}' in GarageBand.", {"path": str(p)})

    def keystroke(self, keys: str, label: str) -> Outcome:
        """Send one System Events key command to GarageBand (after bringing it to the front)."""
        if not self.is_macos:
            return self._not_mac()
        r = self.osascript(
            f'tell application id "{BUNDLE_ID}" to activate',
            "delay 0.3",
            f'tell application "System Events" to tell process "GarageBand" to {keys}',
        )
        if r.returncode != 0:
            return self._explain_failure(r, f"press {label}")
        return Outcome(True, f"Sent {label}.")

    def new_software_instrument_track(self) -> Outcome:
        # Track > New Software Instrument Track is Option-Command-S in GarageBand 10.
        return self.keystroke('keystroke "s" using {option down, command down}', "Option-Command-S (new software instrument track)")

    def save(self) -> Outcome:
        return self.keystroke('keystroke "s" using {command down}', "Command-S (save)")

    # ------------------------------------------------------------------ UI scripting (menus, dialogs)
    def _ui(self, body: str, what: str, timeout_note: str = "") -> Outcome:
        """Run a System Events script against GarageBand's UI. ``body`` runs inside
        ``tell process "GarageBand"``; whatever it returns is the outcome message."""
        if not self.is_macos:
            return self._not_mac()
        if self.find_app() is None:
            return Outcome(False, "GarageBand isn't installed.")
        script = (
            f'tell application id "{BUNDLE_ID}" to activate\n'
            "delay 0.5\n"
            'tell application "System Events" to tell process "GarageBand"\n'
            "set frontmost to true\n"
            f"{body}\n"
            "end tell"
        )
        r = self._run("osascript", "-e", script)
        if r.returncode != 0:
            o = self._explain_failure(r, what)
            if timeout_note:
                o.message += " " + timeout_note
            return o
        return Outcome(True, r.stdout.strip() or f"Done: {what}.")

    def click_menu(self, menu: str, item: str, submenu_item: str | None = None) -> Outcome:
        """Click a menu item by name. Matches the start of the name, so 'New' finds 'New…'."""
        m = as_str(menu)
        target = f'(first menu item of menu {m} of menu bar item {m} of menu bar 1 whose name starts with {as_str(item)})'
        if submenu_item:
            target = f'(first menu item of menu 1 of {target} whose name starts with {as_str(submenu_item)})'
        path = " > ".join(x for x in (menu, item, submenu_item) if x)
        body = (
            "try\n"
            f"set mi to {target}\n"
            "on error\n"
            f'error "No menu item {path.replace(chr(34), "")} in GarageBand (it may be named differently in this version or language)."\n'
            "end try\n"
            'if not (enabled of mi) then error "The menu item is greyed out right now (is a project open?)."\n'
            "click mi\n"
            f'return "Clicked {path.replace(chr(34), "")}."'
        )
        return self._ui(body, f"click {path}")

    def list_menu(self, menu: str | None = None) -> Outcome:
        if menu is None:
            body = 'set AppleScript\'s text item delimiters to ", "\nreturn (name of every menu bar item of menu bar 1) as text'
        else:
            m = as_str(menu)
            body = (
                'set AppleScript\'s text item delimiters to " | "\n'
                f"set names to name of every menu item of menu {m} of menu bar item {m} of menu bar 1\n"
                "set out to {}\n"
                'repeat with n in names\nif n is not missing value then set end of out to (n as text)\nend repeat\n'
                "return out as text"
            )
        return self._ui(body, "read the menu")

    def window_info(self) -> Outcome:
        """Describe GarageBand's windows, open sheets/dialogs and their buttons."""
        body = (
            'set out to ""\n'
            "repeat with w in windows\n"
            'set out to out & "Window: " & (name of w as text) & linefeed\n'
            "try\n"
            "repeat with sh in sheets of w\n"
            'set out to out & "  Dialog buttons: "\n'
            'repeat with b in buttons of sh\nset out to out & (name of b as text) & ", "\nend repeat\n'
            "set out to out & linefeed\n"
            "end repeat\n"
            "end try\n"
            "end repeat\n"
            'if out is "" then return "GarageBand has no open windows."\n'
            "return out"
        )
        return self._ui(body, "read GarageBand's windows")

    def press_button(self, name: str) -> Outcome:
        """Press a button by name in the front dialog/sheet, or the front window."""
        n = as_str(name)
        body = (
            "try\n"
            f"click (first button of sheet 1 of window 1 whose name is {n})\n"
            "on error\n"
            "try\n"
            f"click (first button of window 1 whose name is {n})\n"
            "on error\n"
            f'error "No button named " & {n} & " in the front GarageBand window or dialog."\n'
            "end try\n"
            "end try\n"
            f'return "Pressed " & {n} & "."'
        )
        return self._ui(body, f"press {name}")

    def new_empty_project(self) -> Outcome:
        """File > New, choose Empty Project, create one Software Instrument track."""
        body = (
            'click (first menu item of menu "File" of menu bar item "File" of menu bar 1 whose name starts with "New")\n'
            "delay 2\n"
            "keystroke return\n"  # 'Choose' with Empty Project (the default selection)
            "delay 2\n"
            "try\n"
            'click (first button of sheet 1 of window 1 whose name is "Create")\n'
            "on error\n"
            "keystroke return\n"
            "end try\n"
            "delay 1\n"
            'return "Created a new empty project (check GarageBand: it should show one Software Instrument track)."'
        )
        return self._ui(body, "create a new project")

    def save_as(self, name: str, folder: str | None = None) -> Outcome:
        folder_steps = ""
        if folder:
            folder_steps = (
                'keystroke "g" using {command down, shift down}\n'
                "delay 0.8\n"
                f"keystroke {as_str(str(Path(folder).expanduser()))}\n"
                "delay 0.3\nkeystroke return\ndelay 0.8\n"
            )
        body = (
            'click (first menu item of menu "File" of menu bar item "File" of menu bar 1 whose name starts with "Save As")\n'
            "delay 1.5\n"
            'keystroke "a" using {command down}\n'
            f"keystroke {as_str(name)}\n"
            "delay 0.3\n"
            + folder_steps
            + "keystroke return\n"
            "delay 2\n"
            f'return "Saved as " & {as_str(name)} & "."'
        )
        return self._ui(body, "save the project")

    def export_audio(self, name: str, folder: str, fmt: str = "AAC") -> Outcome:
        """Share > Export Song to Disk… with the given format, file name and folder."""
        formats = {"aac": "AAC", "mp3": "MP3", "aiff": "AIFF", "wav": "WAVE", "wave": "WAVE"}
        f = formats.get(fmt.lower())
        if f is None:
            return Outcome(False, f"Unknown format '{fmt}'. Use AAC, MP3, AIFF or WAV.")
        body = (
            'click (first menu item of menu "Share" of menu bar item "Share" of menu bar 1 whose name starts with "Export Song to Disk")\n'
            "delay 2\n"
            "try\n"
            f"click (first radio button of sheet 1 of window 1 whose name is {as_str(f)})\n"
            "end try\n"
            "try\n"
            f"set value of text field 1 of sheet 1 of window 1 to {as_str(name)}\n"
            "end try\n"
            'keystroke "g" using {command down, shift down}\n'
            "delay 0.8\n"
            f"keystroke {as_str(str(Path(folder).expanduser()))}\n"
            "delay 0.3\nkeystroke return\ndelay 0.8\n"
            "try\n"
            'click (first button of sheet 1 of window 1 whose name is "Export")\n'
            "on error\n"
            "keystroke return\n"
            "end try\n"
            f'return "Export started ({f})."'
        )
        return self._ui(body, "export the song")

    # ------------------------------------------------------------------ permissions
    SETTINGS_PANES = {
        "accessibility": "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility",
        "automation": "x-apple.systempreferences:com.apple.preference.security?Privacy_Automation",
    }

    def open_settings(self, pane: str) -> bool:
        if not self.is_macos:
            return False
        return self._run("open", self.SETTINGS_PANES[pane]).returncode == 0

    def check_automation(self, target: str) -> tuple[bool, str]:
        """Send a harmless Apple Event to ``target`` ('System Events' or GarageBand). The first
        time, macOS shows its own 'wants to control' prompt; later it answers from the setting."""
        script = (
            'tell application "System Events" to get name of first process'
            if target == "System Events"
            else f'tell application id "{BUNDLE_ID}" to get name'
        )
        r = self._run("osascript", "-e", script)
        if r.returncode == 0:
            return True, f"Allowed to control {target}."
        err = (r.stderr or r.stdout).strip()
        return False, f"Not allowed to control {target} ({err})."

    def check_accessibility(self, prompt: bool = True) -> bool:
        """True if the host app may send keystrokes. With prompt, asks macOS to show its native
        'would like to control this computer' dialog when it isn't allowed yet."""
        if not self.is_macos:
            return False
        trusted = self.ax_check(prompt)
        if trusted is not None:
            return trusted
        r = self._run("osascript", "-e", 'tell application "System Events" to get UI elements enabled')
        return r.returncode == 0 and r.stdout.strip().lower() == "true"

    def _explain_failure(self, r: CommandResult, what: str) -> Outcome:
        err = (r.stderr or r.stdout).strip()
        low = err.lower()
        host = host_app_name(self.env)
        if any(code in low for code in ASSISTIVE_ERRORS):
            return Outcome(
                False,
                f"macOS blocked the keystroke (couldn't {what}): Accessibility permission is missing. "
                f"Open System Settings > Privacy & Security > Accessibility and turn on '{host}' "
                "(click + to add it if it isn't listed), then quit and reopen it and try again. "
                f"Details: {err}",
                {"permission": "accessibility", "host_app": host},
            )
        if any(code in low for code in AUTOMATION_ERRORS):
            return Outcome(
                False,
                f"macOS blocked controlling other apps (couldn't {what}): Automation permission is missing. "
                f"Open System Settings > Privacy & Security > Automation, find '{host}' and allow "
                "'System Events' and 'GarageBand'. Details: " + err,
                {"permission": "automation", "host_app": host},
            )
        return Outcome(False, f"Couldn't {what}: {err or 'osascript failed with exit code ' + str(r.returncode)}")
