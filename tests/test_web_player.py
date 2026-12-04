"""The browser preview page embeds the song library as base64 MIDI."""

import base64
import importlib.util
import io
import json
import re
from pathlib import Path

import mido

WEB = Path(__file__).resolve().parents[1] / "web"


def _load_builder():
    spec = importlib.util.spec_from_file_location("build_player", WEB / "build_player.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_build_produces_valid_midi_for_every_library_song():
    songs = _load_builder().build()
    assert songs
    for song in songs:
        assert song["title"] and song["license"]
        midi = mido.MidiFile(file=io.BytesIO(base64.b64decode(song["b64"])))
        assert sum(1 for t in midi.tracks for m in t if m.type == "note_on") > 0


def test_player_page_has_a_parseable_library_block():
    html = (WEB / "player.html").read_text(encoding="utf-8")
    block = re.search(r'<script id="library" type="application/json">(.*?)</script>', html, re.S)
    assert block, "library block missing"
    data = json.loads(block.group(1))
    assert isinstance(data, list)
