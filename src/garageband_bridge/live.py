"""Live MIDI output to a (virtual) port such as the macOS IAC Driver bus.

``python-rtmidi`` is imported lazily, inside functions, so this module imports
fine on machines without it (and the rest of the bridge keeps working).

Safety rules for everything that plays:

* hard cap of :data:`MAX_BARS` bars per call;
* "all notes off" (and an explicit note_off for every sounding note) is sent at
  the end *and* if anything goes wrong mid-performance.
"""

from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Protocol

from . import theory

MAX_BARS = 64

IAC_HELP = (
    "No IAC bus found. To create one on your Mac: open the app 'Audio MIDI Setup' "
    "(Applications > Utilities), choose Window > Show MIDI Studio, double-click 'IAC Driver', "
    "tick 'Device is online', make sure there is at least one port (e.g. 'Bus 1'), click Apply. "
    "GarageBand listens to all MIDI inputs, so notes sent there play the selected "
    "software-instrument track."
)

RTMIDI_HELP = (
    "Live MIDI needs the 'python-rtmidi' package, which isn't available here. On a Mac it is "
    "installed automatically by 'uv sync'; otherwise run 'uv pip install python-rtmidi'. "
    "Creating .mid files works without it."
)


class LiveMidiError(RuntimeError):
    """Human-readable live-MIDI problem."""


class MidiOut(Protocol):
    """The subset of ``rtmidi.MidiOut`` we use (lets tests inject a fake)."""

    def get_ports(self) -> list[str]: ...
    def open_port(self, index: int) -> Any: ...
    def send_message(self, message: list[int]) -> None: ...
    def close_port(self) -> None: ...


BackendFactory = Callable[[], MidiOut]


def rtmidi_available() -> bool:
    try:
        import rtmidi  # noqa: F401
    except Exception:
        return False
    return True


def default_backend() -> MidiOut:
    try:
        import rtmidi  # lazy on purpose
    except Exception as e:  # ImportError, or a broken native build
        raise LiveMidiError(f"{RTMIDI_HELP} (import error: {e})") from None
    try:
        return rtmidi.MidiOut()
    except Exception as e:
        raise LiveMidiError(f"Couldn't start the MIDI system: {e}") from None


def list_ports(backend: BackendFactory | None = None) -> list[str]:
    out = (backend or default_backend)()
    try:
        return list(out.get_ports())
    finally:
        _safe_close(out)


def iac_ports(ports: Iterable[str]) -> list[str]:
    return [p for p in ports if "iac" in p.lower()]


def choose_port(ports: list[str], wanted: str | None = None) -> int:
    """Index of the port to use: a case-insensitive substring match of ``wanted``,
    otherwise the first port whose name contains "IAC"."""
    if not ports:
        raise LiveMidiError("No MIDI output ports exist. " + IAC_HELP)
    if wanted:
        w = wanted.lower()
        for i, p in enumerate(ports):
            if p.lower() == w:
                return i
        for i, p in enumerate(ports):
            if w in p.lower():
                return i
        raise LiveMidiError(f"No MIDI output port matches '{wanted}'. Available ports: {', '.join(ports)}.")
    for i, p in enumerate(ports):
        if "iac" in p.lower():
            return i
    raise LiveMidiError(f"{IAC_HELP} Ports found: {', '.join(ports)}. Pass port=<name> to use one of those.")


@dataclass(frozen=True)
class TimedMessage:
    seconds: float
    message: tuple[int, ...]


def all_notes_off_messages() -> list[list[int]]:
    msgs = []
    for ch in range(16):
        msgs.append([0xB0 | ch, 64, 0])  # sustain pedal up
        msgs.append([0xB0 | ch, 123, 0])  # all notes off
    return msgs


def _safe_close(out: Any) -> None:
    try:
        out.close_port()
    except Exception:
        pass


@dataclass
class PlayReport:
    port: str
    messages_sent: int
    seconds: float
    notes: int
    stopped: bool = False


# Set by stop_playback(); checked by perform() between events and while waiting.
_STOP = threading.Event()


def request_stop() -> None:
    """Ask any playback in progress to stop (it then sends all-notes-off)."""
    _STOP.set()


def perform(
    events: list[TimedMessage],
    port: str | None = None,
    backend: BackendFactory | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> PlayReport:
    """Send pre-timed messages in real time. Always silences everything afterwards."""
    out = (backend or default_backend)()
    sounding: set[tuple[int, int]] = set()
    sent = 0
    stopped = False
    _STOP.clear()
    try:
        ports = list(out.get_ports())
        idx = choose_port(ports, port)
        out.open_port(idx)
        t0 = clock()
        for ev in sorted(events, key=lambda e: e.seconds):
            # Sleep in short slices so a stop request is noticed quickly.
            wait = ev.seconds - (clock() - t0)
            while wait > 0 and not _STOP.is_set():
                step = min(wait, 0.05)
                sleep(step)
                wait -= step
            if _STOP.is_set():
                stopped = True
                break
            msg = list(ev.message)
            out.send_message(msg)
            sent += 1
            status = msg[0] & 0xF0
            ch = msg[0] & 0x0F
            if status == 0x90 and msg[2] > 0:
                sounding.add((ch, msg[1]))
            elif status == 0x80 or (status == 0x90 and msg[2] == 0):
                sounding.discard((ch, msg[1]))
        notes = sum(1 for e in events if (e.message[0] & 0xF0) == 0x90 and e.message[2] > 0)
        return PlayReport(port=ports[idx], messages_sent=sent, seconds=round(clock() - t0, 3), notes=notes, stopped=stopped)
    finally:
        # Runs on success, on error and on KeyboardInterrupt: never leave stuck notes.
        try:
            for ch, note in sorted(sounding):
                out.send_message([0x80 | ch, note, 0])
            for m in all_notes_off_messages():
                out.send_message(m)
        except Exception:
            pass
        _safe_close(out)


def notes_to_events(
    notes: list[dict[str, Any]],
    tempo: float,
    channel: int = 0,
    beats_per_bar: float = 4.0,
) -> tuple[list[TimedMessage], float]:
    """Turn note objects (same shape as a song track's notes) into timed messages.

    Returns ``(events, bars)``. Raises :class:`LiveMidiError` on invalid input or if
    the material is longer than :data:`MAX_BARS` bars.
    """
    if not 20 <= tempo <= 300:
        raise LiveMidiError("tempo must be between 20 and 300 BPM.")
    if not 0 <= channel <= 15:
        raise LiveMidiError("channel must be 0-15 (9 is drums).")
    if not notes:
        raise LiveMidiError("No notes to play.")
    events: list[TimedMessage] = []
    end_beats = 0.0
    spb = 60.0 / tempo
    for i, n in enumerate(notes):
        if not isinstance(n, dict):
            raise LiveMidiError(f"notes[{i}] must be an object like {{\"pitch\": \"C4\", \"start\": 0, \"duration\": 1}}.")
        unknown = set(n) - {"pitch", "start", "duration", "velocity"}
        if unknown:
            raise LiveMidiError(f"notes[{i}]: unknown field(s) {sorted(unknown)}.")
        try:
            pitch = theory.parse_note(n["pitch"])
            start = float(n.get("start", 0))
            dur = float(n.get("duration", 1))
            vel = int(n.get("velocity", 90))
        except KeyError:
            raise LiveMidiError(f"notes[{i}] needs a 'pitch'.") from None
        except theory.TheoryError as e:
            raise LiveMidiError(f"notes[{i}]: {e}") from None
        except (TypeError, ValueError):
            raise LiveMidiError(f"notes[{i}]: start/duration/velocity must be numbers.") from None
        if start < 0 or dur <= 0 or not math.isfinite(start + dur):
            raise LiveMidiError(f"notes[{i}]: start must be >= 0 and duration > 0 (in beats).")
        if not 1 <= vel <= 127:
            raise LiveMidiError(f"notes[{i}]: velocity must be 1-127.")
        end_beats = max(end_beats, start + dur)
        events.append(TimedMessage(start * spb, (0x90 | channel, pitch, vel)))
        events.append(TimedMessage((start + dur) * spb - 1e-4, (0x80 | channel, pitch, 0)))
    bars = end_beats / beats_per_bar
    if bars > MAX_BARS + 1e-9:
        raise LiveMidiError(f"That is {bars:.1f} bars; live playback is capped at {MAX_BARS} bars per call.")
    # note_offs first when they coincide with note_ons
    events.sort(key=lambda e: (round(e.seconds, 6), 0 if (e.message[0] & 0xF0) == 0x80 else 1))
    return events, bars


def midi_file_to_events(path: str) -> tuple[list[TimedMessage], float, dict[str, Any]]:
    """Read a .mid file into timed channel messages (tempo changes honoured).

    Returns ``(events, bars, info)``; raises :class:`LiveMidiError` if over the cap.
    """
    import mido

    try:
        mf = mido.MidiFile(path)
    except FileNotFoundError:
        raise LiveMidiError(f"File not found: {path}") from None
    except Exception as e:
        raise LiveMidiError(f"Couldn't read '{path}' as a MIDI file: {e}") from None
    if mf.type == 2:
        raise LiveMidiError("MIDI type 2 files (independent sequences) aren't supported.")

    # bar count from ticks and the first time signature
    num, den = 4, 4
    total_ticks = 0
    for tr in mf.tracks:
        t = 0
        for msg in tr:
            t += msg.time
            if msg.type == "time_signature" and t == 0:
                num, den = msg.numerator, msg.denominator
        total_ticks = max(total_ticks, t)
    beats = total_ticks / mf.ticks_per_beat
    bars = beats / (num * 4 / den)
    if bars > MAX_BARS + 1e-9:
        raise LiveMidiError(f"'{path}' is {bars:.1f} bars long; live playback is capped at {MAX_BARS} bars.")

    events: list[TimedMessage] = []
    now = 0.0
    for msg in mf:  # iterating a MidiFile yields messages with time in seconds
        now += msg.time
        if msg.is_meta or msg.type == "sysex":
            continue
        events.append(TimedMessage(now, tuple(msg.bytes())))
    return events, bars, {"length_seconds": round(mf.length, 2), "time_signature": [num, den]}
