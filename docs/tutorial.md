# Tutorial: from a train idea to a GarageBand song

This walks through one complete songwriting session with Claude and the
garageband-bridge, start to finish, in about 30 minutes. It assumes you have done
the install and "Connect it to Claude" steps in the [README](../README.md).

You will:

1. check the setup,
2. turn a few lines of notes (written on your phone, say) into a multi-track sketch,
3. change it by talking to Claude,
4. audition ideas live on a GarageBand track,
5. add a part to a song you already have, and
6. borrow from the free song library.

Everything Claude says below is an example: your conversation will differ, and that is
fine. What matters is the order of the steps.

---

## 1. Check the setup (1 minute)

Open Claude (Desktop or Code) and say:

> Check that the GarageBand bridge works.

Claude calls `bridge_status` and tells you four things: whether you are on a Mac,
whether GarageBand is installed and running, whether live MIDI is available, and
which IAC ports it found. If the IAC line says "none", do the IAC Driver steps in the
README now; you need them only for step 4 and 5.

> Tip: in Claude Desktop you can also start from the built-in prompt
> **songwriting_session** (the + / attachment menu, under "garageband"). It gives
> Claude the whole workflow at once.

## 2. From notebook page to sketch (5 minutes)

Paste whatever you have. A notebook page from the train is perfect:

> Here's my notebook page. Make a GarageBand sketch from it and open it.
>
> SONG: Two Stops Early. Story: you missed your stop on purpose.
> Mood: night drive. Key: A minor. Tempo: about 92.
> Chords: i VI III VII (Am F C G), one per bar.
> Melody idea: starts on the "and" of beat 1, short repeated notes, ends low.

What happens:

1. Claude calls `music_theory` to check the chords (`i VI III VII` in A minor is
   Am, F, C, G).
2. It writes a **song spec**: a short JSON description with a tempo, key and tracks.
   You never need to write one yourself, but it helps to know what's in it. The one
   for this example is in [`examples/two_stops_early.json`](../examples/two_stops_early.json):
   a pad and arpeggiated keys playing the progression, a bass that follows the pad,
   a "Hum Guide" melody written in the compact `PITCH:BEATS` format, and drums.
3. It calls `compose_and_open`. The file lands in `~/Music/Claude Sketches/` and
   GarageBand opens it as a new project with one track per part.

Press Space in GarageBand. Then pick better sounds: click each track and choose an
instrument in the Library on the left. GarageBand chooses its own sounds on import;
the bridge only names the tracks.

You can try the same sketch without Claude:

```bash
uv run garageband-bridge demo examples/two_stops_early.json
```

## 3. Change it by talking (5 minutes)

Ask for changes in plain words. Each request makes a **new** file
(`Two Stops Early-2.mid`, `-3.mid`...) and a new GarageBand project, so nothing is
ever overwritten.

> Make it 16 bars: the same 8 bars twice, but drop the drums for the first 4 bars.

> The bass is too busy. Use one long note per bar.

> Slow it down to 84 and make the keys play half notes instead of an arpeggio.

> Give me a chorus: same key, VI VII i i (F G Am Am), with the melody a few notes higher.

If you have already recorded your own singing or playing into a project, don't let
Claude open a new project and lose track of it. Instead, ask for the new part as its
own file and drag it into your project:

> Write just the new chorus bass line as its own file. Don't open it.

Then drag the `.mid` from Finder onto an empty area of your project's track list.

## 4. Audition ideas live (5 minutes)

Live playing sends notes straight into GarageBand through the IAC Driver. They play
on whichever **software instrument** track is selected, so you hear them with your
chosen sound before anything is written down.

1. In GarageBand, select a software-instrument track (green), say a piano.
2. Ask:

   > Play me three different chord voicings for Am F C G, one after the other, so I can pick one.

3. Claude calls `list_midi_outputs` and then `play_notes`. To stop at any time:

   > Stop.

   (Claude calls `stop_playback`, which also sends "all notes off".)

To **keep** what you hear, press Record in GarageBand first, then ask Claude to play.
If you allowed Accessibility (see the README), Claude can press Record for you:

> Press record in GarageBand, then play the second voicing for 4 bars.

## 5. Add a part to a song you already have (5 minutes)

The bridge can't see the notes inside your `.band` projects, but it can read their
tempo, key and time signature, and it can **add** a new part by recording it live.

> What GarageBand projects do I have?

Claude lists them, newest first, with tempo, key and track count
(`list_garageband_projects`). Then:

> Look at "Summer Demo" and add a soft string pad that follows a I V vi IV progression in its key.

Claude reads the project (`describe_garageband_project`), writes a part that fits,
and asks before it records. When you say yes, `add_part_to_project` opens the project,
creates a new track, presses Record and plays the part in. Don't touch the keyboard
while it records. Afterwards:

- **Edit > Undo** removes the part if you don't like it.
- If the timing is a little late, select the new region and use **Time Quantize**.
- Claude saves the project only if you ask.

## 6. Borrow from the song library (3 minutes)

The bridge ships with public-domain and original CC0 songs you can use anywhere
(see the README's song library table). Preview them in your browser with
[`web/player.html`](../web/player.html): open the file, pick a song, press Play.

> Show me the song library.

> Open Greensleeves in GarageBand at 72 BPM.

> Take the Lo-fi Study drums and bass, but put my Two Stops Early chords on top.

The last one shows the real power: Claude can read a library song
(`get_library_song`), mix its parts into your own spec, and write a new file.

---

## A routine that works

- **On the go:** collect ideas as notebook pages (title, story, mood, chords, a hummed
  melody in Voice Memos). The commute toolkit in this project has a template.
- **At the Mac:** one session per idea. Steps 2 and 3 above, then record yourself
  over the sketch.
- **Finish:** in GarageBand, *Share > Export Song to Disk* and listen on your next ride.

More example messages for every tool are in [example-prompts.md](example-prompts.md).
