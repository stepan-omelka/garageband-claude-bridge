# Example prompts

Things you can say to Claude once the garageband-bridge is connected. Copy them,
change the parts in angle brackets, and see what happens. Each one lists the tools
Claude will usually reach for, so you know what to expect.

## Getting started

| Say | Claude uses |
|---|---|
| "Check that the GarageBand bridge works." | `bridge_status` |
| "What can you do with GarageBand?" | (answers from the tool list) |
| "Make me a demo song and open it." | `compose_and_open` |

## Writing new music

- "Write an 8-bar lo-fi progression in A minor with drums and bass and open it in GarageBand."
- "A 16-bar synthwave intro at 100 BPM: pad, arpeggio, bass, drums that come in at bar 9."
- "A slow piano ballad in E flat major, I vi IV V, with a simple right-hand melody."
- "A 6/8 folk waltz in D, acoustic guitar strumming and a fiddle melody."
- "Write a 4-bar drum fill at 140 BPM as its own file so I can drag it into my song." (`create_midi_file`)
- "Give me a walking bass line for a ii-V-I in B flat, 4 bars."

## Working from your notes

- "Here's my notebook page: <paste>. Make a GarageBand sketch from it."
- "My chorus chords are <chords>. Suggest a verse progression that sets them up, and write both."
- "I hummed this: it goes up on the third word and lands low. Write three melody options over <chords>."
- "Here are my lyrics. Count syllables per line and write a melody that fits them in <key>."

## Music theory checks

All of these use `music_theory`:

- "What notes are in a ii-V-I in B flat? Play it for me."
- "What's bVII in A minor?"
- "Spell the chords of I V vi IV in every key from C to B."
- "Which scale fits over Am F C G?"

## Changing what you have

Each change writes a new file (`-2.mid`, `-3.mid`...), so nothing is overwritten.

- "Make the drums busier in bars 5-8 and change the bass to a walking line."
- "Transpose it to C minor and slow it down to 80."
- "Drop the pad, double the melody an octave up."
- "Same song, but give me only the bass track as its own file. Don't open it."

## Hearing ideas live

Select a software-instrument track in GarageBand first. These use `list_midi_outputs`,
`play_notes` and `stop_playback`:

- "Play me that chord progression live on my selected track."
- "Play three voicings of Fmaj7 so I can pick one."
- "Play the melody at half speed."
- "Stop."
- "Play ~/Downloads/groove.mid into GarageBand." (`play_midi_file`)

With Accessibility allowed (`garageband_transport`):

- "Press record, then play the bass line for 8 bars."
- "Go back to the start and press play."

## Your existing GarageBand songs

- "What GarageBand projects do I have?" (`list_garageband_projects`)
- "What tempo and key is 'Summer Demo' in?" (`describe_garageband_project`)
- "Add a simple bass line to 'Summer Demo' that fits." (`add_part_to_project`, after you say yes)
- "Add a shaker part to my newest project, 8 bars, and don't save it."

## Other MIDI files

- "Describe the MIDI file ~/Downloads/song.mid." (`describe_midi_file`)
- "Write a counter-melody that fits ~/Downloads/song.mid."

## The song library

- "Show me the song library." (`list_library`)
- "Open Ode to Joy in GarageBand." (`compose_from_library`)
- "Play Canon in D at 60 BPM."
- "Show me how Night Drive is built, then make a version in D minor." (`get_library_song`)
- "Which library songs are safe to use in a YouTube video?" (all of them: public domain or CC0)

## Co-writing (no tools needed)

Claude is also a good songwriting partner when you're away from the Mac:

- "Be my co-writer for 20 minutes. Ask me one question at a time."
- "Give me 3 rhyme families for the last word of my chorus and tell me which line is weakest."
- "Don't rewrite my verse. Ask me 3 questions that would make it more specific."
- "Play the producer: what's missing from this song, in one sentence?"
