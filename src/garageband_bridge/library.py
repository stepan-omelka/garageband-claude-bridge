"""Built-in song library: public-domain melodies and original CC0 tracks, as song specs.

Every entry is a JSON song spec plus three metadata fields that are not part of the
spec: ``source`` (where the music comes from), ``license`` ("public-domain" or
"CC0-1.0") and ``tags``. Public-domain pieces are traditional tunes or works by
composers who died long ago; the arrangements are new. Nothing copyrighted.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from typing import Any

META_KEYS = ("source", "license", "tags")
ALLOWED_LICENSES = ("public-domain", "CC0-1.0")


class LibraryError(Exception):
    """Errors whose message is shown to the user as-is."""


@dataclass
class LibrarySong:
    id: str
    title: str
    source: str
    license: str
    tags: list[str]
    spec: dict[str, Any]

    def line(self) -> str:
        return f"{self.id}: '{self.title}' ({self.license}; {', '.join(self.tags)}) - {self.source}"


def _files():
    return sorted(
        (f for f in resources.files("garageband_bridge.library_data").iterdir() if f.name.endswith(".json")),
        key=lambda f: f.name,
    )


def load_all() -> list[LibrarySong]:
    songs = []
    for f in _files():
        raw = json.loads(f.read_text(encoding="utf-8"))
        meta = {k: raw.pop(k, None) for k in META_KEYS}
        songs.append(
            LibrarySong(
                id=f.name[: -len(".json")],
                title=raw.get("title", f.name),
                source=meta["source"] or "",
                license=meta["license"] or "",
                tags=list(meta["tags"] or []),
                spec=raw,
            )
        )
    return songs


def find(song_id: str) -> LibrarySong:
    wanted = song_id.strip().lower().replace(" ", "_").replace("-", "_")
    songs = load_all()
    for s in songs:
        if s.id == wanted or s.title.lower() == song_id.strip().lower():
            return s
    raise LibraryError(f"No library song '{song_id}'. Available: {', '.join(s.id for s in songs)}.")
