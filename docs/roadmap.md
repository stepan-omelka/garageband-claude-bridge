# Roadmap: ideas for the bridge

A wish list of features that would make garageband-bridge more useful, roughly in
the order they'd pay off. Nothing here is promised; each item notes what GarageBand
allows, since it has no public API. Pull requests are welcome.

## Near term: small, safe, testable on Linux

| Idea | Why | Notes |
|---|---|---|
| **Song sections** in the spec (`intro`, `verse`, `chorus` blocks plus an `arrangement: ["intro","verse","chorus","verse","chorus"]` list) | Real songs repeat sections; today Claude has to copy notes around | Pure composer change; compiles to the same MIDI |
| **Humanize** option (small random timing and velocity changes, seeded so files stay reproducible) | Quantized MIDI sounds stiff in GarageBand | Keep `composer.py` deterministic by requiring a seed |
| **Swing** setting per track or song | Lo-fi, jazz and hip-hop feel | Shift every second 8th or 16th note by a percentage |
| **More drum patterns by name** (`"style": "boom_bap"`, `"four_on_the_floor"`, `"bossa"`) | Faster than writing step strings | A table of patterns, each one a few lines of data |
| **Chord symbols with slashes and extensions** (`C/E`, `Dm9`, `G13`, `Fadd9`) | Common in lead sheets | Extends `theory.py` parsing |
| **Lyrics as MIDI lyric events** on the melody track | Lyrics travel with the file; useful in other apps | GarageBand ignores them, so it's a bonus, not a feature |
| **Export a lead sheet** (chords and lyrics as Markdown or text next to the `.mid`) | Something to read while recording | Plain text, no new dependency |
| **Song spec validation tool** (`check_song_spec`) that explains errors without writing a file | Lets Claude fix specs before creating clutter | Reuses `parse_song` |

## Medium term: better round trips

| Idea | Why | Notes |
|---|---|---|
| **Watch a folder for new `.mid` files** (from Logic, other apps or downloads) | GarageBand itself can't export MIDI, so other sources are the way in | Describe each new file as it appears |
| **Audio analysis of exported mixes** (tempo, key, loudness, a chord guess) | Lets Claude "hear" your bounce and suggest changes | Would add an audio library (e.g. librosa); keep it optional |
| **Record Claude's live playing to a file at the same time** | A record of what you heard, even if GarageBand wasn't recording | Write the notes sent by `play_notes` to a `.mid` |
| **Click / count-in detection for `add_part_to_project`** | Count-in settings vary | Read the project's metadata plist if Apple stores it there; otherwise ask |
| **Templates for new projects** (`open_template("lofi")`) | Start from a project with your favourite sounds | Copy a user-provided `.band` template, never edit it in place |
| **Multiple IAC buses, one per part** | Audition bass and keys on different tracks at once | Needs per-track port routing in `live.py` |

## Long term or uncertain

- **Reading notes from `.band` projects.** Apple doesn't document `ProjectData`; reverse
  engineering it is brittle and could break with any GarageBand update. Not planned.
- **Choosing GarageBand instruments on import.** GarageBand picks sounds itself. UI
  scripting the Library is possible but fragile.
- **Logic Pro support.** Logic accepts MIDI files and the same IAC Driver, and has more
  scripting hooks (Scripter, MIDI FX). Most tools would work unchanged.
- **Mobile companion.** A phone page that saves song ideas into a file the bridge can
  read at home, so a commute notebook becomes a song spec with one message.

## Done

- Song library of public-domain and CC0 songs, with a browser preview page
  (`web/player.html`).
- Adding a part to an existing project by recording it live.
- Compact melody strings (`"E4:1 D4:0.5 ..."`).
