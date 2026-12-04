# Build prompt: GarageBand ↔ Claude bridge

> Paste everything below this line into a fresh Claude Code session (an empty
> folder or an empty git repo). It is self-contained.

---

You are building **garageband-bridge**: a local MCP (Model Context Protocol)
server that lets Claude (Claude Desktop or Claude Code) compose music and get it
into **Apple GarageBand on macOS**, and play musical ideas live into GarageBand.

## Ground truth you must respect (do not pretend otherwise)

GarageBand has **no public API, no scripting dictionary, and no plugin SDK for
external control**. Do not invent one. The only reliable integration points are:

1. **Standard MIDI files (.mid).** GarageBand imports them: drag a `.mid` onto the
   track area, or open a `.mid` directly (`open -a GarageBand file.mid`), which
   creates a new project with one software-instrument track per MIDI track.
2. **Live MIDI over a virtual port.** macOS ships the **IAC Driver** (Audio MIDI
   Setup → MIDI Studio → IAC Driver → "Device is online"). GarageBand listens to
   all MIDI inputs, so notes sent to the IAC bus play the selected
   software-instrument track and can be recorded when the user presses Record.
3. **AppleScript / `osascript`.** Can launch/activate GarageBand, open files, and
   (only with Accessibility permission) send keystrokes such as Space
   (play/stop) and R (record). UI scripting is fragile; keep it optional,
   minimal, and clearly reported when it fails.

Reading an existing `.band` project's contents is **not** supported (the format is
undocumented); say so in the README instead of attempting it.

## Tech stack

- Python ≥ 3.10, packaged with `pyproject.toml`, runnable via `uv run` or `pipx`.
- Official MCP Python SDK (`mcp` package, `FastMCP`), stdio transport.
- `mido` for MIDI file writing; `python-rtmidi` for live ports — import it
  **lazily** so everything else works (and tests pass) on machines without it
  or without macOS.
- No other heavy dependencies.

## Project layout

```
pyproject.toml
README.md
src/garageband_bridge/
  __init__.py
  server.py        # FastMCP server + tool definitions (thin layer)
  theory.py        # note names <-> MIDI numbers, scales, chords, progressions
  composer.py      # song model -> mido.MidiFile (pure, deterministic)
  live.py          # IAC / virtual-port output (lazy rtmidi)
  garageband.py    # osascript helpers (macOS only, injectable runner)
tests/
  test_theory.py
  test_composer.py
  test_server.py   # call tools through the MCP server in-process
  test_garageband.py  # osascript calls mocked
examples/
  demo_song.json   # a small multi-track song spec
```

## Song specification (the core data model)

Claude must be able to describe music as JSON. Define and validate (pydantic or
dataclasses with clear errors) this shape:

```json
{
  "title": "Night Drive",
  "tempo": 92,
  "time_signature": [4, 4],
  "key": "A minor",
  "tracks": [
    {
      "name": "Keys",
      "instrument": "electric_piano",
      "channel": 0,
      "notes": [
        {"pitch": "A3", "start": 0, "duration": 1, "velocity": 80}
      ]
    },
    {
      "name": "Drums",
      "drums": true,
      "pattern": {"kick": "x...x...x...x...", "snare": "....x.......x...", "hihat": "x.x.x.x.x.x.x.x."},
      "bars": 4
    }
  ]
}
```

- `start` and `duration` are in **beats** (quarter notes); floats allowed.
- `pitch` accepts note names (`C4`, `F#3`, `Bb2`; C4 = MIDI 60) or ints 0–127.
- `instrument` maps to a General MIDI program via a friendly-name table (piano,
  electric_piano, organ, acoustic_guitar, electric_guitar, bass, synth_bass,
  strings, pad, lead, brass, choir…); unknown names → clear error listing options.
  Note in docs: GarageBand assigns its own instrument on import, the GM program
  is a hint only — the track **name** is what the user sees.
- Drum tracks use channel 10 (index 9) and a step-pattern string per drum
  (`x` = hit, `X` = accent, `.` = rest; 16 steps = one 4/4 bar by default) with
  a GM drum map (kick 36, snare 38, clap 39, hihat 42, open_hat 46, tom_low 45,
  tom_mid 47, tom_high 50, crash 49, ride 51).
- Tracks may also be generated from helpers: `"chords": {"progression": "i VI III VII", "bars_per_chord": 1, "voicing": "triad|seventh", "rhythm": "whole|half|quarter|arpeggio"}`
  and `"bassline": {"follow_chords_of": "Keys", "style": "root|root_fifth|walking"}`.

## MCP tools to expose

Each tool returns concise, human-readable text plus structured data where
useful. Validate inputs and return actionable errors (never stack traces).

| Tool | Purpose |
|---|---|
| `music_theory` | Given key/scale or a progression in roman numerals or chord symbols (`Am F C G`), return note names and MIDI numbers. Lets Claude check its work. |
| `create_midi_file` | Song spec → `.mid` saved to the output folder (default `~/Music/Claude Sketches/`, overridable via `GB_BRIDGE_OUTPUT_DIR`). Returns path, track list, bar count, duration in seconds. Never overwrite silently: add `-2`, `-3`… suffixes. |
| `describe_midi_file` | Read any `.mid` and summarise tracks, note counts, pitch range, tempo, length — so Claude can inspect files the user exported from GarageBand (File → Export… isn't MIDI, but the user may have MIDI from elsewhere). |
| `open_in_garageband` | `open -a GarageBand <file.mid>` (macOS only). Returns a clear message off macOS or if GarageBand isn't installed (check `/Applications/GarageBand.app` and `mdfind kMDItemCFBundleIdentifier == com.apple.garageband10`). |
| `compose_and_open` | Convenience: `create_midi_file` + `open_in_garageband`. |
| `list_midi_outputs` | List available MIDI output ports (lazy rtmidi), highlight IAC ports, and explain how to enable the IAC Driver if none is found. |
| `play_notes` | Send notes/chords live to a port (default: first port whose name contains "IAC"). Accepts the same note objects as a track + tempo. Hard cap at 64 bars and send all-notes-off at the end and on any error. |
| `play_midi_file` | Stream an existing `.mid` to the port in real time (same safety caps). |
| `garageband_transport` | Optional UI scripting: `activate`, `play_stop` (Space), `record` (R), `go_to_start` (Return). Requires Accessibility permission for the host app; detect the "not allowed assistive access" error (-1719 / -25211) and explain exactly which app to enable in System Settings → Privacy & Security → Accessibility. |
| `bridge_status` | Report OS, whether GarageBand is installed/running, rtmidi availability, IAC ports found, output folder. Claude should call this first. |

Also expose an MCP **prompt** named `songwriting_session` that tells Claude the
workflow: call `bridge_status`, sketch with `music_theory`, write a song spec,
`compose_and_open`, iterate per the user's feedback by re-generating the file
(GarageBand opens it as a new project; tell the user to drag new tracks into
their existing project if they want to keep their own recordings).

## Engineering requirements

- `composer.py` must be pure and deterministic: same spec → byte-identical file.
  Use 480 ticks per beat, a dedicated tempo/time-signature/track-name meta track
  (MIDI type 1), track names as `track_name` meta, program changes at tick 0,
  and correct note_off ordering (note_offs before note_ons at the same tick).
- `garageband.py` takes an injectable command runner so tests mock `osascript`
  and `open`; it must never run AppleScript off macOS.
- `live.py` must not import `rtmidi` at module import time.
- Tests (pytest) must pass on **Linux without rtmidi and without GarageBand**.
  Cover: note-name parsing (incl. sharps/flats/octaves, invalid input), scales
  and roman-numeral progressions in major and minor, drum pattern → correct
  pitches/timings on channel 10, chord & bassline helpers, file round-trip with
  mido (tempo, time signature, note count, track names), unique filename logic,
  every MCP tool invoked through the server object (FastMCP in-process call),
  and graceful errors off macOS.
- Add a CLI entry point `garageband-bridge` (runs the stdio server) and
  `garageband-bridge demo` (writes `examples/demo_song.json` to a `.mid` and,
  on macOS, opens it) so the user can test without Claude.

## README (written for a musician, not a developer)

Include, in this order:
1. What it can and can't do (the honest limits above, in plain words).
2. Install: `brew install uv` (or pipx), clone, `uv sync`.
3. One-time Mac setup: enable IAC Driver (exact clicks), optional
   Accessibility permission.
4. Connect to **Claude Desktop**: the exact `claude_desktop_config.json` snippet
   using `uv --directory /ABSOLUTE/PATH run garageband-bridge`, and to **Claude
   Code**: `claude mcp add garageband -- uv --directory /ABSOLUTE/PATH run garageband-bridge`.
5. A 5-minute "first song" walkthrough with example things to say to Claude
   ("Write a 8-bar lo-fi progression in A minor with drums and bass and open it in
   GarageBand"; "Play me that chord progression live on my selected track").
6. Troubleshooting (no IAC port, GarageBand opens but silent, permission errors).

## Definition of done

1. `uv run pytest` passes (show the output).
2. `uv run garageband-bridge demo` produces a valid `.mid` (show
   `describe_midi_file` output for it).
3. The server starts over stdio and lists all tools (verify with an MCP client
   call, e.g. the SDK's in-memory client, and show the tool list).
4. Clearly report which checks could not run in your environment (e.g. live
   MIDI and GarageBand itself need a Mac) — do not claim them as tested.
5. Commit with clear messages.
