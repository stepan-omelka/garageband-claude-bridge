"""Original royalty-free background tracks, composed for this library (CC0).

Chord progressions are common, uncopyrightable building blocks; the melodies
are generated from a fixed seed by songlib.patterns.MelodyGen, so every build
produces the same notes.
"""
from .gm import *  # noqa: F401,F403

CC0 = "Original composition, CC0 1.0 (public domain dedication)"


def L(name, program, style, **opts):
    return (name, program, style, opts) if opts else (name, program, style)


def M(name, program, density, low, high, **opts):
    return (name, program, density, low, high, opts)


# Section helper: (name, progression key, bars, layers)
def S(name, prog, bars, *layers):
    return (name, prog, bars, list(layers))


rainy_window = dict(
    id="rainy-window", title="Rainy Window", genre="Lo-fi hip hop", mood="Calm, cozy, study",
    key="C", mode="major", bpm=80, seed=101, swing=0.12, swing_grid=0.25,
    progressions={"A": "Fmaj7 | Em7 | Dm7 | Cmaj7", "B": "Am7 | Dm7 | G7 | Cmaj7"},
    instruments={
        "drums": L("Drums", KIT, "lofi", vel=0.85), "bass": L("Bass", FINGER_BASS, "lofi", vel=84),
        "comp": L("Rhodes", EPIANO, "lofi", vel=64), "pad": L("Tape Pad", WARM_PAD, "pad", vel=34),
        "lead": M("Vibraphone", VIBES, "sparse", 67, 84, vel=78),
        "lead2": M("Flute", FLUTE, "medium", 67, 84, vel=70)},
    sections=[S("intro", "A", 4, "comp", "pad"), S("verse", "A", 8, "drums", "bass", "comp", "lead"),
              S("chorus", "B", 8, "drums", "bass", "comp", "pad", "lead2"),
              S("verse", "A", 8, "drums", "bass", "comp", "lead"),
              S("chorus", "B", 8, "drums", "bass", "comp", "pad", "lead2"), S("outro", "A", 4, "comp", "pad")],
    final="Cmaj7", outro_bars=2,
)

late_night = dict(
    id="late-night-study", title="Late Night Study", genre="Lo-fi hip hop", mood="Mellow, focused",
    key="Eb", mode="major", bpm=74, seed=202, swing=0.13, swing_grid=0.25,
    progressions={"A": "Abmaj7 | Gm7 | Fm7 | Bb7", "B": "Cm7 | Fm7 | Bb7 | Ebmaj7"},
    instruments={
        "drums": L("Drums", KIT, "lofi2", vel=0.8), "bass": L("Bass", FINGER_BASS, "lofi", vel=82),
        "comp": L("Electric Piano", EPIANO2, "lofi", vel=62), "pad": L("Strings Pad", SLOW_STRINGS, "pad", vel=30),
        "lead": M("Jazz Guitar", JAZZ_GUITAR, "sparse", 63, 80, vel=80),
        "lead2": M("Rhodes Lead", EPIANO, "medium", 67, 82, vel=72)},
    sections=[S("intro", "A", 4, "comp"), S("verse", "A", 8, "drums", "bass", "comp", "lead"),
              S("chorus", "B", 8, "drums", "bass", "comp", "pad", "lead2"),
              S("break", "A", 4, "comp", "pad"), S("verse", "A", 8, "drums", "bass", "comp", "lead"),
              S("chorus", "B", 8, "drums", "bass", "comp", "pad", "lead2"), S("outro", "A", 4, "comp", "bass")],
    final="Ebmaj7", outro_bars=2,
)

coffee_shop = dict(
    id="coffee-shop-morning", title="Coffee Shop Morning", genre="Jazz / café", mood="Warm, relaxed",
    key="F", mode="major", bpm=96, seed=303, swing=0.16,
    progressions={"A": "Fmaj7 | D7 | Gm7 | C7", "B": "Am7 D7 | Gm7 C7 | Fmaj7 | Dm7 C7"},
    instruments={
        "drums": L("Brushes", BRUSH_KIT, "brush", vel=0.8), "bass": L("Upright Bass", UPRIGHT_BASS, "walk", vel=82),
        "comp": L("Piano", PIANO, "jazz", vel=62),
        "lead": M("Alto Sax", ALTO_SAX, "medium", 62, 79, vel=84),
        "lead2": M("Vibraphone", VIBES, "medium", 65, 84, vel=78)},
    sections=[S("intro", "A", 4, "comp", "bass"), S("head", "A", 8, "drums", "bass", "comp", "lead"),
              S("bridge", "B", 8, "drums", "bass", "comp", "lead2"),
              S("head", "A", 8, "drums", "bass", "comp", "lead"), S("outro", "B", 4, "drums", "bass", "comp")],
    final="Fmaj7", outro_bars=2,
)

sunny_side = dict(
    id="sunny-side-up", title="Sunny Side Up", genre="Upbeat acoustic pop", mood="Happy, vlog, travel",
    key="C", mode="major", bpm=120, seed=404,
    progressions={"A": "C | G | Am | F", "B": "F | G | Em | Am", "C": "F | G | C | C"},
    instruments={
        "drums": L("Claps & Drums", KIT, "claps", vel=0.85), "drums2": L("Drums", KIT, "pop", vel=0.9),
        "bass": L("Bass", PICK_BASS, "root5"), "comp": L("Ukulele", NYLON_GUITAR, "strum", vel=70),
        "pad": L("Piano", PIANO, "pulse4", vel=56),
        "lead": M("Glockenspiel", GLOCKENSPIEL, "medium", 72, 88, vel=80),
        "lead2": M("Whistle", WHISTLE, "medium", 72, 86, vel=76)},
    sections=[S("intro", "A", 4, "comp", "drums"), S("verse", "A", 8, "comp", "drums", "bass", "lead"),
              S("pre", "B", 4, "comp", "drums", "bass", "pad"),
              S("chorus", "A", 8, "comp", "drums2", "bass", "pad", "lead2"),
              S("verse", "A", 8, "comp", "drums", "bass", "lead"), S("pre", "B", 4, "comp", "drums", "bass", "pad"),
              S("chorus", "A", 8, "comp", "drums2", "bass", "pad", "lead2"), S("outro", "C", 4, "comp", "drums")],
    final="C",
)

happy_steps = dict(
    id="happy-little-steps", title="Happy Little Steps", genre="Quirky / kids", mood="Playful, cute",
    key="G", mode="major", bpm=112, seed=505,
    progressions={"A": "G | Em | C | D", "B": "C | D | Bm | Em | C | D | G | G"},
    instruments={
        "drums": L("Percussion", KIT, "soft", vel=0.8), "bass": L("Bass", UPRIGHT_BASS, "root5"),
        "comp": L("Pizzicato", PIZZICATO, "offbeat", vel=66), "pad": L("Celesta", CELESTA, "arp8", vel=48),
        "lead": M("Xylophone", XYLOPHONE, "medium", 67, 86, vel=84),
        "lead2": M("Clarinet", CLARINET, "medium", 62, 79, vel=80)},
    sections=[S("intro", "A", 4, "comp", "bass"), S("A", "A", 8, "comp", "bass", "drums", "lead"),
              S("B", "B", 8, "comp", "bass", "drums", "pad", "lead2"), S("A", "A", 8, "comp", "bass", "drums", "lead"),
              S("B", "B", 8, "comp", "bass", "drums", "pad", "lead2"), S("outro", "A", 4, "comp", "pad")],
    final="G",
)

rise_above = dict(
    id="rise-above", title="Rise Above", genre="Epic cinematic", mood="Heroic, trailer, inspiring",
    key="D", mode="minor", bpm=100, seed=606,
    progressions={"A": "Dm | Bb | F | C", "B": "Bb | C | Dm | Dm", "C": "Bb | F | C | Dm"},
    instruments={
        "drums": L("Epic Drums", ORCH_KIT, "epic", vel=1.0), "drums2": L("Taiko", ORCH_KIT, "cinematic", vel=0.8),
        "bass": L("Low Strings", CONTRABASS, "pulse8", vel=92, low=26, high=45),
        "comp": L("String Ostinato", STRINGS, "arp8", vel=70, low=50, high=74),
        "pad": L("Choir", CHOIR, "pad", vel=62), "pad2": L("Brass Chords", BRASS, "halves", vel=72, low=50, high=67),
        "lead": M("French Horns", HORN, "sparse", 57, 74, vel=96),
        "lead2": M("Violins", STRINGS, "medium", 69, 86, vel=96)},
    sections=[S("intro", "A", 4, "comp", "pad"), S("build", "A", 8, "comp", "bass", "drums2", "lead"),
              S("chorus", "C", 8, "comp", "bass", "drums", "pad", "pad2", "lead2"),
              S("break", "B", 4, "pad", "comp"), S("build", "A", 8, "comp", "bass", "drums2", "lead"),
              S("chorus", "C", 8, "comp", "bass", "drums", "pad", "pad2", "lead2", "lead"),
              S("outro", "B", 4, "pad", "bass")],
    final="Dm", outro_bars=2,
)

gentle_horizon = dict(
    id="gentle-horizon", title="Gentle Horizon", genre="Inspiring corporate", mood="Hopeful, presentation",
    key="C", mode="major", bpm=104, seed=707,
    progressions={"A": "C | Am | F | G", "B": "F | C/E | Am | G", "C": "Am | F | C | G"},
    instruments={
        "drums": L("Soft Drums", KIT, "soft", vel=0.75), "drums2": L("Drums", KIT, "pop", vel=0.85),
        "bass": L("Bass", FINGER_BASS, "pulse8", vel=80), "comp": L("Piano", PIANO, "pulse8", vel=62),
        "pad": L("Strings", SLOW_STRINGS, "pad", vel=50),
        "lead": M("Bells", GLOCKENSPIEL, "sparse", 72, 88, vel=72),
        "lead2": M("Piano Lead", PIANO, "medium", 67, 84, vel=82)},
    sections=[S("intro", "A", 4, "comp"), S("verse", "A", 8, "comp", "drums", "bass", "lead"),
              S("chorus", "B", 8, "comp", "drums2", "bass", "pad", "lead2"),
              S("bridge", "C", 4, "comp", "pad"), S("chorus", "B", 8, "comp", "drums2", "bass", "pad", "lead2"),
              S("outro", "A", 4, "comp", "pad")],
    final="C", outro_bars=2,
)

neon_highway = dict(
    id="neon-highway", title="Neon Highway", genre="Synthwave / retrowave", mood="Night drive, 80s",
    key="A", mode="minor", bpm=100, seed=808,
    progressions={"A": "Am | F | C | G", "B": "F | G | Am | Am", "C": "Dm | F | Am | G"},
    instruments={
        "drums": L("Drum Machine", ELECTRONIC_KIT, "pop", vel=0.95), "bass": L("Synth Bass", SYNTH_BASS, "octave8"),
        "comp": L("Arpeggiator", SQUARE_LEAD, "arp16", vel=56, low=57, high=76, volume=78),
        "pad": L("Poly Pad", POLY_PAD, "pad", vel=58),
        "lead": M("Saw Lead", SAW_LEAD, "medium", 64, 81, vel=88),
        "lead2": M("Synth Brass", SYNTH_BRASS, "sparse", 64, 79, vel=88)},
    sections=[S("intro", "A", 4, "pad", "comp"), S("verse", "A", 8, "pad", "comp", "bass", "drums", "lead"),
              S("chorus", "B", 8, "pad", "comp", "bass", "drums", "lead2"),
              S("bridge", "C", 8, "pad", "bass", "lead"),
              S("chorus", "B", 8, "pad", "comp", "bass", "drums", "lead2"), S("outro", "A", 4, "pad", "comp")],
    final="Am", outro_bars=2,
)

pixel_quest = dict(
    id="pixel-quest", title="Pixel Quest", genre="Chiptune / 8-bit", mood="Retro game, adventure",
    key="C", mode="major", bpm=144, seed=909,
    progressions={"A": "C | Am | F | G", "B": "F | G | Em | Am", "C": "Dm | G | C | C"},
    instruments={
        "drums": L("Chip Drums", ELECTRONIC_KIT, "chip", vel=0.9), "bass": L("Chip Bass", SYNTH_BASS2, "octave8"),
        "comp": L("Chip Arp", SQUARE_LEAD, "arp16", vel=48, low=60, high=79, volume=70),
        "lead": M("Square Lead", SQUARE_LEAD, "busy", 67, 88, vel=90),
        "lead2": M("Square Lead 2", CALLIOPE, "medium", 67, 86, vel=88)},
    sections=[S("intro", "C", 4, "comp", "bass"), S("A", "A", 8, "comp", "bass", "drums", "lead"),
              S("B", "B", 8, "comp", "bass", "drums", "lead2"), S("A", "A", 8, "comp", "bass", "drums", "lead"),
              S("B", "B", 8, "comp", "bass", "drums", "lead2"), S("end", "C", 4, "comp", "bass", "drums", "lead")],
    final="C",
)

island_breeze = dict(
    id="island-breeze", title="Island Breeze", genre="Tropical house", mood="Summer, beach, chill",
    key="G", mode="major", bpm=104, seed=1010,
    progressions={"A": "Em | C | G | D", "B": "C | D | Em | Em"},
    instruments={
        "drums": L("Drums", KIT, "tropical", vel=0.85), "bass": L("Synth Bass", SYNTH_BASS, "tropical"),
        "comp": L("Marimba", MARIMBA, "offbeat", vel=70), "pad": L("Warm Pad", WARM_PAD, "pad", vel=44),
        "lead": M("Steel Drums", STEEL_DRUMS, "medium", 67, 84, vel=84),
        "lead2": M("Pan Flute", PAN_FLUTE, "sparse", 67, 84, vel=82)},
    sections=[S("intro", "A", 4, "comp", "pad"), S("verse", "A", 8, "comp", "bass", "drums", "lead2"),
              S("drop", "A", 8, "comp", "bass", "drums", "pad", "lead"),
              S("break", "B", 4, "pad", "lead2"), S("drop", "A", 8, "comp", "bass", "drums", "pad", "lead"),
              S("outro", "B", 4, "comp", "pad")],
    final="Em", outro_bars=2,
)

dusty_road = dict(
    id="dusty-road", title="Dusty Road", genre="Acoustic folk / country", mood="Road trip, warm, rustic",
    key="G", mode="major", bpm=96, seed=1111,
    progressions={"A": "G | C | G | D", "B": "C | G | Em | D"},
    instruments={
        "drums": L("Drums", KIT, "shuffle", vel=0.7), "bass": L("Upright Bass", UPRIGHT_BASS, "root5"),
        "comp": L("Acoustic Guitar", STEEL_GUITAR, "strum", vel=66), "pad": L("Banjo", BANJO, "arp8", vel=56),
        "lead": M("Harmonica", HARMONICA, "medium", 62, 79, vel=80),
        "lead2": M("Fiddle", FIDDLE, "medium", 67, 84, vel=82)},
    sections=[S("intro", "A", 4, "comp"), S("verse", "A", 8, "comp", "bass", "drums", "lead"),
              S("chorus", "B", 8, "comp", "bass", "drums", "pad", "lead2"),
              S("verse", "A", 8, "comp", "bass", "drums", "lead"), S("chorus", "B", 8, "comp", "bass", "drums", "pad", "lead2"),
              S("outro", "A", 4, "comp", "pad")],
    final="G",
)

midnight_trap = dict(
    id="midnight-trap", title="Midnight Trap", genre="Trap / hip hop beat", mood="Dark, confident",
    key="C", mode="minor", bpm=140, seed=1212,
    progressions={"A": "Cm | Ab | Fm | G", "B": "Ab | Bb | Cm | Cm"},
    instruments={
        "drums": L("808 Drums", KIT_808, "trap", vel=0.95), "drums2": L("808 Drums", KIT_808, "trap2", vel=1.0),
        "bass": L("808 Bass", SYNTH_BASS2, "808", low=30, high=42),
        "pad": L("Dark Pad", HALO_PAD, "pad", vel=54), "comp": L("Choir", CHOIR, "pad", vel=48),
        "lead": M("Bells", BELLS, "sparse", 67, 84, vel=78),
        "lead2": M("Pluck", PIZZICATO, "medium", 67, 84, vel=86)},
    sections=[S("intro", "A", 4, "pad", "lead"), S("hook", "A", 8, "pad", "drums", "bass", "lead"),
              S("verse", "B", 8, "pad", "drums2", "bass", "lead2"), S("hook", "A", 8, "pad", "comp", "drums", "bass", "lead"),
              S("outro", "A", 4, "pad", "lead")],
    final="Cm",
)

funky_monday = dict(
    id="funky-monday", title="Funky Monday", genre="Funk", mood="Groovy, energetic, confident",
    key="E", mode="dorian", bpm=106, seed=1313,
    progressions={"A": "Em7 | A7 | Em7 | A7", "B": "Cmaj7 | Bm7 | Am7 | B7"},
    instruments={
        "drums": L("Drums", KIT, "funk", vel=0.95), "bass": L("Slap Bass", SLAP_BASS, "funk"),
        "comp": L("Clavinet", CLAV, "jazz", vel=74, low=55, high=72),
        "pad": L("Organ", ORGAN, "pad", vel=46),
        "lead": M("Brass Section", BRASS, "medium", 62, 79, vel=92),
        "lead2": M("Tenor Sax", TENOR_SAX, "busy", 58, 77, vel=86)},
    sections=[S("intro", "A", 4, "drums", "bass"), S("groove", "A", 8, "drums", "bass", "comp", "lead"),
              S("bridge", "B", 8, "drums", "bass", "comp", "pad", "lead2"),
              S("groove", "A", 8, "drums", "bass", "comp", "lead"), S("solo", "A", 8, "drums", "bass", "comp", "pad", "lead2"),
              S("outro", "A", 4, "drums", "bass", "comp")],
    final="Em7",
)

floating = dict(
    id="floating", title="Floating", genre="Ambient", mood="Meditation, sleep, space",
    key="D", mode="major", bpm=60, seed=1414,
    progressions={"A": "Dadd9 | G | Bm7 | G", "B": "Em7 | G | D | Asus4 A"},
    instruments={
        "pad": L("Halo Pad", HALO_PAD, "pad", vel=56), "pad2": L("Strings", SLOW_STRINGS, "pad", vel=40),
        "comp": L("Kalimba", KALIMBA, "arp8", vel=46, low=60, high=81),
        "bass": L("Drone", WARM_PAD, "drone", vel=60, low=26, high=40),
        "lead": M("Flute", FLUTE, "sparse", 69, 86, vel=64)},
    sections=[S("intro", "A", 4, "pad", "bass"), S("A", "A", 8, "pad", "bass", "comp"),
              S("B", "B", 8, "pad", "pad2", "bass", "comp", "lead"), S("A", "A", 8, "pad", "bass", "comp", "lead"),
              S("outro", "A", 4, "pad", "pad2")],
    final="Dadd9", outro_bars=4,
)

thinking_cap = dict(
    id="thinking-cap", title="Thinking Cap", genre="Quirky explainer", mood="Curious, light, tutorial",
    key="F", mode="major", bpm=116, seed=1515,
    progressions={"A": "F | Dm | Bb | C", "B": "Gm | C | F | Dm | Gm | C | F | F"},
    instruments={
        "drums": L("Light Drums", KIT, "soft", vel=0.8), "bass": L("Bassoon", BASSOON, "root5", low=34, high=52, vel=80),
        "comp": L("Pizzicato Strings", PIZZICATO, "pulse4", vel=66),
        "pad": L("Glockenspiel", GLOCKENSPIEL, "arp8", vel=44, low=67, high=84),
        "lead": M("Clarinet", CLARINET, "medium", 62, 79, vel=84),
        "lead2": M("Oboe", OBOE, "medium", 65, 81, vel=82)},
    sections=[S("intro", "A", 4, "comp", "bass"), S("A", "A", 8, "comp", "bass", "drums", "lead"),
              S("B", "B", 8, "comp", "bass", "drums", "pad", "lead2"), S("A", "A", 8, "comp", "bass", "drums", "lead"),
              S("outro", "A", 4, "comp", "bass", "pad")],
    final="F",
)

victory_lap = dict(
    id="victory-lap", title="Victory Lap", genre="Rock", mood="Sports, energetic, win",
    key="A", mode="major", bpm=128, seed=1616,
    progressions={"A": "A | E | F#m | D", "B": "D | E | F#m | E", "C": "D | A | E | E"},
    instruments={
        "drums": L("Rock Drums", POWER_KIT, "rock", vel=1.0), "bass": L("Bass", PICK_BASS, "rock8", vel=96),
        "comp": L("Power Chords", DIST_GUITAR, "power", vel=84), "pad": L("Organ", ROCK_ORGAN, "pad", vel=48),
        "lead": M("Lead Guitar", OVERDRIVE_GUITAR, "medium", 64, 83, vel=96),
        "lead2": M("Lead Guitar Hi", DIST_GUITAR, "busy", 67, 86, vel=92)},
    sections=[S("intro", "C", 4, "comp", "drums"), S("verse", "A", 8, "comp", "bass", "drums", "lead"),
              S("chorus", "B", 8, "comp", "bass", "drums", "pad", "lead2"),
              S("verse", "A", 8, "comp", "bass", "drums", "lead"), S("chorus", "B", 8, "comp", "bass", "drums", "pad", "lead2"),
              S("outro", "C", 4, "comp", "bass", "drums")],
    final="A",
)

tension_rising = dict(
    id="tension-rising", title="Tension Rising", genre="Suspense / thriller", mood="Mystery, dark, build-up",
    key="A", mode="harmonic_minor", bpm=92, seed=1717,
    progressions={"A": "Am | Am | F | E", "B": "Dm | Am | Bb | E"},
    instruments={
        "drums": L("Low Drums", ORCH_KIT, "cinematic", vel=0.75), "bass": L("Contrabass", CONTRABASS, "pulse8", low=28, high=45),
        "comp": L("String Ostinato", STRINGS, "arp16", vel=58, low=48, high=67),
        "pad": L("Dark Pad", BOWED_PAD, "pad", vel=54), "pad2": L("Tremolo Strings", TREMOLO_STRINGS, "pad", vel=56),
        "lead": M("Horn", HORN, "sparse", 55, 72, vel=88),
        "lead2": M("Piano Motif", PIANO, "sparse", 69, 86, vel=74)},
    sections=[S("intro", "A", 4, "pad", "lead2"), S("A", "A", 8, "pad", "comp", "bass", "lead2"),
              S("B", "B", 8, "pad", "comp", "bass", "drums", "lead"),
              S("C", "A", 8, "pad", "pad2", "comp", "bass", "drums", "lead"), S("outro", "A", 4, "pad", "lead2")],
    final="Am", outro_bars=2,
)

golden_hour = dict(
    id="golden-hour", title="Golden Hour", genre="Piano ballad", mood="Emotional, reflective, wedding",
    key="C", mode="major", bpm=72, seed=1818,
    progressions={"A": "C | G/B | Am | F", "B": "F | G | Em | Am | F | G | C | C"},
    instruments={
        "comp": L("Piano", PIANO, "arp8", vel=56, low=48, high=72),
        "bass": L("Cello", CELLO, "whole", vel=64, low=36, high=50),
        "pad": L("Strings", SLOW_STRINGS, "pad", vel=46),
        "lead": M("Piano Melody", PIANO, "sparse", 67, 84, vel=82),
        "lead2": M("Violin", VIOLIN, "sparse", 67, 86, vel=80)},
    sections=[S("intro", "A", 4, "comp"), S("verse", "A", 8, "comp", "lead"),
              S("chorus", "B", 8, "comp", "bass", "pad", "lead"), S("verse", "A", 8, "comp", "bass", "lead2"),
              S("chorus", "B", 8, "comp", "bass", "pad", "lead2"), S("outro", "A", 4, "comp", "pad")],
    final="C", outro_bars=2,
)

jazz_night = dict(
    id="jazz-night", title="Jazz Night", genre="Swing jazz", mood="Classy, evening, lounge",
    key="Bb", mode="major", bpm=140, seed=1919, swing=0.18,
    progressions={"A": "Bbmaj7 | Gm7 | Cm7 | F7", "B": "Dm7 G7 | Cm7 F7 | Bbmaj7 | F7"},
    instruments={
        "drums": L("Jazz Drums", JAZZ_KIT, "jazz", vel=0.85), "bass": L("Upright Bass", UPRIGHT_BASS, "walk", vel=86),
        "comp": L("Piano", PIANO, "jazz", vel=60),
        "lead": M("Tenor Sax", TENOR_SAX, "medium", 58, 77, vel=88),
        "lead2": M("Muted Trumpet", MUTED_TRUMPET, "medium", 62, 81, vel=86)},
    sections=[S("intro", "B", 4, "comp", "bass", "drums"), S("head", "A", 8, "drums", "bass", "comp", "lead"),
              S("solo", "B", 8, "drums", "bass", "comp", "lead2"), S("head", "A", 8, "drums", "bass", "comp", "lead"),
              S("solo", "B", 8, "drums", "bass", "comp", "lead2"), S("outro", "A", 4, "drums", "bass", "comp")],
    final="Bbmaj7",
)

holiday_lights = dict(
    id="holiday-lights", title="Holiday Lights", genre="Festive", mood="Christmas, cheerful, cozy",
    key="D", mode="major", bpm=120, seed=2020, swing=0.08,
    progressions={"A": "D | Bm | G | A", "B": "G | A | F#m Bm | G A"},
    instruments={
        "drums": L("Sleigh Bells", KIT, "claps", vel=0.8), "bass": L("Upright Bass", UPRIGHT_BASS, "walk"),
        "comp": L("Piano", PIANO, "pulse4", vel=60), "pad": L("Strings", STRINGS, "pad", vel=48),
        "lead": M("Glockenspiel", GLOCKENSPIEL, "medium", 74, 90, vel=80),
        "lead2": M("Flute", FLUTE, "medium", 69, 86, vel=80)},
    sections=[S("intro", "A", 4, "comp", "drums"), S("verse", "A", 8, "comp", "bass", "drums", "lead"),
              S("chorus", "B", 8, "comp", "bass", "drums", "pad", "lead2"),
              S("verse", "A", 8, "comp", "bass", "drums", "lead"), S("chorus", "B", 8, "comp", "bass", "drums", "pad", "lead2", "lead"),
              S("outro", "A", 4, "comp", "pad")],
    final="D",
)

morning_run = dict(
    id="morning-run", title="Morning Run", genre="House / electronic", mood="Workout, energetic, fresh",
    key="F", mode="minor", bpm=124, seed=2121,
    progressions={"A": "Fm | Db | Ab | Eb", "B": "Db | Eb | Fm | Fm"},
    instruments={
        "drums": L("House Drums", ELECTRONIC_KIT, "four", vel=0.95), "bass": L("Synth Bass", SYNTH_BASS, "octave8"),
        "comp": L("Chord Stabs", POLY_PAD, "offbeat", vel=70), "pad": L("Pad", WARM_PAD, "pad", vel=46),
        "lead": M("Pluck Lead", SAW_LEAD, "medium", 65, 82, vel=84),
        "lead2": M("Bright Lead", SQUARE_LEAD, "busy", 68, 86, vel=80)},
    sections=[S("intro", "A", 4, "drums", "pad"), S("build", "A", 8, "drums", "bass", "comp", "lead"),
              S("drop", "B", 8, "drums", "bass", "comp", "pad", "lead2"), S("break", "A", 4, "pad", "lead"),
              S("drop", "B", 8, "drums", "bass", "comp", "pad", "lead2"), S("outro", "A", 4, "drums", "bass")],
    final="Fm",
)

ALL = [rainy_window, late_night, coffee_shop, sunny_side, happy_steps, rise_above, gentle_horizon,
       neon_highway, pixel_quest, island_breeze, dusty_road, midnight_trap, funky_monday, floating,
       thinking_cap, victory_lap, tension_rising, golden_hour, jazz_night, holiday_lights, morning_run]
