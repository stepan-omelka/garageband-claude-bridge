"""MCP server: a thin layer of tools over theory / composer / live / garageband.

Run ``garageband-bridge`` for the stdio server, or ``garageband-bridge demo`` to
write the example song to a .mid file (and open it in GarageBand on a Mac).
"""

from __future__ import annotations

import argparse
import io
import tempfile
import json
import logging
import os
import platform
import re
import sys
import time
from pathlib import Path
from typing import Any, Callable

import anyio
import mido
from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent

from . import __version__, band, library, live, midi_tools, styles, theory
from .composer import DRUM_MAP, INSTRUMENTS, SpecError, compose, midi_bytes
from .garageband import TRANSPORT_ACTIONS, GarageBand, host_app_name

log = logging.getLogger("garageband_bridge")

DEFAULT_OUTPUT_DIR = "~/Music/Claude Sketches"
OUTPUT_ENV = "GB_BRIDGE_OUTPUT_DIR"


class BridgeError(Exception):
    """Errors whose message is shown to the user as-is."""


# ----------------------------------------------------------------------------- helpers


def output_dir() -> Path:
    return Path(os.environ.get(OUTPUT_ENV) or DEFAULT_OUTPUT_DIR).expanduser()


_UNSAFE = re.compile(r'[\\/:*?"<>|\x00-\x1f]+')


def safe_stem(name: str) -> str:
    if name.lower().endswith((".mid", ".midi")):
        name = name.rsplit(".", 1)[0]
    stem = _UNSAFE.sub("-", name).strip(" .-")
    stem = re.sub(r"\s+", " ", stem)
    return stem[:100] or "Untitled Sketch"


def unique_path(directory: Path, stem: str, suffix: str = ".mid") -> Path:
    """``dir/stem.mid``, or ``stem-2.mid``, ``stem-3.mid``... if taken."""
    candidate = directory / f"{stem}{suffix}"
    n = 2
    while candidate.exists():
        candidate = directory / f"{stem}-{n}{suffix}"
        n += 1
    return candidate


def write_new_file(directory: Path, stem: str, data: bytes) -> Path:
    """Write ``data`` to a fresh file; never overwrites (exclusive create, retries on races)."""
    directory.mkdir(parents=True, exist_ok=True)
    for _ in range(1000):
        path = unique_path(directory, stem)
        try:
            with open(path, "xb") as f:
                f.write(data)
            return path
        except FileExistsError:
            continue
    raise BridgeError(f"Couldn't find a free file name for '{stem}' in {directory}.")


def ok(text: str, data: dict[str, Any] | None = None) -> CallToolResult:
    return CallToolResult(content=[TextContent(type="text", text=text)], structuredContent=data, isError=False)


def fail(text: str, data: dict[str, Any] | None = None) -> CallToolResult:
    return CallToolResult(content=[TextContent(type="text", text=text)], structuredContent=data, isError=True)


def guarded(fn: Callable[[], CallToolResult]) -> CallToolResult:
    """Run a tool body, turning every exception into a readable error (never a traceback)."""
    try:
        return fn()
    except (BridgeError, SpecError, theory.TheoryError, live.LiveMidiError, band.BandError, library.LibraryError, midi_tools.MidiEditError) as e:
        return fail(str(e))
    except Exception as e:  # pragma: no cover - last resort
        log.exception("unexpected error")
        return fail(f"Unexpected error ({type(e).__name__}): {e}")


def load_song(song: dict[str, Any] | str) -> dict[str, Any]:
    if isinstance(song, str):
        try:
            song = json.loads(song)
        except json.JSONDecodeError as e:
            raise BridgeError(f"The song spec isn't valid JSON: {e}") from None
    if not isinstance(song, dict):
        raise BridgeError("The song spec must be a JSON object with a 'tracks' list.")
    return song


def resolve_midi_path(path: str) -> Path:
    p = Path(path).expanduser()
    if not p.exists() and not p.is_absolute():
        alt = output_dir() / p
        if alt.exists():
            p = alt
    if not p.exists():
        raise BridgeError(f"File not found: {p}. (Relative names are also looked up in {output_dir()}.)")
    if p.is_dir():
        raise BridgeError(f"{p} is a folder, not a .mid file.")
    return p.resolve()


def describe_midi(path: Path) -> tuple[str, dict[str, Any]]:
    try:
        mf = mido.MidiFile(str(path))
    except Exception as e:
        raise BridgeError(f"Couldn't read '{path.name}' as a standard MIDI file: {e}") from None
    tempos: list[float] = []
    time_sigs: list[list[int]] = []
    keys: list[str] = []
    tracks = []
    max_tick = 0
    for i, tr in enumerate(mf.tracks):
        tick = 0
        name = None
        notes = 0
        pitches: list[int] = []
        channels: set[int] = set()
        programs: set[int] = set()
        for msg in tr:
            tick += msg.time
            if msg.type == "track_name" and name is None:
                name = msg.name
            elif msg.type == "set_tempo":
                tempos.append(round(mido.tempo2bpm(msg.tempo), 2))
            elif msg.type == "time_signature":
                time_sigs.append([msg.numerator, msg.denominator])
            elif msg.type == "key_signature":
                keys.append(msg.key)
            elif msg.type == "note_on" and msg.velocity > 0:
                notes += 1
                pitches.append(msg.note)
                channels.add(msg.channel)
            elif msg.type == "program_change":
                programs.add(msg.program)
        max_tick = max(max_tick, tick)
        tracks.append(
            {
                "index": i,
                "name": name or f"Track {i}",
                "notes": notes,
                "channels": sorted(channels),
                "programs": sorted(programs),
                "drums": 9 in channels,
                "lowest": theory.midi_to_name(min(pitches)) if pitches else None,
                "highest": theory.midi_to_name(max(pitches)) if pitches else None,
            }
        )
    num, den = time_sigs[0] if time_sigs else [4, 4]
    beats = max_tick / mf.ticks_per_beat
    bars = beats / (num * 4 / den)
    data = {
        "path": str(path),
        "type": mf.type,
        "ticks_per_beat": mf.ticks_per_beat,
        "tempo_bpm": tempos[0] if tempos else 120.0,
        "tempo_changes": len(tempos),
        "time_signature": [num, den],
        "key_signature": keys[0] if keys else None,
        "length_seconds": round(mf.length, 2) if mf.type != 2 else None,
        "beats": round(beats, 3),
        "bars": round(bars, 2),
        "total_notes": sum(t["notes"] for t in tracks),
        "tracks": tracks,
    }
    lines = [
        f"{path.name}: MIDI type {mf.type}, {data['tempo_bpm']:g} BPM"
        + (f" ({len(tempos)} tempo changes)" if len(tempos) > 1 else "")
        + f", {num}/{den}"
        + (f", key {data['key_signature']}" if data["key_signature"] else "")
        + f", {data['bars']:g} bars, {data['length_seconds']}s, {data['total_notes']} notes",
    ]
    for t in tracks:
        if t["notes"]:
            rng = f"{t['lowest']}-{t['highest']}"
            kind = "drums" if t["drums"] else f"ch {','.join(str(c) for c in t['channels'])}"
            prog = f", program {','.join(map(str, t['programs']))}" if t["programs"] else ""
            lines.append(f"  [{t['index']}] {t['name']}: {t['notes']} notes, {rng} ({kind}{prog})")
        else:
            lines.append(f"  [{t['index']}] {t['name']}: no notes (meta/conductor track)")
    return "\n".join(lines), data


SONG_SPEC_HELP = """\
Song spec (JSON object):
  title, tempo (BPM, quarter notes), time_signature [4,4], key ("A minor", "C major", "D dorian"),
  tracks: list of
    {name, instrument, channel?, notes: [{pitch: "C4"|60, start: beats, duration: beats, velocity: 1-127}]}
    {name, instrument, melody: "E4:1 E4:1 F4:1 G4:1 r:1 C5+E5:2", melody_start?: 0, melody_repeat?: 1}
       (compact: PITCH:BEATS[:VELOCITY] tokens one after another, r = rest, + = chord, | ignored)
    {name, drums: true, groove: "rock"|"pop"|"hiphop"|"lofi"|"house"|"funk"|"reggae"|"trap"|"ballad"|"waltz"|"bossa"|"shuffle"}
    {name, drums: true, pattern: {kick: "x...x...x...x...", snare: "....X.......X..."}, bars?, steps_per_beat?: 4}
       (x = hit, X = accent, . = rest; 16 steps = one 4/4 bar; without 'bars' the pattern fills the song)
    {name, instrument, chords: {progression: "i VI III VII" | "Am F C G", bars_per_chord: 1,
       voicing: "triad"|"seventh"|"as_written", rhythm: "whole"|"half"|"quarter"|"eighth"|"arpeggio",
       octave: 3, repeat: 1, start: 0}}
    {name, instrument, bassline: {follow_chords_of: "<chord track name>", style: "root"|"root_fifth"|"walking", octave: 2}}
Times are in beats (quarter notes), floats allowed. C4 = middle C = 60.
Instruments (General MIDI hint only - GarageBand picks its own sound; the track NAME is what you see):
  """ + ", ".join(INSTRUMENTS) + """
Drums: """ + ", ".join(DRUM_MAP)


# ----------------------------------------------------------------------------- server


def build_server(
    gb: GarageBand | None = None,
    live_backend: live.BackendFactory | None = None,
    sleep: Callable[[float], None] | None = None,
) -> FastMCP:
    """Create the MCP server. Tests inject a fake GarageBand runner and MIDI backend."""
    gb = gb or GarageBand()
    sleep_fn = sleep or time.sleep

    mcp = FastMCP(
        "garageband-bridge",
        instructions=(
            "Compose music as MIDI for Apple GarageBand and play ideas live over the macOS IAC bus. "
            "Call bridge_status first. GarageBand has no API: files are imported as new projects, "
            "and live notes play whichever software-instrument track the user has selected."
        ),
    )

    # -------------------------------------------------------------- music_theory
    @mcp.tool()
    def music_theory(
        key: str | None = None,
        progression: str | None = None,
        scale: str | None = None,
        notes: list[str | int] | None = None,
        octave: int = 4,
    ) -> CallToolResult:
        """Check musical ideas. Give any of:
        - key (e.g. "A minor", "Eb major", "D dorian") -> the scale's notes and MIDI numbers
          (scale overrides the key's scale, e.g. key="A", scale="minor_pentatonic");
        - progression as roman numerals ("i VI III VII", needs key) or chord symbols ("Am F C G")
          -> each chord's notes and MIDI numbers (root in octave 3);
        - notes (["C4", "F#3", 60]) -> MIDI numbers / names. C4 = middle C = 60.
        """

        def body() -> CallToolResult:
            if not any([key, progression, notes]):
                raise BridgeError("Give a key, a progression and/or notes. Example: key='A minor', progression='i VI III VII'.")
            lines: list[str] = []
            data: dict[str, Any] = {}
            k = None
            if key:
                k = theory.parse_key(f"{key} {scale}" if scale else key)
                pitches = theory.scale_pitches(k, octave)
                names = [theory.midi_to_name(p, k.prefer_flats) for p in pitches]
                data["key"] = {"name": k.name(), "notes": names, "midi": pitches}
                lines.append(f"{k.name()}: {' '.join(names)}  (MIDI {' '.join(map(str, pitches))})")
            if progression:
                chords = theory.parse_progression(progression, k)
                out = []
                for c in chords:
                    ps = c.pitches(3)
                    names = [theory.midi_to_name(p, c.prefer_flats) for p in ps]
                    out.append({"input": c.source, "chord": c.symbol, "notes": names, "midi": ps})
                    lines.append(f"{c.source:>6} = {c.symbol:<7} {' '.join(names)}  (MIDI {' '.join(map(str, ps))})")
                data["progression"] = out
            if notes:
                conv = [{"input": n, "midi": theory.parse_note(n), "name": theory.midi_to_name(theory.parse_note(n))} for n in notes]
                data["notes"] = conv
                lines.append("Notes: " + ", ".join(f"{c['input']}={c['midi']} ({c['name']})" for c in conv))
            return ok("\n".join(lines), data)

        return guarded(body)

    # -------------------------------------------------------------- files
    def _create(song: dict[str, Any] | str, filename: str | None) -> tuple[str, dict[str, Any]]:
        spec = load_song(song)
        result = compose(spec)
        stem = safe_stem(filename or result.title)
        path = write_new_file(output_dir(), stem, midi_bytes(result.midi))
        summary = result.summary()
        summary["path"] = str(path)
        lines = [
            f"Saved {path}",
            f"'{result.title}': {result.bars} bars, {result.duration_seconds:.1f}s at {result.tempo:g} BPM "
            f"{result.time_signature[0]}/{result.time_signature[1]}" + (f", {result.key}" if result.key else ""),
        ]
        for t in result.tracks:
            what = "drums" if t.drums else f"{t.instrument} (GM {t.program}), ch {t.channel}"
            rng = f" {t.lowest}-{t.highest}" if t.lowest else ""
            lines.append(f"  - {t.name}: {t.note_count} notes{rng}, {what}")
        lines += [f"Warning: {w}" for w in result.warnings]
        return "\n".join(lines), summary

    @mcp.tool(description="Write a song spec to a standard MIDI file (.mid) in the output folder.\n\n" + SONG_SPEC_HELP)
    def create_midi_file(song: dict[str, Any] | str, filename: str | None = None) -> CallToolResult:
        def body() -> CallToolResult:
            text, data = _create(song, filename)
            return ok(text, data)

        return guarded(body)

    @mcp.tool()
    def describe_midi_file(path: str) -> CallToolResult:
        """Summarise any .mid file: tracks, note counts, pitch ranges, tempo, time signature, length.
        Relative names are looked up in the output folder too."""
        return guarded(lambda: ok(*describe_midi(resolve_midi_path(path))))

    @mcp.tool()
    def open_in_garageband(path: str) -> CallToolResult:
        """Open a .mid file in GarageBand (macOS only). GarageBand imports it as a NEW project with one
        software-instrument track per MIDI track. To add tracks to an existing project the user
        should drag the .mid file onto the track area instead."""

        def body() -> CallToolResult:
            o = gb.open_file(resolve_midi_path(path))
            return (ok if o.ok else fail)(o.message, o.data)

        return guarded(body)

    @mcp.tool(description="Create a .mid from a song spec and open it in GarageBand (macOS). "
              "On other systems the file is still written.\n\n" + SONG_SPEC_HELP)
    def compose_and_open(song: dict[str, Any] | str, filename: str | None = None) -> CallToolResult:
        def body() -> CallToolResult:
            text, data = _create(song, filename)
            o = gb.open_file(data["path"])
            data["opened"] = o.ok
            data["open_message"] = o.message
            return ok(f"{text}\n{o.message}", data)  # the file exists either way, so not an error

        return guarded(body)

    # -------------------------------------------------------------- live MIDI
    @mcp.tool()
    def list_midi_outputs() -> CallToolResult:
        """List MIDI output ports (IAC buses highlighted) and explain how to enable the IAC Driver if missing."""

        def body() -> CallToolResult:
            try:
                ports = live.list_ports(live_backend)
            except live.LiveMidiError as e:
                return fail(str(e), {"rtmidi": False, "ports": []})
            iac = live.iac_ports(ports)
            lines = ["MIDI outputs:" if ports else "No MIDI output ports found."]
            lines += [f"  {'* ' if p in iac else '  '}{p}{'  (IAC - used by default)' if p == (iac[0] if iac else None) else ''}" for p in ports]
            if not iac:
                lines.append(live.IAC_HELP)
            return ok("\n".join(lines), {"rtmidi": True, "ports": ports, "iac_ports": iac})

        return guarded(body)

    @mcp.tool()
    async def play_notes(
        notes: list[dict[str, Any]],
        tempo: float = 120,
        port: str | None = None,
        channel: int = 0,
        time_signature: list[int] | None = None,
    ) -> CallToolResult:
        """Play notes live into GarageBand through the IAC bus (or another port by name).
        notes: [{"pitch": "C4"|60, "start": beats, "duration": beats, "velocity": 1-127}] - the same note
        objects as a song track; chords = several notes with the same start. GarageBand plays them on the
        currently selected software-instrument track (and records them if the user pressed Record).
        Max 64 bars; all-notes-off is always sent at the end. Blocks until playback finishes."""

        def body() -> CallToolResult:
            ts = time_signature or [4, 4]
            if len(ts) != 2 or ts[0] < 1 or ts[1] not in (1, 2, 4, 8, 16, 32):
                raise BridgeError("time_signature must look like [4, 4].")
            events, bars = live.notes_to_events(notes, tempo, channel, ts[0] * 4 / ts[1])
            rep = live.perform(events, port, live_backend, sleep=sleep_fn)
            return ok(
                f"Played {rep.notes} notes ({bars:.2f} bars at {tempo:g} BPM) on '{rep.port}' in {rep.seconds:.1f}s. All notes off sent.",
                rep.__dict__ | {"bars": round(bars, 3)},
            )

        return await anyio.to_thread.run_sync(guarded, body)

    @mcp.tool()
    async def play_midi_file(path: str, port: str | None = None) -> CallToolResult:
        """Stream an existing .mid file to a MIDI port (default: first IAC port) in real time.
        All channels are sent; GarageBand plays everything on the selected track. Max 64 bars.
        Blocks until playback finishes."""

        def body() -> CallToolResult:
            p = resolve_midi_path(path)
            events, bars, info = live.midi_file_to_events(str(p))
            rep = live.perform(events, port, live_backend, sleep=sleep_fn)
            return ok(
                f"Played '{p.name}' ({bars:.2f} bars, {rep.notes} notes) on '{rep.port}' in {rep.seconds:.1f}s. All notes off sent.",
                rep.__dict__ | info | {"bars": round(bars, 3)},
            )

        return await anyio.to_thread.run_sync(guarded, body)

    @mcp.tool()
    def stop_playback() -> CallToolResult:
        """Stop any live playback started by play_notes or play_midi_file. The playing call then
        sends all-notes-off and returns early. Safe to call when nothing is playing."""
        live.request_stop()
        return ok("Stop requested. Any playback in progress ends now and all notes are switched off.")

    # -------------------------------------------------------------- GarageBand UI
    @mcp.tool()
    def garageband_transport(action: str) -> CallToolResult:
        """Optional UI scripting of GarageBand (macOS): action = "activate", "play_stop" (Space),
        "record" (R) or "go_to_start" (Return). Keystrokes need Accessibility permission for the app
        running this bridge; if it is missing the error says exactly what to enable. Fragile by nature:
        prefer asking the user to press the buttons when in doubt."""

        def body() -> CallToolResult:
            o = gb.transport(action)
            return (ok if o.ok else fail)(o.message, o.data or None)

        return guarded(body)

    # -------------------------------------------------------------- styles & MIDI editing
    @mcp.tool()
    def style_presets(mood: str | None = None) -> CallToolResult:
        """Ready-made building blocks. Without a mood: lists the drum grooves (use them as
        {"drums": true, "groove": "<name>"}) and the moods. With a mood (happy, sad, epic, chill,
        jazzy, dark, nostalgic, uplifting, blues): chord progressions in roman numerals that fit it."""

        def body() -> CallToolResult:
            if mood:
                try:
                    items = styles.suggest(mood)
                except KeyError as e:
                    raise BridgeError(e.args[0]) from None
                return ok("\n".join(f"{p}  ({d})" for p, d in items),
                          {"mood": mood, "progressions": [{"progression": p, "description": d} for p, d in items]})
            lines = ["Drum grooves:"] + [
                f"  {g.name}: {g.description} ({g.time_signature[0]}/{g.time_signature[1]}, {g.tempo_range[0]}-{g.tempo_range[1]} BPM)"
                for g in styles.GROOVES.values()
            ] + ["Moods for progressions: " + ", ".join(styles.PROGRESSIONS)]
            return ok("\n".join(lines), {
                "grooves": [{"name": g.name, "description": g.description, "time_signature": list(g.time_signature),
                             "tempo_range": list(g.tempo_range), "pattern": g.pattern, "steps_per_beat": g.steps_per_beat}
                            for g in styles.GROOVES.values()],
                "moods": list(styles.PROGRESSIONS),
            })

        return guarded(body)

    @mcp.tool()
    def edit_midi_file(
        path: str,
        transpose: int = 0,
        tempo: float | None = None,
        quantize: float | None = None,
        quantize_strength: float = 1.0,
        humanize_ms: float = 0.0,
        humanize_velocity: int = 0,
        velocity_scale: float = 1.0,
        tracks: list[int | str] | None = None,
        open_in_garageband: bool = False,
    ) -> CallToolResult:
        """Edit any existing .mid file and save the result as a NEW file (the original is kept).
        transpose: semitones (+2 = up a whole step; drums untouched). tempo: new BPM.
        quantize: grid in beats (0.25 = 16ths, 0.5 = 8ths, 1/3 = triplets) with quantize_strength 0-1.
        humanize_ms / humanize_velocity: small random timing (ms) and velocity changes so it sounds played.
        velocity_scale: 0.7 = softer, 1.3 = louder. tracks: indices or names to edit (default all)."""

        def body() -> CallToolResult:
            src = resolve_midi_path(path)
            try:
                mf = mido.MidiFile(str(src))
            except Exception as e:
                raise BridgeError(f"Couldn't read '{src.name}' as a standard MIDI file: {e}") from None
            if not any([transpose, tempo, quantize, humanize_ms, humanize_velocity, velocity_scale != 1.0]):
                raise BridgeError("Nothing to do: set transpose, tempo, quantize, humanize_ms, humanize_velocity or velocity_scale.")
            out, rep = midi_tools.edit_midi(
                mf, transpose=transpose, tempo=tempo, quantize=quantize, quantize_strength=quantize_strength,
                humanize_ms=humanize_ms, humanize_velocity=humanize_velocity, velocity_scale=velocity_scale, tracks=tracks,
            )
            changes = []
            if transpose:
                changes.append(f"transposed {transpose:+d}")
            if tempo:
                changes.append(f"tempo {tempo:g} BPM")
            if quantize:
                changes.append(f"quantized to {quantize:g} beats")
            if humanize_ms or humanize_velocity:
                changes.append("humanized")
            if velocity_scale != 1.0:
                changes.append(f"velocity x{velocity_scale:g}")
            buf = io.BytesIO()
            out.save(file=buf)
            dest = write_new_file(output_dir(), safe_stem(src.stem + " (" + ", ".join(changes) + ")"), buf.getvalue())
            text, data = describe_midi(dest)
            text = (f"Saved {dest.name} ({'; '.join(changes)}; {rep.notes_changed} notes changed"
                    + (f", {rep.notes_dropped} dropped outside the MIDI range" if rep.notes_dropped else "") + ").\n" + text)
            data.update(notes_changed=rep.notes_changed, notes_dropped=rep.notes_dropped, source=str(src))
            if open_in_garageband:
                o = gb.open_file(dest)
                return (ok if o.ok else fail)(text + "\n" + o.message, data)
            return ok(text, data)

        return guarded(body)

    # -------------------------------------------------------------- library
    @mcp.tool()
    def list_library(tag: str | None = None) -> CallToolResult:
        """List the built-in song library: public-domain melodies (traditional tunes, classical
        works) in new arrangements, and original CC0 tracks free to use in videos. Optional tag
        filter, e.g. 'classical', 'traditional', 'original', 'lofi', 'vlog'."""

        def body() -> CallToolResult:
            songs = library.load_all()
            if tag:
                songs = [s for s in songs if tag.lower() in [t.lower() for t in s.tags]]
            if not songs:
                return ok(f"No library songs tagged '{tag}'.", {"songs": []})
            return ok("\n".join(s.line() for s in songs),
                      {"songs": [{"id": s.id, "title": s.title, "license": s.license, "tags": s.tags, "source": s.source} for s in songs]})

        return guarded(body)

    @mcp.tool()
    def get_library_song(song_id: str) -> CallToolResult:
        """Return a library song's full spec (to study it, or to change it and pass it to create_midi_file)."""

        def body() -> CallToolResult:
            s = library.find(song_id)
            return ok(json.dumps(s.spec, indent=1), {"id": s.id, "source": s.source, "license": s.license, "spec": s.spec})

        return guarded(body)

    @mcp.tool()
    def compose_from_library(song_id: str, open_in_garageband: bool = False, tempo: float | None = None) -> CallToolResult:
        """Write a library song to a .mid file (optionally overriding its tempo) and optionally open it in GarageBand."""

        def body() -> CallToolResult:
            s = library.find(song_id)
            spec = dict(s.spec)
            if tempo is not None:
                spec["tempo"] = tempo
            text, data = _create(spec, None)
            data.update(source=s.source, license=s.license)
            text += f"\nSource: {s.source} License: {s.license}."
            if open_in_garageband:
                o = gb.open_file(data["path"])
                return (ok if o.ok else fail)(text + "\n" + o.message, data)
            return ok(text, data)

        return guarded(body)

    # -------------------------------------------------------------- existing projects
    @mcp.tool()
    def list_garageband_projects(folder: str | None = None) -> CallToolResult:
        """List the user's GarageBand projects (.band), newest first, with tempo, key, time signature
        and track count where GarageBand stored them. Searches ~/Music/GarageBand, ~/Music, ~/Desktop
        and ~/Documents unless a folder is given."""

        def body() -> CallToolResult:
            infos = band.find_bands([folder] if folder else None)
            if not infos:
                return ok("No GarageBand projects found" + (f" in {folder}." if folder else " in the usual folders."), {"projects": []})
            lines = [f"{i + 1}. {b.summary()}\n   {b.path}" for i, b in enumerate(infos)]
            return ok("\n".join(lines), {"projects": [b.__dict__ for b in infos]})

        return guarded(body)

    @mcp.tool()
    def describe_garageband_project(path: str) -> CallToolResult:
        """Read what GarageBand exposes about an existing .band project: tempo, key, time signature,
        track count, sample rate and audio files. Use it before writing a part for that song so the
        part matches. The notes and regions themselves are in an undocumented format and can't be read."""

        def body() -> CallToolResult:
            b = band.read_band(path)
            extra = "" if b.metadata_file else " (no metadata file found: open and save it once in GarageBand)"
            return ok(b.summary() + extra, b.__dict__)

        return guarded(body)

    def record_take(events, bars, bpm, beats_per_bar, count_in_bars, new_track, port, steps):
        """New track (optional), Return, Record, play the events, Stop. Returns (error, report)."""
        if new_track:
            o = gb.new_software_instrument_track()
            if not o.ok:
                return o.message, None
            steps.append("Created a new software instrument track.")
            sleep_fn(1.5)
        for action in ("go_to_start", "record"):
            o = gb.transport(action)
            if not o.ok:
                return o.message, None
        steps.append("Pressed Record.")
        sleep_fn(count_in_bars * beats_per_bar * 60.0 / bpm + 0.1)
        rep = live.perform(events, port, live_backend, sleep=sleep_fn)
        sleep_fn(0.5)
        o = gb.transport("play_stop")
        steps.append(
            f"Played {rep.notes} notes ({bars:.2f} bars at {bpm:g} BPM) into the track and stopped."
            if o.ok else "Played the notes, but couldn't press Stop: " + o.message
        )
        if rep.stopped:
            steps.append("Playback was stopped early with stop_playback.")
        return None, rep

    @mcp.tool()
    async def add_part_to_project(
        project: str,
        notes: list[dict[str, Any]],
        tempo: float | None = None,
        channel: int = 0,
        count_in_bars: int = 1,
        new_track: bool = True,
        save: bool = False,
        port: str | None = None,
    ) -> CallToolResult:
        """Add a new part to an EXISTING GarageBand project by recording it in live (macOS).
        Steps: open the .band, create a new software-instrument track (Option-Command-S), go to the
        start, press Record, play the notes through the IAC bus, stop, and optionally save.
        notes: same objects as play_notes (pitch/start/duration in beats/velocity), start 0 = bar 1.
        tempo: defaults to the project's own tempo. count_in_bars: match GarageBand's Count In setting
        (1 if the count-in button is on, 0 if off). Needs the IAC Driver and Accessibility permission.
        Timing can be a few milliseconds late: suggest the user applies Time Quantize to the region.
        Never use this without the user's go-ahead: it records into their song (they can Undo)."""

        def body() -> CallToolResult:
            info = band.read_band(project)
            bpm = float(tempo or info.tempo or 120)
            ts = info.time_signature or [4, 4]
            beats_per_bar = ts[0] * 4 / ts[1]
            if not 0 <= count_in_bars <= 2:
                raise BridgeError("count_in_bars must be 0, 1 or 2.")
            events, bars = live.notes_to_events(notes, bpm, channel, beats_per_bar)
            # Check live MIDI before touching GarageBand, so a missing IAC port fails early.
            ports = live.list_ports(live_backend)
            live.choose_port(ports, port)
            steps: list[str] = []
            o = gb.open_project(info.path)
            if not o.ok:
                return fail(o.message, o.data or None)
            steps.append(o.message)
            sleep_fn(4.0)  # let GarageBand load the project
            err, rep = record_take(events, bars, bpm, beats_per_bar, count_in_bars, new_track, port, steps)
            if err:
                return fail(err, {"steps": steps})
            if save:
                o = gb.save()
                steps.append("Saved the project." if o.ok else "Couldn't save: " + o.message)
            steps.append("Check the new region in GarageBand; Edit > Undo removes it. Apply Time Quantize if it sounds slightly late.")
            return ok("\n".join(steps), {"steps": steps, "project": info.path, "tempo": bpm, "bars": round(bars, 3), "notes": rep.notes})

        return await anyio.to_thread.run_sync(guarded, body)

    # -------------------------------------------------------------- GarageBand app control (UI scripting)
    def ui_result(o) -> CallToolResult:
        return (ok if o.ok else fail)(o.message, o.data or None)

    @mcp.tool()
    def garageband_open_project(path: str) -> CallToolResult:
        """Open an existing GarageBand project (.band) so you can work on it."""
        return guarded(lambda: ui_result(gb.open_project(path)))

    @mcp.tool()
    def garageband_new_project() -> CallToolResult:
        """Create a new, empty GarageBand project with one Software Instrument track (File > New,
        Empty Project). Needs Accessibility permission. For a project that already has Claude's
        music in it, use compose_and_open instead."""
        return guarded(lambda: ui_result(gb.new_empty_project()))

    @mcp.tool()
    def garageband_save(name: str | None = None, folder: str | None = None) -> CallToolResult:
        """Save the front project. With a name: Save As (optionally into folder, default the folder
        GarageBand suggests, usually ~/Music/GarageBand). Without: plain Save (Cmd-S)."""

        def body() -> CallToolResult:
            if not name:
                return ui_result(gb.save())
            o = gb.save_as(safe_stem(name), folder)
            if o.ok and folder:
                target = Path(folder).expanduser() / f"{safe_stem(name)}.band"
                for _ in range(10):
                    if target.exists():
                        return ok(f"Saved {target}.", {"path": str(target)})
                    sleep_fn(1.0)
                return fail(f"GarageBand didn't confirm the save: {target} doesn't exist. Check for an open dialog "
                            "with garageband_window_info.", {"expected": str(target)})
            return ui_result(o)

        return guarded(body)

    @mcp.tool()
    def garageband_export_audio(name: str, folder: str | None = None, format: str = "AAC", wait_seconds: int = 120) -> CallToolResult:
        """Export the front project as audio (Share > Export Song to Disk): format AAC (.m4a), MP3, AIFF or WAV.
        Saved to folder (default: the bridge's output folder). Waits for the file to appear.
        GarageBand cannot export MIDI; to get MIDI, compose with this bridge (create_midi_file)."""

        def body() -> CallToolResult:
            out_dir = Path(folder).expanduser() if folder else output_dir()
            out_dir.mkdir(parents=True, exist_ok=True)
            stem = safe_stem(name)
            o = gb.export_audio(stem, str(out_dir), format)
            if not o.ok:
                return ui_result(o)
            exts = {"aac": ".m4a", "mp3": ".mp3", "aiff": ".aif", "wav": ".wav", "wave": ".wav"}
            ext = exts.get(format.lower(), "")
            candidates = [out_dir / f"{stem}{ext}", out_dir / f"{stem}.aiff", out_dir / f"{stem}.wave"]
            for _ in range(max(1, min(wait_seconds, 600))):
                for c in candidates:
                    if c.exists() and c.stat().st_size > 0:
                        return ok(f"Exported {c} ({c.stat().st_size // 1024} KB).", {"path": str(c)})
                sleep_fn(1.0)
            return fail(f"Export didn't produce {candidates[0]} within {wait_seconds}s. GarageBand may still be "
                        "exporting, or a dialog is waiting: check with garageband_window_info.",
                        {"expected": str(candidates[0])})

        return guarded(body)

    @mcp.tool()
    def garageband_menu(menu: str | None = None, item: str | None = None, submenu_item: str | None = None) -> CallToolResult:
        """Use any GarageBand menu command. No menu: list the menu bar. Menu only: list its items.
        Menu + item (+ submenu_item): click it (the name's start is enough, e.g. menu "Track",
        item "New Track"). Needs Accessibility permission. Ask the user before destructive commands."""

        def body() -> CallToolResult:
            if menu and item:
                return ui_result(gb.click_menu(menu, item, submenu_item))
            return ui_result(gb.list_menu(menu))

        return guarded(body)

    @mcp.tool()
    def garageband_window_info() -> CallToolResult:
        """See what GarageBand is showing: its windows and any open dialog with its buttons. Use it
        after menu commands to check for a dialog that needs an answer (garageband_press_button)."""
        return guarded(lambda: ui_result(gb.window_info()))

    @mcp.tool()
    def garageband_press_button(name: str) -> CallToolResult:
        """Press a button by its name in GarageBand's front dialog or window (e.g. "Create", "Don't Save",
        "Export", "Cancel"). Ask the user before pressing anything that discards work."""
        return guarded(lambda: ui_result(gb.press_button(name)))

    @mcp.tool()
    async def import_midi_into_project(
        midi_path: str,
        project: str | None = None,
        tracks: list[int | str] | None = None,
        count_in_bars: int = 1,
        save: bool = False,
        port: str | None = None,
    ) -> CallToolResult:
        """Bring a .mid file's parts into an EXISTING project, each on its own new Software Instrument
        track, by recording them in live over the IAC bus (GarageBand has no MIDI-import command that
        can be automated). project: a .band to open first, or omit to use the project already open.
        tracks: which MIDI tracks (index or name; default all with notes). Drum parts arrive as notes on
        an instrument track: switch that track to a drum kit in GarageBand's Library."""

        def body() -> CallToolResult:
            src = resolve_midi_path(midi_path)
            try:
                mf = mido.MidiFile(str(src))
            except Exception as e:
                raise BridgeError(f"Couldn't read '{src.name}' as a standard MIDI file: {e}") from None
            if mf.type == 2:
                raise BridgeError("MIDI type 2 files aren't supported.")
            if not 0 <= count_in_bars <= 2:
                raise BridgeError("count_in_bars must be 0, 1 or 2.")
            note_tracks = [i for i, tr in enumerate(mf.tracks) if any(m.type == "note_on" and m.velocity > 0 for m in tr)]
            if tracks:
                wanted = midi_tools._select_tracks(mf, tracks)
                chosen = [i for i in wanted if i in note_tracks]
                if not chosen:
                    raise BridgeError("None of the chosen tracks has notes.")
            else:
                chosen = note_tracks
            if not chosen:
                raise BridgeError(f"'{src.name}' has no notes.")
            ports = live.list_ports(live_backend)
            live.choose_port(ports, port)
            steps: list[str] = []
            if project:
                o = gb.open_project(project)
                if not o.ok:
                    return fail(o.message)
                steps.append(o.message)
                sleep_fn(4.0)
            first_tempo = next((m.tempo for tr in mf.tracks for m in tr if m.type == "set_tempo"), 500000)
            bpm = round(mido.tempo2bpm(first_tempo), 3)
            imported = []
            for i in chosen:
                name = next((m.name for m in mf.tracks[i] if m.type == "track_name"), f"Track {i}")
                one = mido.MidiFile(type=1, ticks_per_beat=mf.ticks_per_beat)
                head = mido.MidiTrack()
                tick_msgs = []
                for tr in mf.tracks:
                    t = 0
                    for m in tr:
                        t += m.time
                        if m.is_meta and m.type in ("set_tempo", "time_signature"):
                            tick_msgs.append((t, m))
                tick_msgs.sort(key=lambda x: x[0])
                prev = 0
                for t, m in tick_msgs:
                    head.append(m.copy(time=t - prev))
                    prev = t
                one.tracks.append(head)
                one.tracks.append(mf.tracks[i])
                with tempfile.NamedTemporaryFile(suffix=".mid", delete=False) as fh:
                    one.save(file=fh)
                    tmp = fh.name
                try:
                    events, bars, info = live.midi_file_to_events(tmp)
                finally:
                    os.unlink(tmp)
                ts = info.get("time_signature") or [4, 4]
                steps.append(f"Track '{name}':")
                err, rep = record_take(events, bars, bpm, ts[0] * 4 / ts[1], count_in_bars, True, port, steps)
                if err:
                    return fail(err, {"steps": steps, "imported": imported})
                imported.append(name)
                sleep_fn(1.0)
            if save:
                o = gb.save()
                steps.append("Saved the project." if o.ok else "Couldn't save: " + o.message)
            steps.append(f"Imported {len(imported)} part(s): {', '.join(imported)}. Rename the new tracks in GarageBand "
                         "(double-click a track name) and pick sounds in the Library.")
            return ok("\n".join(steps), {"steps": steps, "imported": imported})

        return await anyio.to_thread.run_sync(guarded, body)

    @mcp.tool()
    def setup_permissions(ask: bool = True) -> CallToolResult:
        """One-time setup check for everything the GarageBand tools need, with the native macOS
        permission prompts where macOS allows them. Checks: GarageBand installed, permission to
        control GarageBand and System Events (Automation), Accessibility (for menus and keys),
        and the IAC Driver (for live playing and recording parts). ask=True shows macOS's own
        prompts and opens the right System Settings page for anything still missing."""

        def body() -> CallToolResult:
            if not gb.is_macos:
                return fail(f"Permissions only matter on macOS; this is {sys.platform}. MIDI files still work here.")
            host = host_app_name(gb.env)
            items: list[dict[str, Any]] = []

            def add(name, okay, fix):
                items.append({"check": name, "ok": okay, "fix": None if okay else fix})

            app = gb.find_app()
            if app is None and ask:
                gb._run("open", "macappstore://apps.apple.com/app/garageband/id682658836")
            add("GarageBand installed", app is not None,
                "Install GarageBand (free) from the Mac App Store; I opened its page." if ask else "Install GarageBand from the Mac App Store.")

            for target in ("GarageBand", "System Events"):
                okay, msg = gb.check_automation(target) if app or target == "System Events" else (False, "")
                add(f"Allowed to control {target}", okay,
                    f"In System Settings > Privacy & Security > Automation, open '{host}' and turn on '{target}'. "
                    "If macOS just showed a prompt, click OK.")
            auto_missing = any(not i["ok"] for i in items[1:3])

            acc = gb.check_accessibility(prompt=ask)
            add("Accessibility (menus, keys, dialogs)", acc,
                f"In System Settings > Privacy & Security > Accessibility, turn on '{host}' (click + to add it), "
                "then quit and reopen it.")

            try:
                ports = live.list_ports(live_backend)
                iac = live.iac_ports(ports)
                add("IAC Driver online (live playing)", bool(iac), live.IAC_HELP)
                if not iac and ask:
                    gb._run("open", "-a", "Audio MIDI Setup")
            except live.LiveMidiError as e:
                add("Live MIDI library", False, str(e))

            if ask:
                if not acc:
                    gb.open_settings("accessibility")
                elif auto_missing:
                    gb.open_settings("automation")
            missing = [i for i in items if not i["ok"]]
            lines = [("OK    " if i["ok"] else "NEEDED ") + i["check"] + ("" if i["ok"] else f": {i['fix']}") for i in items]
            head = ("Everything is set up." if not missing else
                    f"{len(missing)} thing(s) still need you (macOS only lets you grant these yourself). "
                    "Run setup_permissions again afterwards.")
            return (ok if not missing else fail)(head + "\n" + "\n".join(lines), {"checks": items, "host_app": host})

        return guarded(body)

    # -------------------------------------------------------------- status
    @mcp.tool()
    def bridge_status() -> CallToolResult:
        """Call this first. Reports OS, whether GarageBand is installed/running, live-MIDI availability,
        IAC ports and the output folder."""

        def body() -> CallToolResult:
            st = gb.status()
            data: dict[str, Any] = {
                "version": __version__,
                "os": f"{platform.system()} {platform.release()}",
                "macos": st["macos"],
                "garageband_installed": st["installed"],
                "garageband_path": st["app_path"],
                "garageband_running": st["running"],
                "output_dir": str(output_dir()),
                "transport_actions": list(TRANSPORT_ACTIONS),
            }
            try:
                ports = live.list_ports(live_backend)
                data.update(rtmidi=True, midi_ports=ports, iac_ports=live.iac_ports(ports))
            except live.LiveMidiError as e:
                data.update(rtmidi=False, midi_ports=[], iac_ports=[], rtmidi_message=str(e))
            lines = [
                f"OS: {data['os']}" + ("" if st["macos"] else " (not macOS: files only; open them on a Mac)"),
                "GarageBand: "
                + (
                    "n/a"
                    if not st["macos"]
                    else (f"installed at {st['app_path']}, {'running' if st['running'] else 'not running'}" if st["installed"] else "NOT installed (free in the Mac App Store)")
                ),
                "Live MIDI: "
                + (
                    (f"IAC ports: {', '.join(data['iac_ports'])}" if data["iac_ports"] else "no IAC port. " + live.IAC_HELP)
                    if data["rtmidi"]
                    else data["rtmidi_message"]
                ),
                f"Output folder: {data['output_dir']}",
            ]
            return ok("\n".join(lines), data)

        return guarded(body)

    # -------------------------------------------------------------- prompt
    @mcp.prompt()
    def songwriting_session(idea: str = "") -> str:
        """Workflow for writing a song with the user and getting it into GarageBand."""
        return f"""You are co-writing music with me and delivering it into Apple GarageBand through the garageband-bridge tools.
{f'My idea: {idea}' if idea else ''}
Workflow:
1. Call `bridge_status` first (and `setup_permissions` once on a new Mac). If it isn't macOS or GarageBand is missing, still write .mid files and tell me where they are.
2. Sketch with `music_theory`: check the key's scale and your chord progression (roman numerals or chord symbols) before writing notes.
3. Write a song spec (title, tempo, time_signature, key, tracks with notes / drum patterns / chords / bassline helpers). Name tracks clearly: GarageBand shows the track NAME; it picks its own instrument sounds, the GM instrument is only a hint.
   For melodies use the compact `melody` string (PITCH:BEATS tokens) instead of long note lists.
   For ready-made, copyright-free music, `list_library` and `compose_from_library`.
   For drum grooves and mood-based progressions, `style_presets`. To change an existing .mid
   (transpose, tempo, quantize, humanize), `edit_midi_file`.
4. Call `compose_and_open` (or `create_midi_file` then `open_in_garageband`). Summarise what you wrote: bars, tempo, key, tracks.
5. Iterate on my feedback by changing the spec and generating a NEW file. GarageBand opens each file as a new project, so if I want to keep my own recordings tell me to drag the new .mid (or individual regions) into my existing project instead.
6. To audition ideas live, call `list_midi_outputs`, then `play_notes` (needs the IAC Driver; it plays on my selected track). Ask before using `garageband_transport`; it needs Accessibility permission.
7. To work on one of MY existing songs: `list_garageband_projects`, then `describe_garageband_project` to get its tempo, key and meter, write a part that fits, and (after I say yes) `add_part_to_project` records it onto a new track in that project. You cannot see the notes already in a .band project; ask me what's there or have me describe it."""

    return mcp


# ----------------------------------------------------------------------------- CLI


def find_demo_song() -> Path:
    here = Path(__file__).resolve()
    for candidate in (here.parents[2] / "examples" / "demo_song.json", here.parent / "demo_song.json"):
        if candidate.exists():
            return candidate
    raise BridgeError("Couldn't find examples/demo_song.json.")


def run_demo(song_path: str | None, open_it: bool, gb: GarageBand | None = None) -> int:
    gb = gb or GarageBand()
    try:
        path = Path(song_path) if song_path else find_demo_song()
        spec = json.loads(path.read_text())
        result = compose(spec)
        out = write_new_file(output_dir(), safe_stem(result.title), midi_bytes(result.midi))
    except (BridgeError, SpecError, OSError, json.JSONDecodeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    print(f"Wrote {out}")
    print(f"'{result.title}': {result.bars} bars, {result.duration_seconds:.1f}s, tracks: "
          + ", ".join(f"{t.name} ({t.note_count} notes)" for t in result.tracks))
    if open_it:
        o = gb.open_file(out)
        print(o.message)
    return 0


def run_library(song_id: str | None, open_it: bool, gb: GarageBand | None = None) -> int:
    if not song_id:
        for s in library.load_all():
            print(s.line())
        return 0
    gb = gb or GarageBand()
    try:
        s = library.find(song_id)
        result = compose(s.spec)
        out = write_new_file(output_dir(), safe_stem(result.title), midi_bytes(result.midi))
    except (library.LibraryError, SpecError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    print(f"Wrote {out} ({result.bars} bars, {result.duration_seconds:.1f}s). {s.source}")
    if open_it:
        print(gb.open_file(out).message)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="garageband-bridge", description="MCP server bridging Claude and GarageBand.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("serve", help="run the MCP server over stdio (default)")
    demo = sub.add_parser("demo", help="write the demo song to a .mid (and open it in GarageBand on a Mac)")
    demo.add_argument("song", nargs="?", help="song spec JSON file (default: examples/demo_song.json)")
    demo.add_argument("--no-open", action="store_true", help="don't open GarageBand")
    lib = sub.add_parser("library", help="list the built-in song library, or write one song to a .mid")
    lib.add_argument("song", nargs="?", help="song id, e.g. ode_to_joy")
    lib.add_argument("--no-open", action="store_true", help="don't open GarageBand")
    args = parser.parse_args(argv)

    if args.command == "library":
        return run_library(args.song, open_it=not args.no_open)
    if args.command == "demo":
        return run_demo(args.song, open_it=not args.no_open)

    # stdout is the MCP channel: logs must go to stderr.
    logging.basicConfig(level=logging.WARNING, stream=sys.stderr)
    build_server().run("stdio")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
