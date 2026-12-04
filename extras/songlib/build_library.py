#!/usr/bin/env python3
"""Build the whole song library: MIDI files, audio previews and an index.

    python3 build_library.py [OUT_DIR] [--no-audio]

Audio previews need `fluidsynth`, a General MIDI SoundFont and `ffmpeg`.
"""
from __future__ import annotations

import csv
import os
import shutil
import subprocess
import sys

from songlib import songs_original, songs_pd
from songlib.analyze import clash_ratio
from songlib.arrange import build
from songlib.engine import gm_name

CATEGORIES = [
    ("Classical & Folk", "Public-domain melodies in new arrangements",
     [s for s in songs_pd.ALL if "remix" not in s["source"].lower()]),
    ("Remixes", "Public-domain melodies reworked as lo-fi, synthwave and trap",
     [s for s in songs_pd.ALL if "remix" in s["source"].lower()]),
    ("Original Background Music", "New royalty-free tracks for videos, CC0",
     songs_original.ALL),
]
SOUNDFONTS = ["/usr/share/sounds/sf2/FluidR3_GM.sf2", "/usr/share/sounds/sf2/default-GM.sf2"]


def key_name(k: str) -> str:
    return f"{k[:-1]} minor" if k.endswith("m") else f"{k} major"


def safe(name: str) -> str:
    return "".join(c for c in name if c not in '/\\:*?"<>|').strip()


def render(mid: str, out_m4a: str) -> bool:
    sf = next((p for p in SOUNDFONTS if os.path.exists(p)), None)
    if not (sf and shutil.which("fluidsynth") and shutil.which("ffmpeg")):
        return False
    wav = out_m4a[:-4] + ".wav"
    subprocess.run(["fluidsynth", "-ni", "-g", "0.6", "-r", "44100", "-F", wav, sf, mid],
                   check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", "loudnorm=I=-16:TP=-1.5",
                    "-c:a", "aac", "-b:a", "160k", out_m4a], check=True)
    os.remove(wav)
    return True


def main(argv: list[str]) -> int:
    out = next((a for a in argv if not a.startswith("--")), "Claude Library")
    audio = "--no-audio" not in argv
    os.makedirs(out, exist_ok=True)
    rows = []
    n = 0
    for cat, blurb, specs in CATEGORIES:
        cdir = os.path.join(out, cat)
        os.makedirs(cdir, exist_ok=True)
        for spec in specs:
            n += 1
            song = build(spec)
            fname = safe(spec["title"])
            path = os.path.join(cdir, fname + ".mid")
            song.save(path)
            if audio:
                adir = os.path.join(out, "Audio Previews", cat)
                os.makedirs(adir, exist_ok=True)
                render(path, os.path.join(adir, fname + ".m4a"))
            secs = song.duration_seconds()
            rows.append({
                "category": cat, "title": spec["title"], "file": f"{cat}/{fname}.mid",
                "by": spec.get("composer", "Claude (original)"),
                "style": spec.get("style") or f"{spec['genre']} - {spec['mood']}",
                "key": key_name(song.key), "bpm": round(spec["bpm"]),
                "time": f"{song.beats_per_bar}/{song.beat_unit}",
                "length": f"{int(secs // 60)}:{int(secs % 60):02d}",
                "tracks": ", ".join(f"{t.name}" for t in song.tracks),
                "source": spec.get("source", "Original composition"),
                "licence": spec.get("licence", songs_original.CC0),
                "clash": round(clash_ratio(song), 3),
            })
            print(f"{n:2d} {cat:28s} {spec['title']:38s} {rows[-1]['length']}")
    with open(os.path.join(out, "songs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[k for k in rows[0] if k != "clash"], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    write_readme(out, rows)
    return 0


def write_readme(out: str, rows: list[dict]) -> None:
    lines = [
        "# Claude Library",
        "",
        f"{len(rows)} songs as multi-track MIDI files that open in GarageBand, each with named tracks",
        "(drums, bass, chords, melody) so you can swap instruments, edit notes or record over them.",
        "",
        "**How to use in GarageBand:** drag a `.mid` file onto an open GarageBand project (or use",
        "File > Open and pick the file). Every track becomes a Software Instrument track. GarageBand",
        "picks a piano for most tracks at first, so choose an instrument for each track from the Library",
        "panel. The track names tell you what was intended. The `Audio Previews` folder has a quick",
        "General MIDI rendering of every song so you can hear it before opening it.",
        "",
        "**Licence:** every melody is either public domain (traditional tunes, or composers who died",
        "more than 70 years ago) or an original composition. All arrangements and originals are",
        "released under CC0 1.0, so you can use them in videos, streams and games, commercial or not,",
        "without credit. No copyrighted song, arrangement or recording was used.",
        "",
    ]
    cats = []
    for r in rows:
        if r["category"] not in cats:
            cats.append(r["category"])
    for cat in cats:
        lines += [f"## {cat}", "", "| Song | By | Style | Key | BPM | Time | Length | Source |",
                  "|---|---|---|---|---|---|---|---|"]
        for r in rows:
            if r["category"] == cat:
                lines.append(f"| {r['title']} | {r['by']} | {r['style']} | {r['key']} | {r['bpm']} | "
                             f"{r['time']} | {r['length']} | {r['source']} |")
        lines.append("")
    lines += ["Made by Claude with a small Python generator (`songlib`), see songs.csv for the track list",
              "of every file."]
    with open(os.path.join(out, "README.md"), "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
