"""Embed the built-in song library into web/player.html.

Run from the repository root after adding or changing a library song:

    uv run python web/build_player.py

The page stays a single self-contained file: open it in any browser (no server
needed) to preview every library song, or drop in your own .mid files.
"""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path

from garageband_bridge import library
from garageband_bridge.composer import compose, midi_bytes

PAGE = Path(__file__).with_name("player.html")
BLOCK = re.compile(r'(<script id="library" type="application/json">)(.*?)(</script>)', re.S)


def build() -> list[dict]:
    songs = []
    for song in library.load_all():
        result = compose(song.spec)
        seconds = result.duration_seconds
        songs.append(
            {
                "id": song.id,
                "title": song.title,
                "source": song.source,
                "license": song.license,
                "tags": song.tags,
                "length": f"{int(seconds // 60)}:{int(seconds % 60):02d}" if seconds else "",
                "b64": base64.b64encode(midi_bytes(result.midi)).decode("ascii"),
            }
        )
    return songs


def main() -> None:
    html = PAGE.read_text(encoding="utf-8")
    songs = build()
    data = json.dumps(songs, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    new, n = BLOCK.subn(lambda m: m.group(1) + data + m.group(3), html)
    if n != 1:
        raise SystemExit("Could not find the library block in player.html")
    PAGE.write_text(new, encoding="utf-8")
    print(f"Embedded {len(songs)} songs into {PAGE}")


if __name__ == "__main__":
    main()
