# songlib: the generator behind the Claude Library

Builds 41 multi-track MIDI songs (20 public-domain arrangements, 21 CC0 originals),
GM audio previews and an index.

    pip install mido pytest
    python3 build_library.py "Claude Library"      # add --no-audio to skip previews (needs fluidsynth + ffmpeg)
    python3 -m pytest tests                          # 67 tests

- `songlib/engine.py`: notes, chord parsing, voicing, MIDI export
- `songlib/patterns.py`: drum grooves, comping, bass lines, melody generator
- `songlib/arrange.py`: turns song specs into Songs
- `songlib/songs_pd.py`, `songlib/songs_original.py`: the song specs
- `songlib/analyze.py`: dissonance check used by the tests
