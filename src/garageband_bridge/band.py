"""Reading what can be read from GarageBand ``.band`` projects.

A ``.band`` project is a macOS package (a folder). Its arrangement lives in an
undocumented binary ``ProjectData`` file, which this module never parses or writes.
What *is* readable is the metadata GarageBand stores next to it as an ordinary
property list (``Alternatives/000/MetaData.plist`` in GarageBand 10, plus older
locations), which holds things like tempo, key, time signature, track count and the
audio files the project uses. That is enough for Claude to write new parts that fit
an existing song (same tempo, key and meter).

Everything here is read-only and works on any OS (it only reads files).
"""

from __future__ import annotations

import plistlib
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

# Where GarageBand / Logic keep the metadata plist, newest layout first.
METADATA_CANDIDATES = (
    "Alternatives/000/MetaData.plist",
    "Alternatives/000/Autosave/MetaData.plist",
    "Output/metadata.plist",
    "Resources/ProjectInformation.plist",
)

DEFAULT_SEARCH_DIRS = ("~/Music/GarageBand", "~/Music", "~/Desktop", "~/Documents")


class BandError(Exception):
    """Errors whose message is shown to the user as-is."""


@dataclass
class BandInfo:
    path: str
    name: str
    modified: str
    tempo: float | None = None
    key: str | None = None
    time_signature: list[int] | None = None
    track_count: int | None = None
    sample_rate: int | None = None
    audio_files: list[str] = field(default_factory=list)
    metadata_file: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    def summary(self) -> str:
        parts = [f"'{self.name}'"]
        if self.tempo:
            parts.append(f"{self.tempo:g} BPM")
        if self.key:
            parts.append(self.key)
        if self.time_signature:
            parts.append(f"{self.time_signature[0]}/{self.time_signature[1]}")
        if self.track_count is not None:
            parts.append(f"{self.track_count} tracks")
        if self.audio_files:
            parts.append(f"{len(self.audio_files)} audio files")
        parts.append(f"modified {self.modified}")
        return ", ".join(parts)


def _first(d: dict[str, Any], *keys: str) -> Any:
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    return None


def _key_name(meta: dict[str, Any]) -> str | None:
    key = _first(meta, "SongKey", "Key", "key")
    if key is None:
        return None
    gender = str(_first(meta, "SongGenderKey", "SongGender", "Mode", "Scale") or "").lower()
    key = str(key).strip()
    if gender in ("minor", "min", "1"):
        return f"{key} minor"
    if gender in ("major", "maj", "0"):
        return f"{key} major"
    return key


def read_band(path: str | Path) -> BandInfo:
    p = Path(path).expanduser()
    if not p.exists():
        raise BandError(f"Project not found: {p}")
    if p.suffix.lower() != ".band" or not p.is_dir():
        raise BandError(f"'{p.name}' is not a GarageBand project (.band package).")
    meta: dict[str, Any] = {}
    meta_file = None
    for rel in METADATA_CANDIDATES:
        f = p / rel
        if f.is_file():
            try:
                with open(f, "rb") as fh:
                    loaded = plistlib.load(fh)
            except Exception:
                continue
            if isinstance(loaded, dict):
                meta, meta_file = loaded, rel
                break
    mtime = max((x.stat().st_mtime for x in [p, *p.rglob("ProjectData")] if x.exists()), default=p.stat().st_mtime)
    info = BandInfo(
        path=str(p),
        name=p.stem,
        modified=datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M"),
        metadata_file=meta_file,
        raw={k: v for k, v in meta.items() if isinstance(v, (str, int, float, bool))},
    )
    tempo = _first(meta, "BeatsPerMinute", "Tempo", "tempo")
    if tempo is not None:
        try:
            info.tempo = round(float(tempo), 3)
        except (TypeError, ValueError):
            pass
    info.key = _key_name(meta)
    num = _first(meta, "SongSignatureNumerator", "TimeSignatureNumerator")
    den = _first(meta, "SongSignatureDenominator", "TimeSignatureDenominator")
    if num and den:
        info.time_signature = [int(num), int(den)]
    tracks = _first(meta, "NumberOfTracks", "TrackCount")
    if tracks is not None:
        info.track_count = int(tracks)
    sr = _first(meta, "SampleRate")
    if sr is not None:
        info.sample_rate = int(sr)
    files = meta.get("AudioFiles")
    if isinstance(files, list):
        info.audio_files = [Path(str(x)).name for x in files]
    else:
        media = p / "Media" / "Audio Files"
        if media.is_dir():
            info.audio_files = sorted(x.name for x in media.iterdir() if x.is_file())
    return info


def find_bands(dirs: list[str] | None = None, limit: int = 50) -> list[BandInfo]:
    """Find .band projects (newest first) in the usual folders, two levels deep."""
    found: dict[str, Path] = {}
    for d in dirs or DEFAULT_SEARCH_DIRS:
        root = Path(d).expanduser()
        if not root.is_dir():
            continue
        try:
            for pattern in ("*.band", "*/*.band"):
                for b in root.glob(pattern):
                    if b.is_dir():
                        found[str(b.resolve())] = b
        except PermissionError:
            continue
    infos = []
    for b in found.values():
        try:
            infos.append(read_band(b))
        except (BandError, OSError):
            continue
    infos.sort(key=lambda i: i.modified, reverse=True)
    return infos[:limit]
