"""Public-domain melodies in new arrangements.

Every tune here is either a traditional folk melody or a work whose composer
died more than 70 years ago (and was published long before 1929), so the
melody is in the public domain worldwide. The arrangements, chords, bass
lines and drum parts are newly written for this library and released under
CC0. Melodies are transcribed from memory of the public-domain originals;
no modern arrangement, recording or edition was copied.
"""
from .gm import *  # noqa: F401,F403

PD = "Public domain melody; new arrangement CC0"

# ------------------------------------------------------------------ helpers


def L(name, program, style, **opts):
    return (name, program, style, opts) if opts else (name, program, style)


# ---------------------------------------------------------------- Ode to Joy
ODE_MELODY = """
F#4:1 F#4 G4 A4 | A4 G4 F#4 E4 | D4 D4 E4 F#4 | F#4:1.5 E4/2 E4:2 |
F#4:1 F#4 G4 A4 | A4 G4 F#4 E4 | D4 D4 E4 F#4 | E4:1.5 D4/2 D4:2 |
E4:1 E4 F#4 D4 | E4:1 F#4/2 G4/2 F#4:1 D4 | E4:1 F#4/2 G4/2 F#4:1 E4 | D4:1 E4 A3:2 |
F#4:1 F#4 G4 A4 | A4 G4 F#4 E4 | D4 D4 E4 F#4 | E4:1.5 D4/2 D4:2
"""
ODE_CHORDS = "D | A | D | D A | D | A | D | A D | A | D | A D | G A | D | A | D | A D"

ode = dict(
    id="ode-to-joy", title="Ode to Joy", composer="Ludwig van Beethoven", year=1824,
    source="Symphony No. 9, 4th movement (theme)", licence=PD,
    style="Uplifting orchestral pop", key="D", bpm=104, meter=(4, 4),
    melody=ODE_MELODY, chords=ODE_CHORDS, intro_bars=2,
    passes=[
        dict(lead=("Flute", FLUTE), transpose=12, layers={
            "comp": L("Piano", PIANO, "pulse4", vel=66),
            "bass": L("Cello", CELLO, "root5", low=38, high=55)}),
        dict(lead=("Violins", STRINGS), transpose=12, double=("Horns", HORN, -12), layers={
            "comp": L("Piano", PIANO, "pulse8", vel=70),
            "bass": L("Bass", FINGER_BASS, "pulse8"),
            "drums": L("Drums", KIT, "pop"),
            "pad": L("Strings Pad", SLOW_STRINGS, "pad", vel=52)}),
    ],
)

ode_synth = dict(
    id="ode-to-joy-synthwave", title="Ode to Joy (Synthwave)", composer="Ludwig van Beethoven",
    year=1824, source="Symphony No. 9 theme, remixed", licence=PD,
    style="Synthwave remix", key="D", bpm=112, meter=(4, 4),
    melody=ODE_MELODY, chords=ODE_CHORDS.replace("D | A | D | D A", "D | A | Bm | G A"), intro_bars=4,
    intro_layers={"pad": L("Synth Pad", POLY_PAD, "pad", vel=60),
                  "comp": L("Arp", SQUARE_LEAD, "arp16", vel=58, low=60, high=79, volume=80)},
    passes=[
        dict(lead=("Saw Lead", SAW_LEAD), transpose=12, lead_vel=88, layers={
            "pad": L("Synth Pad", POLY_PAD, "pad", vel=60),
            "comp": L("Arp", SQUARE_LEAD, "arp16", vel=58, low=60, high=79, volume=80),
            "bass": L("Synth Bass", SYNTH_BASS, "octave8"),
            "drums": L("Drums", ELECTRONIC_KIT, "disco")}),
        dict(lead=("Saw Lead", SAW_LEAD), transpose=12, lead_vel=96, double=("Bright Lead", SQUARE_LEAD, 12), layers={
            "pad": L("Synth Pad", POLY_PAD, "pad", vel=64),
            "comp": L("Arp", SQUARE_LEAD, "arp16", vel=60, low=60, high=79, volume=80),
            "bass": L("Synth Bass", SYNTH_BASS, "synth16"),
            "drums": L("Drums", ELECTRONIC_KIT, "four")}),
    ],
)

# ------------------------------------------------------------- Canon in D
CANON_BAR = "D A Bm F#m | G D G A"
CANON_MELODY = """
F#5:1 E5 D5 C#5 | B4 A4 B4 C#5 |
D5:1 C#5 B4 A4 | G4 F#4 G4 E4 |
D4/2 F#4/2 A4/2 G4/2 F#4/2 D4/2 F#4/2 E4/2 | D4/2 B3/2 D4/2 A4/2 G4/2 B4/2 A4/2 G4/2 |
F#5/2 D5/4 E5/4 F#5/2 D5/4 E5/4 F#5/4 F#4/4 G4/4 A4/4 B4/4 C#5/4 D5/4 E5/4 |
D5/2 B4/4 C#5/4 D5/2 D4/4 E4/4 F#4/4 G4/4 F#4/4 E4/4 F#4/4 D5/4 C#5/4 D5/4 |
B4/2 D5/4 C#5/4 B4/2 A4/4 G4/4 A4/4 G4/4 F#4/4 G4/4 A4/4 B4/4 C#5/4 D5/4 |
B4/2 D5/4 C#5/4 D5/2 C#5/4 B4/4 C#5/4 D5/4 E5/4 D5/4 C#5/4 D5/4 B4/4 C#5/4 |
F#5:1 D5/2 E5/2 F#5:1 D5/2 E5/2 | F#5/2 F#4/2 G4/2 A4/2 B4/2 C#5/2 D5/2 E5/2 |
D5:1 B4/2 C#5/2 D5:1 D4/2 E4/2 | F#4/2 G4/2 F#4/2 E4/2 F#4/2 D5/2 C#5/2 D5/2 |
B4:1 D5/2 C#5/2 B4:1 A4/2 G4/2 | A4/2 G4/2 F#4/2 G4/2 A4/2 B4/2 C#5/2 D5/2 |
B4:1 D5/2 C#5/2 D5:1 C#5/2 B4/2 | C#5/2 D5/2 E5/2 D5/2 C#5/2 D5/2 B4/2 C#5/2 |
F#5:1 E5 D5 C#5 | B4 A4 B4 C#5 |
D5:2 A4:2 | B4:2 F#4:2
"""
CANON_CHORDS = " | ".join([CANON_BAR] * 11)

canon = dict(
    id="canon-in-d", title="Canon in D", composer="Johann Pachelbel", year=1700,
    source="Canon and Gigue in D major (c. 1680-1706)", licence=PD,
    style="Piano & strings, wedding / emotional", key="D", bpm=66, meter=(4, 4),
    melody=CANON_MELODY, chords=CANON_CHORDS, intro_bars=2, intro_chords=CANON_BAR,
    intro_layers={"bass": L("Cello", CELLO, "whole", low=36, high=52)},
    passes=[
        dict(lead=("Piano", PIANO), lead_vel=84, layers={
            "bass": L("Cello", CELLO, "whole", low=36, high=52),
            "pad": L("Strings", SLOW_STRINGS, "pad", vel=44)}),
        dict(lead=("Violin", VIOLIN), transpose=0, double=("Piano", PIANO, 12), layers={
            "bass": L("Cello", CELLO, "whole", low=36, high=52),
            "pad": L("Strings", SLOW_STRINGS, "pad", vel=56),
            "comp": L("Harp", HARP, "arp16", vel=50, low=50, high=74)}),
    ],
    final="D",
)

canon_lofi = dict(
    id="canon-in-d-lofi", title="Canon in D (Lo-fi)", composer="Johann Pachelbel", year=1700,
    source="Canon in D, lo-fi remix", licence=PD, style="Lo-fi hip hop remix",
    key="D", bpm=78, meter=(4, 4), swing=0.12, swing_grid=0.25,
    melody=CANON_MELODY, chords=CANON_CHORDS.replace("D A Bm F#m | G D G A", "Dmaj7 A Bm7 F#m7 | Gmaj7 D Em7 A7"),
    intro_bars=2, intro_chords="Dmaj7 A Bm7 F#m7 | Gmaj7 D Em7 A7",
    intro_layers={"comp": L("Rhodes", EPIANO, "block", vel=60)},
    passes=[
        dict(lead=("Rhodes Lead", EPIANO), lead_vel=78, layers={
            "comp": L("Rhodes", EPIANO, "block", vel=58),
            "bass": L("Bass", FINGER_BASS, "whole", vel=84),
            "drums": L("Drums", KIT, "lofi", vel=0.85)}),
    ],
    final="Dmaj7",
)

# ------------------------------------------------------------- Greensleeves
greensleeves = dict(
    id="greensleeves", title="Greensleeves", composer="Traditional (English)", year=1580,
    source="English folk song, 16th century", licence=PD, style="Medieval / fantasy folk",
    key="Am", bpm=100, meter=(3, 4), pickup=1,
    melody="""
A4:1 | C5:2 D5:1 | E5:1.5 F5/2 E5:1 | D5:2 B4:1 | G4:1.5 A4/2 B4:1 | C5:2 A4:1 | A4:1.5 G#4/2 A4:1 |
B4:2 G#4:1 | E4:2 A4:1 | C5:2 D5:1 | E5:1.5 F5/2 E5:1 | D5:2 B4:1 | G4:1.5 A4/2 B4:1 |
C5:1.5 B4/2 A4:1 | G#4:1.5 F#4/2 G#4:1 | A4:3 | A4:3 |
G5:3 | G5:1.5 F#5/2 E5:1 | D5:2 B4:1 | G4:1.5 A4/2 B4:1 | C5:2 A4:1 | A4:1.5 G#4/2 A4:1 | B4:2 G#4:1 | E4:3 |
G5:3 | G5:1.5 F#5/2 E5:1 | D5:2 B4:1 | G4:1.5 A4/2 B4:1 | C5:1.5 B4/2 A4:1 | G#4:1.5 F#4/2 G#4:1 | A4:3 | A4:2
""",
    chords="Am | C | G | Em | Am | Am | E | E | Am | C | G | Em | F | E | Am | Am | "
           "C | C | G | Em | Am | Am | E | E | C | C | G | Em | F | E | Am | Am",
    intro_bars=2,
    passes=[
        dict(lead=("Recorder", RECORDER), transpose=0, layers={
            "comp": L("Nylon Guitar", NYLON_GUITAR, "arp8", vel=62, low=45, high=69),
            "bass": L("Cello", CELLO, "waltz", low=33, high=50)}),
        dict(lead=("Violin", VIOLIN), transpose=0, layers={
            "comp": L("Harp", HARP, "arp8", vel=60, low=48, high=74),
            "pad": L("Strings", SLOW_STRINGS, "pad", vel=48),
            "bass": L("Cello", CELLO, "waltz", low=33, high=50),
            "drums": L("Frame Drum", BRUSH_KIT, "waltz_brush", vel=0.8)}),
    ],
    final="Am",
)

# ------------------------------------------------------------ Amazing Grace
amazing = dict(
    id="amazing-grace", title="Amazing Grace", composer="Traditional (tune 'New Britain')", year=1829,
    source="American hymn tune, words John Newton (1779)", licence=PD, style="Hymn / emotional",
    key="G", bpm=76, meter=(3, 4), pickup=1,
    melody="""
D4:1 | G4:2 B4/2 G4/2 | B4:2 A4:1 | G4:2 E4:1 | D4:2 D4:1 | G4:2 B4/2 G4/2 | B4:2 A4:1 | D5:3 |
D5:2 B4:1 | D5:1.5 B4/2 G4:1 | B4:2 A4:1 | G4:2 E4:1 | D4:2 D4:1 | G4:2 B4/2 G4/2 | B4:2 A4:1 | G4:3 | G4:2
""",
    chords="G | G | C | G | G | G | D | G | G | G | C | G | G | D | G | G",
    intro_bars=2, intro_chords="G | D",
    passes=[
        dict(lead=("Piano", PIANO), transpose=12, lead_vel=82, layers={
            "comp": L("Piano Chords", PIANO, "waltz", vel=54),
            "bass": L("Piano Bass", PIANO, "waltz", low=31, high=48)}),
        dict(lead=("Bagpipes", BAGPIPE), transpose=12, lead_vel=90, layers={
            "pad": L("Strings", SLOW_STRINGS, "pad", vel=56),
            "bass": L("Contrabass", CONTRABASS, "whole", low=31, high=48),
            "drums": L("Snare", ORCH_KIT, "waltz", vel=0.6)}),
        dict(lead=("Strings Lead", STRINGS), transpose=12, double=("Choir", CHOIR, 0), layers={
            "pad": L("Strings", SLOW_STRINGS, "pad", vel=58),
            "comp": L("Piano Chords", PIANO, "arp8", vel=50),
            "bass": L("Contrabass", CONTRABASS, "whole", low=31, high=48)}),
    ],
    outro_bars=2,
)

# --------------------------------------------------------- Scarborough Fair
scarborough = dict(
    id="scarborough-fair", title="Scarborough Fair", composer="Traditional (English)", year=1670,
    source="English ballad (traditional melody, not the 1966 arrangement)", licence=PD,
    style="Dark folk ballad", key="Dm", bpm=96, meter=(3, 4),
    melody="""
D4:2 D4:1 | A4:2 A4:1 | E4:1.5 F4/2 E4:1 | D4:3 | r:1 A4:1 C5:1 | D5:2 C5:1 | A4:1 B4:1 G4:1 | A4:2 D5:1 |
D5:2 D5:1 | C5:2 A4:1 | A4:1 G4:1 F4:1 | E4:1 C4:2 | D4:2 A4:1 | G4:2 F4:1 | E4:1 D4:1 C4:1 | D4:3
""",
    chords="Dm | Dm | C | Dm | Dm | F | G | Dm | Dm | F | Dm | C | Dm | C | Am | Dm",
    intro_bars=4, intro_chords="Dm | C",
    intro_layers={"comp": L("Nylon Guitar", NYLON_GUITAR, "arp8", vel=64, low=45, high=69)},
    passes=[
        dict(lead=("Flute", FLUTE), transpose=12, layers={
            "comp": L("Nylon Guitar", NYLON_GUITAR, "arp8", vel=64, low=45, high=69),
            "bass": L("Cello", CELLO, "whole", low=33, high=50)}),
        dict(lead=("Violin", VIOLIN), transpose=12, layers={
            "comp": L("Nylon Guitar", NYLON_GUITAR, "arp8", vel=60, low=45, high=69),
            "pad": L("Strings", SLOW_STRINGS, "pad", vel=50),
            "bass": L("Cello", CELLO, "waltz", low=33, high=50),
            "drums": L("Percussion", BRUSH_KIT, "waltz_brush", vel=0.7)}),
        dict(lead=("Harp Lead", HARP), transpose=12, double=("Flute", FLUTE, 12), layers={
            "comp": L("Nylon Guitar", NYLON_GUITAR, "arp8", vel=58, low=45, high=69),
            "pad": L("Strings", SLOW_STRINGS, "pad", vel=46),
            "bass": L("Cello", CELLO, "whole", low=33, high=50)}),
    ],
    outro_bars=2,
)

# --------------------------------------------------------- Brahms' Lullaby
brahms = dict(
    id="brahms-lullaby", title="Lullaby (Wiegenlied)", composer="Johannes Brahms", year=1868,
    source="Wiegenlied, Op. 49 No. 4", licence=PD, style="Music box lullaby",
    key="C", bpm=84, meter=(3, 4), pickup=1,
    melody="""
E4/2 E4/2 | G4:2 E4/2 E4/2 | G4:2 E4/2 G4/2 | C5:1 B4:1.5 A4/2 | A4:1 G4:1 D4/2 E4/2 | F4:1 D4:1 D4/2 E4/2 |
F4:2 D4/2 F4/2 | B4/2 A4/2 G4:1 B4:1 | C5:2 C4/2 C4/2 | C5:2 A4/2 F4/2 | G4:2 E4/2 C4/2 | F4:1 G4:1 A4:1 |
G4:2 C4/2 C4/2 | C5:2 A4/2 F4/2 | G4:2 E4/2 C4/2 | F4:1 E4:1 D4:1 | C4:2
""",
    chords="C | C | C | G | G7 | G7 | G | C | F | C | F | C | F | C | G7 | C",
    intro_bars=2, intro_chords="C | G7",
    passes=[
        dict(lead=("Music Box", MUSIC_BOX), transpose=12, lead_vel=80, layers={
            "comp": L("Harp", HARP, "arp8", vel=50, low=48, high=67),
            "pad": L("Soft Pad", WARM_PAD, "pad", vel=40)}),
        dict(lead=("Celesta", CELESTA), transpose=12, lead_vel=78, double=("Flute", FLUTE, 0), layers={
            "comp": L("Harp", HARP, "arp8", vel=50, low=48, high=67),
            "pad": L("Soft Pad", WARM_PAD, "pad", vel=44),
            "bass": L("Cello", CELLO, "waltz", low=36, high=50, vel=60)}),
    ],
    outro_bars=2,
)

# -------------------------------------------------- Twinkle (lo-fi lullaby)
twinkle = dict(
    id="twinkle-lofi", title="Twinkle Twinkle (Lo-fi Lullaby)", composer="Traditional (French, 'Ah! vous dirai-je, maman')",
    year=1761, source="French folk melody (1761)", licence=PD, style="Lo-fi lullaby",
    key="C", bpm=72, meter=(4, 4), swing=0.1, swing_grid=0.25,
    melody="""
C5:1 C5 G5 G5 | A5 A5 G5:2 | F5:1 F5 E5 E5 | D5 D5 C5:2 | G5:1 G5 F5 F5 | E5 E5 D5:2 |
G5:1 G5 F5 F5 | E5 E5 D5:2 | C5:1 C5 G5 G5 | A5 A5 G5:2 | F5:1 F5 E5 E5 | D5 D5 C5:2
""",
    chords="Cadd9 | Fadd9 Cadd9 | Dm7 Am7 | G7sus4 Cadd9 | Cadd9 Dm7 | Em7 G | Cadd9 Dm7 | Em7 G | "
           "Cadd9 | Fadd9 Cadd9 | Dm7 Am7 | G7sus4 Cadd9",
    intro_bars=2, intro_chords="Fadd9 | Em7",
    intro_layers={"comp": L("Rhodes", EPIANO, "lofi", vel=62), "bass": L("Bass", FINGER_BASS, "lofi", vel=80)},
    passes=[
        dict(lead=("Music Box", MUSIC_BOX), lead_vel=70, layers={
            "comp": L("Rhodes", EPIANO, "lofi", vel=60),
            "bass": L("Bass", FINGER_BASS, "lofi", vel=80),
            "drums": L("Drums", KIT, "lofi", vel=0.8)}),
        dict(lead=("Rhodes Lead", EPIANO), lead_vel=72, transpose=-12, layers={
            "comp": L("Rhodes", EPIANO, "lofi", vel=60),
            "bass": L("Bass", FINGER_BASS, "lofi", vel=80),
            "pad": L("Vinyl Pad", WARM_PAD, "pad", vel=36),
            "drums": L("Drums", KIT, "lofi2", vel=0.8)}),
    ],
    final="Cadd9", outro_bars=2,
)

# ---------------------------------------------- When the Saints Go Marching In
saints = dict(
    id="when-the-saints", title="When the Saints Go Marching In", composer="Traditional (American spiritual)",
    year=1896, source="American gospel / spiritual", licence=PD, style="Dixieland / New Orleans",
    key="C", bpm=126, meter=(4, 4), swing=0.16,
    melody="""
r:1 C4:1 E4 F4 | G4:4 | r:1 C4:1 E4 F4 | G4:4 | r:1 C4:1 E4 F4 | G4:2 E4:2 | C4:2 E4:2 | D4:4 |
r:1 E4:1 E4 D4 | C4:3 C4:1 | E4:2 G4:2 | G4:1 F4:3 | r:2 E4:1 F4:1 | G4:2 E4:2 | C4:2 D4:2 | C4:4
""",
    chords="C | C | C | C | C | C | C | G7 | C | C | C7 | F | C | C | C G7 | C",
    intro_bars=2, intro_chords="C G7",
    passes=[
        dict(lead=("Trumpet", TRUMPET), transpose=12, layers={
            "comp": L("Piano", PIANO, "oompah", vel=70),
            "bass": L("Tuba", TUBA, "oompah", low=28, high=46),
            "drums": L("Drums", KIT, "shuffle", vel=0.8)}),
        dict(lead=("Clarinet", CLARINET), transpose=12, double=("Trombone", TROMBONE, 0), layers={
            "comp": L("Piano", PIANO, "oompah", vel=70),
            "bass": L("Tuba", TUBA, "oompah", low=28, high=46),
            "drums": L("Drums", KIT, "shuffle", vel=0.9)}),
        dict(lead=("Trumpet", TRUMPET), transpose=12, lead_vel=104, double=("Clarinet", CLARINET, 12), layers={
            "comp": L("Piano", PIANO, "oompah", vel=74),
            "bass": L("Tuba", TUBA, "oompah", low=28, high=46),
            "drums": L("Drums", KIT, "shuffle", vel=1.0)}),
    ],
)

# ------------------------------------------------------------ Auld Lang Syne
auld = dict(
    id="auld-lang-syne", title="Auld Lang Syne", composer="Traditional (Scottish)", year=1788,
    source="Scottish folk song, words Robert Burns (1788)", licence=PD, style="Warm piano & strings",
    key="F", bpm=80, meter=(4, 4), pickup=1,
    melody="""
C4:1 | F4:1.5 F4/2 F4:1 A4:1 | G4:1.5 F4/2 G4:1 A4/2 G4/2 | F4:1.5 F4/2 A4:1 C5:1 | D5:3 D5:1 |
C5:1.5 A4/2 A4:1 F4:1 | G4:1.5 F4/2 G4:1 A4/2 G4/2 | F4:1.5 D4/2 D4:1 C4:1 | F4:3 D5:1 |
C5:1.5 A4/2 A4:1 F4:1 | G4:1.5 F4/2 G4:1 D5:1 | C5:1.5 A4/2 A4:1 C5:1 | D5:3 F5:1 |
C5:1.5 A4/2 A4:1 F4:1 | G4:1.5 F4/2 G4:1 A4/2 G4/2 | F4:1.5 D4/2 D4:1 C4:1 | F4:3
""",
    chords="F | C | F | Bb | F | C | Bb C | F | F | C | F | Bb | F | C | Bb C | F",
    intro_bars=2, intro_chords="F | C",
    passes=[
        dict(lead=("Piano", PIANO), transpose=12, lead_vel=82, layers={
            "comp": L("Piano Chords", PIANO, "halves", vel=56),
            "bass": L("Cello", CELLO, "whole", low=33, high=50, vel=70)}),
        dict(lead=("Strings Lead", STRINGS), transpose=12, double=("Piano", PIANO, 12), layers={
            "comp": L("Piano Chords", PIANO, "arp8", vel=54),
            "pad": L("Strings", SLOW_STRINGS, "pad", vel=54),
            "bass": L("Cello", CELLO, "root5", low=33, high=50, vel=74),
            "drums": L("Brushes", BRUSH_KIT, "brush", vel=0.7)}),
    ],
    outro_bars=2,
)

# ------------------------------------------------------------- Jingle Bells
jingle = dict(
    id="jingle-bells", title="Jingle Bells", composer="James Lord Pierpont", year=1857,
    source="'One Horse Open Sleigh' (1857)", licence=PD, style="Festive / Christmas",
    key="C", bpm=128, meter=(4, 4),
    melody="""
G4:1 E5 D5 C5 | G4:3 G4/2 G4/2 | G4:1 E5 D5 C5 | A4:4 | A4:1 F5 E5 D5 | B4:4 | G5:1 G5 F5 D5 | E5:4 |
G4:1 E5 D5 C5 | G4:4 | G4:1 E5 D5 C5 | A4:3 A4:1 | A4:1 F5 E5 D5 | G5:1 G5 G5 G5 | A5:1 G5 F5 D5 | C5:2 G5:2 |
E5:1 E5 E5:2 | E5:1 E5 E5:2 | E5:1 G5 C5:1.5 D5/2 | E5:4 | F5:1 F5 F5:1.5 F5/2 | F5:1 E5 E5 E5/2 E5/2 |
E5:1 D5 D5 E5 | D5:2 G5:2 | E5:1 E5 E5:2 | E5:1 E5 E5:2 | E5:1 G5 C5:1.5 D5/2 | E5:4 |
F5:1 F5 F5 F5 | F5:1 E5 E5 E5/2 E5/2 | G5:1 G5 F5 D5 | C5:4
""",
    chords="C | C | C | F | Dm | G | G7 | C | C | C | C | F | Dm | G | G7 | C | "
           "C | C | C | C | F | C | D7 | G7 | C | C | C | C | F | C | G7 | C",
    intro_bars=2, intro_chords="C | G7",
    passes=[
        dict(lead=("Glockenspiel", GLOCKENSPIEL), lead_vel=84, layers={
            "comp": L("Piano", PIANO, "pulse4", vel=64),
            "bass": L("Upright Bass", UPRIGHT_BASS, "root5"),
            "drums": L("Sleigh Bells & Drums", KIT, "claps", vel=0.8)}),
        dict(lead=("Brass", BRASS), lead_vel=92, double=("Glockenspiel", GLOCKENSPIEL, 12), layers={
            "comp": L("Piano", PIANO, "pulse8", vel=66),
            "pad": L("Strings", STRINGS, "pad", vel=54),
            "bass": L("Upright Bass", UPRIGHT_BASS, "walk"),
            "drums": L("Sleigh Bells & Drums", KIT, "claps", vel=1.0)}),
    ],
)

# ---------------------------------------------------------- Drunken Sailor
SAILOR = """
A4:1 A4/2 A4/2 A4:1 A4/2 A4/2 | A4:1 D4 F4 A4 | G4:1 G4/2 G4/2 G4:1 G4/2 G4/2 | G4:1 C4 E4 G4 |
A4:1 A4/2 A4/2 A4:1 A4/2 A4/2 | A4:1 B4 C5 D5 | C5:1 A4 G4 E4 | D4:2 D4:2 |
A4:2 A4:2 | A4:1 D4 F4 A4 | G4:2 G4:2 | G4:1 C4 E4 G4 | A4:2 A4:2 | A4:1 B4 C5 D5 | C5:1 A4 G4 E4 | D4:2 D4:2
"""
sailor = dict(
    id="drunken-sailor", title="Drunken Sailor", composer="Traditional (sea shanty)", year=1839,
    source="Sea shanty, 19th century", licence=PD, style="Sea shanty / pirate party",
    key="Dm", bpm=118, meter=(4, 4),
    melody=SAILOR, chords="Dm | Dm | C | C | Dm | Dm | C | Dm | Dm | Dm | C | C | Dm | Dm | C | Dm",
    intro_bars=2, intro_chords="Dm | C",
    intro_layers={"drums": L("Drums", KIT, "shanty", vel=0.8)},
    passes=[
        dict(lead=("Accordion", ACCORDION), transpose=0, layers={
            "comp": L("Guitar", STEEL_GUITAR, "strum", vel=62),
            "bass": L("Bass", UPRIGHT_BASS, "oompah", low=33, high=50),
            "drums": L("Drums", KIT, "shanty", vel=0.85)}),
        dict(lead=("Fiddle", FIDDLE), transpose=12, double=("Accordion", ACCORDION, -12), layers={
            "comp": L("Guitar", STEEL_GUITAR, "strum", vel=64),
            "bass": L("Bass", UPRIGHT_BASS, "oompah", low=33, high=50),
            "drums": L("Drums", KIT, "shanty", vel=0.95)}, tempo_after=126),
        dict(lead=("Tin Whistle", WHISTLE), transpose=12, double=("Fiddle", FIDDLE, 0), layers={
            "comp": L("Guitar", STEEL_GUITAR, "strum", vel=66),
            "pad": L("Accordion Chords", ACCORDION, "offbeat", vel=60),
            "bass": L("Bass", UPRIGHT_BASS, "oompah", low=33, high=50),
            "drums": L("Drums", KIT, "shanty", vel=1.05)}, tempo_after=134),
    ],
)

# ----------------------------------------------------------- Minuet in G
minuet = dict(
    id="minuet-in-g", title="Minuet in G", composer="Christian Petzold (attr. J. S. Bach)", year=1725,
    source="Notebook for Anna Magdalena Bach, BWV Anh. 114", licence=PD, style="Baroque / elegant",
    key="G", bpm=112, meter=(3, 4),
    melody="""
D5:1 G4/2 A4/2 B4/2 C5/2 | D5:1 G4:1 G4:1 | E5:1 C5/2 D5/2 E5/2 F#5/2 | G5:1 G4:1 G4:1 |
C5:1 D5/2 C5/2 B4/2 A4/2 | B4:1 C5/2 B4/2 A4/2 G4/2 | F#4:1 G4/2 A4/2 B4/2 G4/2 | A4:3 |
D5:1 G4/2 A4/2 B4/2 C5/2 | D5:1 G4:1 G4:1 | E5:1 C5/2 D5/2 E5/2 F#5/2 | G5:1 G4:1 G4:1 |
C5:1 D5/2 C5/2 B4/2 A4/2 | B4:1 C5/2 B4/2 A4/2 G4/2 | A4:1 B4/2 A4/2 G4/2 F#4/2 | G4:3
""",
    chords="G | G | C | G | Am | G | D | D | G | G | C | G | Am | G | D7 | G",
    intro_bars=0,
    passes=[
        dict(lead=("Harpsichord", HARPSICHORD), layers={
            "bass": L("Harpsichord Bass", HARPSICHORD, "waltz", low=36, high=55, vel=70)}),
        dict(lead=("Violin", VIOLIN), layers={
            "comp": L("Viola", VIOLA, "waltz", vel=56, low=55, high=72, max_notes=2),
            "bass": L("Cello", CELLO, "waltz", low=36, high=55, vel=70)}),
        dict(lead=("Harpsichord", HARPSICHORD), double=("Flute", FLUTE, 12), layers={
            "comp": L("Viola", VIOLA, "waltz", vel=52, low=55, high=72, max_notes=2),
            "bass": L("Cello", CELLO, "waltz", low=36, high=55, vel=70)}),
    ],
)

# ------------------------------------------- In the Hall of the Mountain King
MK_A = ("B3/2 C#4/2 D4/2 E4/2 F#4/2 D4/2 F#4:1 | E#4/2 C#4/2 E#4:1 E4/2 C4/2 E4:1 | "
        "B3/2 C#4/2 D4/2 E4/2 F#4/2 D4/2 F#4/2 B4/2 | A4/2 F#4/2 D4/2 F#4/2 A4:2")
MK_B = ("F#4/2 G#4/2 A#4/2 B4/2 C#5/2 A#4/2 C#5:1 | D5/2 A#4/2 D5:1 C#5/2 A#4/2 C#5:1 | "
        "F#4/2 G#4/2 A#4/2 B4/2 C#5/2 A#4/2 C#5:1 | D5/2 A#4/2 D5:1 C#5:2")
MK_CHORDS = "Bm | C# C | Bm | D F# | F# | Bm F# | F# | Bm F# | Bm | C# C | Bm | D F#"
mountain_king = dict(
    id="hall-of-the-mountain-king", title="In the Hall of the Mountain King", composer="Edvard Grieg",
    year=1875, source="Peer Gynt, Op. 23", licence=PD, style="Cinematic build-up / accelerando",
    key="Bm", bpm=96, meter=(4, 4),
    melody=" | ".join([MK_A, MK_B, MK_A]), chords=MK_CHORDS, intro_bars=1, intro_chords="Bm",
    intro_layers={"bass": L("Pizzicato Bass", PIZZICATO, "root5", low=35, high=47)},
    passes=[
        dict(lead=("Bassoon", BASSOON), lead_vel=80, layers={
            "bass": L("Pizzicato Bass", PIZZICATO, "root5", low=35, high=47, vel=74)}, tempo_after=112),
        dict(lead=("Pizzicato Strings", PIZZICATO), transpose=12, double=("Clarinet", CLARINET, 0), layers={
            "bass": L("Pizzicato Bass", PIZZICATO, "pulse8", low=35, high=47, vel=80),
            "drums": L("Timpani & Drums", ORCH_KIT, "cinematic", vel=0.7)}, tempo_after=132),
        dict(lead=("Strings", STRINGS), transpose=12, double=("Horns", HORN, 0), layers={
            "bass": L("Contrabass", CONTRABASS, "pulse8", low=35, high=47, vel=90),
            "comp": L("Brass Stabs", BRASS, "pulse4", vel=70, low=50, high=66),
            "drums": L("Timpani & Drums", ORCH_KIT, "epic", vel=0.9)}, tempo_after=156),
        dict(lead=("Strings", STRINGS), transpose=12, lead_vel=110, double=("Brass Lead", BRASS, 0), layers={
            "bass": L("Contrabass", CONTRABASS, "pulse8", low=35, high=47, vel=100),
            "comp": L("Brass Stabs", BRASS, "pulse8", vel=80, low=50, high=66),
            "pad": L("Choir", CHOIR, "pad", vel=70),
            "drums": L("Timpani & Drums", ORCH_KIT, "epic", vel=1.1)}),
    ],
    final="Bm", outro_bars=1,
)

mountain_trap = dict(
    id="hall-of-the-mountain-king-trap", title="Mountain King (Trap Remix)", composer="Edvard Grieg",
    year=1875, source="Peer Gynt theme, trap remix", licence=PD, style="Trap / dark hip hop",
    key="Bm", bpm=140, meter=(4, 4),
    melody=" | ".join([MK_A, MK_B, MK_A]), chords=MK_CHORDS.replace("C# C", "Bm").replace("F# | Bm F#", "F#m | Bm F#m"),
    intro_bars=2, intro_chords="Bm | Bm",
    intro_layers={"pad": L("Dark Pad", HALO_PAD, "pad", vel=56)},
    passes=[
        dict(lead=("Bells", BELLS), transpose=12, lead_vel=80, layers={
            "pad": L("Dark Pad", HALO_PAD, "pad", vel=56),
            "drums": L("808 Drums", KIT_808, "trap", vel=0.9),
            "bass": L("808 Bass", SYNTH_BASS2, "808", low=30, high=42)}),
        dict(lead=("Pluck Lead", PIZZICATO), transpose=12, double=("Bells", BELLS, 12), layers={
            "pad": L("Dark Pad", HALO_PAD, "pad", vel=56),
            "drums": L("808 Drums", KIT_808, "trap2", vel=1.0),
            "bass": L("808 Bass", SYNTH_BASS2, "808", low=30, high=42)}),
        dict(lead=("Brass Lead", SYNTH_BRASS), transpose=0, double=("Bells", BELLS, 24), layers={
            "pad": L("Dark Pad", HALO_PAD, "pad", vel=60),
            "comp": L("Choir", CHOIR, "pad", vel=58),
            "drums": L("808 Drums", KIT_808, "trap2", vel=1.05),
            "bass": L("808 Bass", SYNTH_BASS2, "808", low=30, high=42)}),
    ],
    final="Bm",
)

# --------------------------------------------- William Tell Overture (finale)
WT = ("E4/4 E4/4 E4/2 E4/4 E4/4 E4/2 | E4/4 E4/4 A4/2 B4/2 C#5/2 | E4/4 E4/4 E4/2 E4/4 E4/4 E4/2 | "
      "E4/4 E4/4 A4/2 C#5/4 C#5/4 B4/2 | E4/4 E4/4 E4/2 E4/4 E4/4 E4/2 | E4/4 E4/4 A4/2 B4/2 C#5/2 | "
      "A4/4 A4/4 C#5/2 B4/4 B4/4 G#4/2 | A4:1 A4/2 r/2")
WT_B = ("C#5/4 C#5/4 C#5/2 C#5/4 C#5/4 C#5/2 | C#5/4 C#5/4 F#5/2 E5/2 D5/2 | B4/4 B4/4 B4/2 B4/4 B4/4 B4/2 | "
        "B4/4 B4/4 E5/2 D5/2 C#5/2 | A4/4 A4/4 A4/2 A4/4 A4/4 A4/2 | A4/4 A4/4 D5/2 C#5/2 B4/2 | "
        "G#4/4 A4/4 B4/2 E4/2 G#4/2 | A4:1 r:1")
WT_CHORDS = "A | A | A | A E | A | A | A E | A"
william_tell = dict(
    id="william-tell-galop", title="William Tell Overture (Galop)", composer="Gioachino Rossini", year=1829,
    source="Guillaume Tell overture, final galop", licence=PD, style="Chase / comedy / fast",
    key="A", bpm=150, meter=(2, 4),
    melody=" | ".join([WT, WT_B, WT]),
    chords=" | ".join([WT_CHORDS, "F#m | D | E | E | A | D | E | A", WT_CHORDS]), intro_bars=2, intro_chords="A | E",
    intro_layers={"drums": L("Drums", ORCH_KIT, "galop", vel=0.9)},
    passes=[
        dict(lead=("Trumpet", TRUMPET), transpose=12, layers={
            "comp": L("Strings", STRINGS, "oompah", vel=64),
            "bass": L("Tuba", TUBA, "oompah", low=28, high=45),
            "drums": L("Drums", ORCH_KIT, "galop", vel=0.9)}),
        dict(lead=("Violins", STRINGS), transpose=12, double=("Flute", FLUTE, 12), layers={
            "comp": L("Horns", HORN, "oompah", vel=64),
            "bass": L("Tuba", TUBA, "oompah", low=28, high=45),
            "drums": L("Drums", ORCH_KIT, "galop", vel=1.0)}),
        dict(lead=("Trumpet", TRUMPET), transpose=12, double=("Violins", STRINGS, 12), layers={
            "comp": L("Strings", STRINGS, "oompah", vel=70),
            "bass": L("Tuba", TUBA, "oompah", low=28, high=45),
            "drums": L("Drums", ORCH_KIT, "polka", vel=1.1)}),
    ],
    outro_bars=1,
)

# ---------------------------------------------------------- The Entertainer
ENT = """
D5/4 D#5/4 | E5/4 C6/2 E5/4 C6/2 E5/4 C6:1.25 r/4 C6/4 D6/4 D#6/4 | E6/4 C6/4 D6/4 E6/2 B5/4 D6/2 |
C6:1.5 D5/4 D#5/4 | E5/4 C6/2 E5/4 C6/2 E5/4 C6:1.25 r/4 A5/4 G5/4 F#5/4 |
A5/4 C6/4 E6/2 D6/4 C6/4 A5/4 D6/4 | D6:1.5 D5/4 D#5/4 |
E5/4 C6/2 E5/4 C6/2 E5/4 C6:1.25 r/4 C6/4 D6/4 D#6/4 | E6/4 C6/4 D6/4 E6/2 B5/4 D6/2 |
C6:1.5 C6/4 D6/4 | E6/4 C6/4 D6/4 E6/4 C6/4 D6/4 C6/4 E6/4 | C6/4 D6/4 E6/4 C6/4 D6/4 C6/4 E6/4 C6/4 |
D6/4 E6/4 B5/4 D6/2 C6:0.75 | C6:1.5
"""
entertainer = dict(
    id="the-entertainer", title="The Entertainer", composer="Scott Joplin", year=1902,
    source="The Entertainer, a ragtime two-step (1902)", licence=PD, style="Ragtime piano / silent film",
    key="C", bpm=76, meter=(2, 4), pickup=0.5,
    melody=ENT, chords="C | C | C G7 | C | C | C D7 | D7 | G G7 | C | C | C G7 | C | C | C | G7 | C",
    intro_bars=0,
    passes=[
        dict(lead=("Piano Right Hand", PIANO), transpose=-12, lead_vel=88, legato=0.85, layers={
            "comp": L("Piano Left Hand", PIANO, "ragtime", vel=60, low=52, high=67),
            "bass": L("Piano Left Hand Bass", PIANO, "oompah", low=31, high=48, vel=78)}),
        dict(lead=("Honky-tonk Piano", HONKY_TONK), transpose=-12, lead_vel=88, legato=0.85, layers={
            "comp": L("Piano Left Hand", PIANO, "ragtime", vel=60, low=52, high=67),
            "bass": L("Piano Left Hand Bass", PIANO, "oompah", low=31, high=48, vel=78),
            "drums": L("Brushes", BRUSH_KIT, "polka", vel=0.55)}),
        dict(lead=("Piano Right Hand", PIANO), transpose=0, lead_vel=84, legato=0.85, layers={
            "comp": L("Piano Left Hand", PIANO, "ragtime", vel=58, low=52, high=67),
            "bass": L("Piano Left Hand Bass", PIANO, "oompah", low=31, high=48, vel=76),
            "drums": L("Brushes", BRUSH_KIT, "polka", vel=0.5)}),
    ],
    outro_bars=1,
)

# ---------------------------------------------------------------- Für Elise
_FE_A = ("E5/4 D#5/4 E5/4 B4/4 D5/4 C5/4 | A4/2 r/4 C4/4 E4/4 A4/4 | B4/2 r/4 E4/4 G#4/4 B4/4 | "
         "C5/2 r/4 E4/4 E5/4 D#5/4 | E5/4 D#5/4 E5/4 B4/4 D5/4 C5/4 | A4/2 r/4 C4/4 E4/4 A4/4 | "
         "B4/2 r/4 E4/4 C5/4 B4/4")
_FE_B = ("E5:0.75 G4/4 F5/4 E5/4 | D5:0.75 F4/4 E5/4 D5/4 | C5:0.75 E4/4 D5/4 C5/4 | "
         "B4/2 r/4 E4/4 E5/4 r/4 | r/4 E5/4 E6/4 r/4 r/4 D#5/4 | E5/4 r/4 r/4 D#5/4 E5/4 D#5/4")
_AM, _E, _R = "A2/4 E3/4 A3/4 r:0.75", "E2/4 E3/4 G#3/4 r:0.75", "r:1.5"
_FE_LA = " | ".join([_R, _AM, _E, _AM, _R, _AM, _E])
_FE_LB = " | ".join(["C3/4 G3/4 C4/4 r:0.75", "G2/4 G3/4 B3/4 r:0.75", _AM, "E2/4 E3/4 E4/4 r:0.75", _R, _R])
fur_elise = dict(
    id="fur-elise", title="Für Elise", composer="Ludwig van Beethoven", year=1810,
    source="Bagatelle No. 25 in A minor, WoO 59 (main theme)", licence=PD, style="Solo piano",
    key="Am", bpm=66, meter=(3, 8), legato=1.0, humanize=True,
    voices=[
        ("Piano Right Hand", PIANO,
         "E5/4 D#5/4 | " + _FE_A + " | A4/2 r/2 E5/4 D#5/4 | " + _FE_A +
         " | A4/2 r/4 B4/4 C5/4 D5/4 | " + _FE_B + " | " + _FE_A + " | A4:1", 82),
        ("Piano Left Hand", PIANO,
         "r/2 | " + _FE_LA + " | " + _AM + " | " + _FE_LA + " | " + _AM + " | " + _FE_LB + " | " + _FE_LA +
         " | A2+A3:1", 66),
    ],
)

# ----------------------------------------------------------- Gymnopédie No. 1
_G_BAR, _D_BAR = "G2:1 B3+D4+F#4:2", "D2:1 A3+C#4+F#4:2"
_GYM_LH = " | ".join([_G_BAR, _D_BAR] * 19)
_P1 = "r:1 F#5:1 A5:1 | G5:1 F#5:1 C#5:1 | B4:1 C#5:1 D5:1 | A4:3 | F#4:12"
_P2 = "r:1 F#5:1 A5:1 | G5:1 F#5:1 C#5:1 | B4:1 C#5:1 D5:1 | A4:3 | C#5:3 | F#5:3 | E5:6"
_P2_END = "r:1 F#5:1 A5:1 | G5:1 F#5:1 C#5:1 | B4:1 C#5:1 D5:1 | A4:3 | C#5:3 | F#5:3 | E5:3 | D5:3 | D5:6"
gymnopedie = dict(
    id="gymnopedie-no-1", title="Gymnopédie No. 1", composer="Erik Satie", year=1888,
    source="Trois Gymnopédies (1888), first theme", licence=PD, style="Calm piano / ambient",
    key="D", bpm=72, meter=(3, 4), legato=1.0,
    voices=[
        ("Piano Melody", PIANO, "r:12 | " + " | ".join([_P1, _P2, _P1, _P2_END]), 72),
        ("Piano Left Hand", PIANO, _GYM_LH, 54),
        ("Soft Strings", SLOW_STRINGS,
         "r:60 | " + " | ".join(["G3+B3:3", "F#3+A3:3"] * 8) + " | D3+F#3:6", 40),
    ],
)

ALL = [ode, ode_synth, canon, canon_lofi, greensleeves, amazing, scarborough, brahms, twinkle, saints,
       auld, jingle, sailor, minuet, mountain_king, mountain_trap, william_tell, entertainer, fur_elise,
       gymnopedie]
