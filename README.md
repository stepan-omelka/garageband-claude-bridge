# garageband-bridge

[![tests](https://github.com/stepan-omelka/garageband-claude-bridge/actions/workflows/tests.yml/badge.svg)](https://github.com/stepan-omelka/garageband-claude-bridge/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Let Claude write music for you and get it straight into **GarageBand** on your Mac,
or play musical ideas live into the track you have selected.

It is a small "MCP server": a helper program that Claude Desktop or Claude Code
starts in the background, giving Claude a few extra tools (write a MIDI file,
open it in GarageBand, play notes, and so on).

---

## 1. What it can and can't do

**It can:**

- Turn Claude's musical ideas (chords, melodies, bass lines, drum patterns) into a
  standard MIDI file (`.mid`) saved in `~/Music/Claude Sketches/`.
- Open that file in GarageBand, which turns it into a **new project** with one
  software-instrument track per part (Keys, Bass, Drums...).
- Play notes and chords **live** into GarageBand through the Mac's built-in virtual
  MIDI cable (the "IAC Driver"). They sound on whichever software-instrument track
  you have selected, and GarageBand records them if you press Record.
- Read any `.mid` file and tell Claude what is in it (tracks, notes, tempo, length).
- **Work on your existing songs:** list your GarageBand projects, read each one's tempo,
  key and time signature, and **add a new part** to one: it opens the project, makes a
  new software-instrument track, presses Record and plays Claude's part in through the
  IAC Driver (needs the IAC Driver and the Accessibility permission below).
- Optionally press GarageBand's Play/Stop, Record and Go-to-start keys for you
  (needs a one-time permission, see below).

**It can't** (because GarageBand doesn't allow it, not because nobody tried):

- **See the notes inside your `.band` projects.** Apple doesn't document that format.
  Claude *can* read each project's tempo, key, time signature and track count, so
  the parts it writes fit your song, but it can't see what you've played. Tell it,
  or give it a `.mid` file (GarageBand's *File > Export* makes audio, not MIDI).
- **Change what's already in a project.** It never edits your existing tracks. It can
  only **add** a new part (see "Adding a part to one of your songs" below).
- **Pick GarageBand's sounds.** GarageBand chooses its own instruments when it imports a
  MIDI file. The instrument Claude picks is only a hint; the **track names** are what
  you will see. Change the sound in GarageBand's Library as usual.
- **Mix, add effects, or export audio.** That is all still you, in GarageBand.
- **Control GarageBand reliably.** The Play/Record buttons work by pretending to press
  keys. If GarageBand isn't in front, or a dialog is open, it can miss.

It works on any computer for writing `.mid` files; opening GarageBand and live
playing need a Mac.

## 2. Install

You need [uv](https://docs.astral.sh/uv/) (a tool that installs Python programs).
In Terminal:

```bash
brew install uv            # or: curl -LsSf https://astral.sh/uv/install.sh | sh
git clone https://github.com/stepan-omelka/garageband-claude-bridge garageband-bridge
cd garageband-bridge
uv sync
```

`uv sync` installs everything, including the live-MIDI library on a Mac.

Test it without Claude:

```bash
uv run garageband-bridge demo
```

That writes `~/Music/Claude Sketches/Night Drive.mid` (8 bars: electric piano, synth
bass, lead and drums in A minor) and opens it in GarageBand. Use `--no-open` to only
write the file. To save files somewhere else, set `GB_BRIDGE_OUTPUT_DIR` (see the
config snippet below).

## 3. One-time Mac setup

**The easy way:** once the bridge is connected to Claude (step 4), just say
*"set up the GarageBand permissions"*. Claude runs `setup_permissions`, which checks
everything below, makes macOS show its own permission prompts where it can (click
**OK** / **Allow**), opens the exact System Settings page for anything you have to
switch on yourself, and opens Audio MIDI Setup if the IAC Driver is off. Run it again
afterwards to confirm everything says OK. macOS never lets an app grant itself these
permissions, so the final click is always yours.

The manual way:

### Turn on the IAC Driver (for live playing)

1. Open **Audio MIDI Setup** (Applications > Utilities, or search with Spotlight).
2. In the menu bar choose **Window > Show MIDI Studio**.
3. Double-click the red **IAC Driver** icon.
4. Tick **Device is online**. Check that there is at least one port in the list
   (usually "Bus 1"; click **+** if it is empty).
5. Click **Apply** and close the window.

GarageBand listens to every MIDI input, so you don't need to change anything in
GarageBand.

### Optional: allow Play/Record buttons (Accessibility)

Only needed if you want Claude to press Play/Stop, Record or Go-to-start.

1. Open **System Settings > Privacy & Security > Accessibility**.
2. Turn on **Claude** (if you use Claude Desktop) or your terminal app such as
   **Terminal** or **iTerm** (if you use Claude Code). Click **+** to add it if it is
   not in the list.
3. Quit and reopen that app.

The first time, macOS may also ask whether the app may control "System Events" and
"GarageBand": click **OK** (that's *Privacy & Security > Automation*).

## 4. Connect it to Claude

Find the full path of the folder you cloned: in Terminal, `cd` into it and run `pwd`.
Below, replace `/ABSOLUTE/PATH` with that path.

### Claude Desktop

Open Claude Desktop > **Settings > Developer > Edit Config**. That opens
`claude_desktop_config.json`. Make it look like this (keep any other servers you
already have inside `"mcpServers"`):

```json
{
  "mcpServers": {
    "garageband": {
      "command": "uv",
      "args": ["--directory", "/ABSOLUTE/PATH", "run", "garageband-bridge"],
      "env": {
        "GB_BRIDGE_OUTPUT_DIR": "~/Music/Claude Sketches"
      }
    }
  }
}
```

The `env` part is optional. Save, then **quit Claude Desktop completely (Cmd-Q) and
reopen it**. If Claude Desktop says it can't find `uv`, replace `"uv"` with its full
path, which `which uv` prints in Terminal (often `/opt/homebrew/bin/uv`).

### Claude Code

```bash
claude mcp add garageband -- uv --directory /ABSOLUTE/PATH run garageband-bridge
```

Then start `claude` and type `/mcp` to check that "garageband" is connected.

## 5. Your first song (5 minutes)

1. Open GarageBand once so it is set up (pick any empty project).
2. In Claude, start with the built-in workflow: in Claude Desktop click the **+** /
   attachment menu and choose the prompt **songwriting_session** from "garageband"; in
   Claude Code type `/mcp__garageband__songwriting_session`. Or just ask:

   > Write a 8-bar lo-fi progression in A minor with drums and bass and open it in GarageBand.

   Claude checks the setup, works out the chords, writes the file and opens it. A new
   GarageBand project appears with tracks named Keys, Bass, Drums...

3. Press Space in GarageBand to listen. Change sounds in the Library on the left.
4. Ask for changes. Each change makes a **new** file (`... -2.mid`, `-3.mid`; nothing
   is ever overwritten) and a new GarageBand project:

   > Make the drums busier in bars 5-8 and change the bass to a walking line.

5. Try it live: in GarageBand select a software-instrument track (say, Electric
   Piano), then:

   > Play me that chord progression live on my selected track.

   To keep what you hear, press Record (or ask Claude to, if you allowed
   Accessibility) before asking Claude to play.

More things to say:

- "What notes are in a ii-V-I in Bb? Play it for me."
- "Describe the MIDI file ~/Downloads/groove.mid and write a bass line that fits it."
- "Give me a 4-bar drum fill at 140 BPM as its own file so I can drag it into my song."

For a longer walkthrough see the [tutorial](docs/tutorial.md), and for many more
ideas the [example prompts](docs/example-prompts.md).

## The song library (free to use)

The bridge ships with a small library of songs you can drop into videos without
copyright worries:

| Song | Where it comes from | License |
|---|---|---|
| Ode to Joy | Beethoven, Symphony No. 9 (1824) | public domain |
| Canon in D (theme) | Pachelbel (c. 1700) | public domain |
| Greensleeves | English folk song (16th c.) | public domain |
| Twinkle Twinkle Little Star | French folk melody (1761) | public domain |
| Frere Jacques (3-voice round) | French folk round (18th c.) | public domain |
| Sunny Vlog | original, upbeat ukulele pop | CC0 |
| Lo-fi Study | original, chill lo-fi | CC0 |
| Night Drive | original, synthwave | CC0 |

The old melodies are public domain; the arrangements here are new and released
under CC0 like the originals, so you can use all of them anywhere, no credit needed.
Ask Claude "show me the song library" or "open Ode to Joy in GarageBand", or try it
without Claude:

```bash
uv run garageband-bridge library            # list the songs
uv run garageband-bridge library ode_to_joy # write it to a .mid (and open it on a Mac)
```

A much bigger generated collection (41 songs: 20 public-domain arrangements and 21
CC0 originals) and the generator that builds it live in
[`extras/songlib`](extras/songlib/README.md).

Each song is a plain JSON file in `src/garageband_bridge/library_data/`. Adding one is
a good first contribution (public-domain or your own music only).

## Grooves, moods and editing MIDI files

- **Drum grooves:** instead of writing a drum pattern, Claude can pick one of 12
  ready-made grooves (rock, pop, hiphop, lofi, house, funk, reggae, trap, ballad, waltz,
  bossa, shuffle). Ask "use a bossa groove".
- **Chords by mood:** "give me a sad progression" returns progressions that fit
  (happy, sad, epic, chill, jazzy, dark, nostalgic, uplifting, blues), in any key.
- **Edit any .mid file:** transpose it, change its tempo, tighten it to the grid
  (quantize), make it sound less robotic (humanize), or make it softer or louder.
  The result is always a new file; your original stays untouched. Try:

  > Transpose my "Night Drive.mid" down two semitones, slow it to 85 BPM and humanize it.

## Controlling GarageBand itself

With Accessibility switched on, Claude can drive GarageBand's own menus and dialogs:

| Ask Claude to... | Tool |
|---|---|
| open one of your projects | `garageband_open_project` |
| start a new empty project | `garageband_new_project` |
| save, or save under a new name/folder | `garageband_save` |
| export the song as AAC, MP3, AIFF or WAV | `garageband_export_audio` |
| bring a .mid's parts into the open project, one new track each | `import_midi_into_project` |
| use any menu command (e.g. Track > New Track) | `garageband_menu` |
| check what dialog is open, and press its buttons | `garageband_window_info`, `garageband_press_button` |

How it works: GarageBand has no scripting API, so these tools use macOS UI scripting
(the same thing as clicking the menus yourself). It works with the English menu names
and can break if Apple renames a menu. Every tool reports exactly what failed.
Things GarageBand doesn't allow from outside at all: **exporting MIDI** (GarageBand only
exports audio) and **editing notes that are already in a project**. Importing works by
recording each part in live, so leave the keyboard alone while it runs.

## Adding a part to one of your songs

Ask, for example:

> Look at my song "Summer Demo" and add a simple bass line that fits.

Claude calls `list_garageband_projects` and `describe_garageband_project` to get the
song's tempo, key and time signature, writes the part, and (after you say yes) calls
`add_part_to_project`. GarageBand opens your song, a new track appears, Record runs
and the part is played in. Then:

- If **Count In** is off in GarageBand, tell Claude (it assumes a one-bar count-in).
- Recording live can land a few milliseconds late. Select the new region and use
  **Time Quantize** in the region editor to tighten it.
- Don't touch the keyboard or mouse while it records. **Edit > Undo** removes the
  part if you don't like it. Claude only saves if you ask.

## 6. Troubleshooting

**Claude says there's no IAC port / "No MIDI output ports".**
Do the IAC Driver steps above; make sure *Device is online* is ticked and there is at
least one bus. Then ask Claude to run `list_midi_outputs` again (no restart needed).
If it mentions `python-rtmidi`, run `uv sync` again in the project folder.

**GarageBand opens the file but it's silent.**
- Press Space: imported projects don't start playing by themselves.
- Check the track isn't muted and the master volume is up.
- For **live** playing: select a *software instrument* track (green), not an audio
  track (blue). Play a key on GarageBand's Musical Typing (Cmd-K) to check the track
  makes sound.
- If the drum track sounds like a piano, choose a drum kit for it in the Library;
  GarageBand doesn't always pick one automatically.

**"GarageBand isn't installed".** It's free in the Mac App Store. If you keep it
somewhere other than /Applications, Spotlight must be able to find it.

**Play/Record says "not allowed assistive access" (or -1719 / -25211).**
Do the Accessibility steps above for the app Claude runs in (Claude, or your
terminal), then quit and reopen that app. Claude's error message names the app.

**"Not authorized to send Apple events" (-1743).** System Settings > Privacy &
Security > Automation: allow the app to control *System Events* and *GarageBand*.

**Nothing happens in Claude Desktop.** Check the JSON is valid (commas!), use the full
path for `uv` and the folder, and fully quit/reopen Claude Desktop. Logs are in
`~/Library/Logs/Claude/mcp-server-garageband.log`.

**Stuck notes.** Every playback ends with "all notes off". If something still hangs,
press Space twice in GarageBand.

---

### For the curious

- Files are standard MIDI type 1, 480 ticks per beat; track 0 holds the title, tempo,
  time signature and key; each part is its own track with its name and a General MIDI
  program change. Drums use channel 10.
- Live playback is limited to 64 bars per request.
- The project pins Python 3.12 (`.python-version`) because the live-MIDI library
  `python-rtmidi` only ships ready-made Mac builds up to Python 3.12; `uv` downloads
  3.12 for you. With pipx, use `pipx install --python python3.12 .`.
- Run the tests with `uv run pytest` (they work on Linux and without GarageBand).
- The tools: `bridge_status`, `music_theory`, `create_midi_file`, `describe_midi_file`,
  `open_in_garageband`, `compose_and_open`, `list_midi_outputs`, `play_notes`,
  `play_midi_file`, `stop_playback`, `garageband_transport`, `list_garageband_projects`,
  `describe_garageband_project`, `add_part_to_project`, `list_library`,
  `get_library_song`, `compose_from_library`, `style_presets`, `edit_midi_file`,
  `setup_permissions`, `garageband_open_project`, `garageband_new_project`, `garageband_save`,
  `garageband_export_audio`, `garageband_menu`, `garageband_window_info`,
  `garageband_press_button`, `import_midi_into_project`, plus the `songwriting_session` prompt.
- Melodies can be written compactly: `"melody": "E4:1 E4:1 F4:1 G4:1 r:1 C5+E5:2"`
  (`PITCH:BEATS`, `r` = rest, `+` = chord, optional `:VELOCITY`).
- [PROMPT.md](PROMPT.md) is the prompt this project was first built from by a Claude
  agent; you can give it to Claude Code to rebuild or extend the bridge.

## Contributing

Issues and pull requests are welcome. Run `uv run pytest` before sending a change;
the tests run on Linux and macOS in CI and never need GarageBand.

## License

[MIT](LICENSE) for the code. Library songs: public domain or CC0, see each file's
`source` and `license` fields.
