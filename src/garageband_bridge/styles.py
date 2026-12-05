"""Ready-made drum grooves and chord progressions by genre and mood.

Grooves are step patterns in the same format as a drum track's ``pattern``
(x = hit, X = accent, . = rest), 16 steps per 4/4 bar unless noted. Progressions are
roman numerals, so they work in any key. All of these are common, generic patterns
(nobody owns a I-V-vi-IV or a backbeat).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Groove:
    name: str
    description: str
    pattern: dict[str, str]
    time_signature: tuple[int, int] = (4, 4)
    steps_per_beat: int = 4
    tempo_range: tuple[int, int] = (80, 130)


GROOVES: dict[str, Groove] = {
    g.name: g
    for g in [
        Groove("rock", "Straight rock beat, kick on 1 and 3, snare on 2 and 4",
               {"kick": "x.......x.x.....", "snare": "....X.......X...", "hihat": "x.x.x.x.x.x.x.x."}, tempo_range=(100, 140)),
        Groove("pop", "Four-on-the-floor-ish pop with a clap backbeat",
               {"kick": "x...x...x...x...", "clap": "....x.......x...", "hihat": "..x...x...x...x."}, tempo_range=(100, 125)),
        Groove("hiphop", "Laid-back boom bap",
               {"kick": "x.....x...x.....", "snare": "....X.......X...", "hihat": "x.x.x.x.x.x.x.xx"}, tempo_range=(82, 98)),
        Groove("lofi", "Lazy lo-fi groove with a late kick",
               {"kick": "x.........x.....", "snare": "....x.......x...", "hihat": "x.xxx.x.x.xxx.x."}, tempo_range=(70, 90)),
        Groove("house", "Four-on-the-floor kick with off-beat open hats",
               {"kick": "x...x...x...x...", "clap": "....x.......x...", "open_hat": "..x...x...x...x."}, tempo_range=(120, 128)),
        Groove("funk", "Busy sixteenth-note funk",
               {"kick": "x..x..x...x..x..", "snare": "....X..x.x..X...", "hihat": "xxxxxxxxxxxxxxxx"}, tempo_range=(95, 115)),
        Groove("reggae", "One-drop: kick and snare together on beat 3",
               {"kick": "........x.......", "snare": "........x.......", "hihat": "x.x.x.x.x.x.x.x."}, tempo_range=(70, 90)),
        Groove("trap", "Half-time trap with rolling hats",
               {"kick": "x......x..x.....", "snare": "........X.......", "hihat": "x.x.x.xxx.x.x.xx"}, tempo_range=(130, 160)),
        Groove("ballad", "Soft ballad with ride",
               {"kick": "x.......x.......", "snare": "........x.......", "ride": "x...x...x...x..."}, tempo_range=(60, 80)),
        Groove("waltz", "3/4 waltz: kick on 1, snare on 2 and 3",
               {"kick": "x...........", "snare": "....x...x...", "hihat": "x.x.x.x.x.x."}, time_signature=(3, 4), tempo_range=(80, 160)),
        Groove("bossa", "Bossa nova rim pattern",
               {"kick": "x..x..x.x..x..x.", "rimshot": "x..x...x..x..x..", "hihat": "x.x.x.x.x.x.x.x."}, tempo_range=(110, 140)),
        Groove("shuffle", "Blues shuffle in triplets (3 steps per beat)",
               {"kick": "x.....x.....", "snare": "...x.....x..", "hihat": "x.xx.xx.xx.x"}, steps_per_beat=3, tempo_range=(80, 120)),
    ]
}


PROGRESSIONS: dict[str, list[tuple[str, str]]] = {
    # mood -> [(roman numerals, what it sounds like)]
    "happy": [("I V vi IV", "the classic pop loop"), ("I IV V IV", "bright and simple"), ("I vi IV V", "50s doo-wop")],
    "sad": [("vi IV I V", "pop ballad, starts on the minor chord"), ("i VI III VII", "minor epic loop"), ("i iv v i", "plain minor")],
    "epic": [("i VI III VII", "cinematic minor"), ("I V vi iii IV I IV V", "Canon-style descent"), ("i VII VI V", "Andalusian cadence")],
    "chill": [("IVmaj7 iii7 ii7 Imaj7", "lo-fi descent"), ("Imaj7 vi7 ii7 V7", "soft jazz loop"), ("ii7 V7 Imaj7 Imaj7", "two-five-one")],
    "jazzy": [("ii7 V7 Imaj7 VI7", "turnaround"), ("Imaj7 vi7 ii7 V7", "rhythm changes start"), ("iii7 VI7 ii7 V7", "circle of fifths")],
    "dark": [("i bVI bII i", "Phrygian menace"), ("i iv bVI V", "harmonic minor drama"), ("i bVII bVI bVII", "rock minor")],
    "nostalgic": [("I iii IV iv", "the minor-iv tear"), ("I iii vi IV", "bittersweet"), ("IV V iii vi", "J-pop royal road")],
    "uplifting": [("IV V vi I", "rising to home"), ("I V vi IV", "anthem"), ("vi IV I V", "stadium")],
    "blues": [("I7 I7 I7 I7 IV7 IV7 I7 I7 V7 IV7 I7 V7", "12-bar blues")],
}


def suggest(mood: str) -> list[tuple[str, str]]:
    m = mood.strip().lower()
    if m not in PROGRESSIONS:
        raise KeyError(f"Unknown mood '{mood}'. Moods: {', '.join(PROGRESSIONS)}.")
    return PROGRESSIONS[m]


def groove(name: str) -> Groove:
    g = GROOVES.get(name.strip().lower())
    if g is None:
        raise KeyError(f"Unknown groove '{name}'. Grooves: {', '.join(GROOVES)}.")
    return g
