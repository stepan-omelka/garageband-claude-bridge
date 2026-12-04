import pytest

from garageband_bridge import theory
from garageband_bridge.theory import TheoryError, midi_to_name, parse_key, parse_note, parse_progression


@pytest.mark.parametrize(
    "name,midi",
    [
        ("C4", 60), ("A4", 69), ("C-1", 0), ("G9", 127), ("F#3", 54), ("Bb2", 46),
        ("Db5", 73), ("E#4", 65), ("Cb4", 59), ("B#3", 60), ("c4", 60), ("F##4", 67),
        ("Ebb4", 62), (" A3 ", 57), ("C♯4", 61), ("B♭3", 58), (60, 60), ("72", 72), (0, 0), (127, 127),
    ],
)
def test_parse_note(name, midi):
    assert parse_note(name) == midi


@pytest.mark.parametrize("bad", ["H4", "C", "C#", "C10", "G#9", "Cb-1", "", "x", 128, -1, "C4.5", True, None, 1.5])
def test_parse_note_invalid(bad):
    with pytest.raises(TheoryError):
        parse_note(bad)


def test_midi_to_name_roundtrip():
    for n in range(128):
        assert parse_note(midi_to_name(n)) == n
        assert parse_note(midi_to_name(n, prefer_flats=True)) == n
    assert midi_to_name(61) == "C#4"
    assert midi_to_name(61, prefer_flats=True) == "Db4"


@pytest.mark.parametrize(
    "text,tonic,scale",
    [
        ("A minor", 9, "minor"), ("Am", 9, "minor"), ("C", 0, "major"), ("F# major", 6, "major"),
        ("Bb", 10, "major"), ("D dorian", 2, "dorian"), ("E harmonic minor", 4, "harmonic_minor"),
        ("eb minor", 3, "minor"), ("G mixolydian", 7, "mixolydian"),
    ],
)
def test_parse_key(text, tonic, scale):
    k = parse_key(text)
    assert (k.tonic, k.scale) == (tonic, scale)


def test_parse_key_invalid():
    with pytest.raises(TheoryError, match="Known scales"):
        parse_key("C bebop-ish")
    with pytest.raises(TheoryError):
        parse_key("H minor")


def test_scales():
    assert theory.scale_pitches("C major") == [60, 62, 64, 65, 67, 69, 71, 72]
    assert theory.scale_pitches("A minor", octave=3) == [57, 59, 60, 62, 64, 65, 67, 69]
    assert theory.scale_pitches("A harmonic minor", 3)[6] == 68  # G#
    assert theory.scale_pitches("A minor_pentatonic", 3) == [57, 60, 62, 64, 67, 69]
    k = parse_key("F major")
    assert [theory.pc_name(p, k.prefer_flats) for p in k.pitch_classes] == ["F", "G", "A", "Bb", "C", "D", "E"]


def symbols(prog, key=None):
    return [c.symbol for c in parse_progression(prog, key)]


def test_roman_major():
    assert symbols("I IV V vi", "C major") == ["C", "F", "G", "Am"]
    assert symbols("ii7 V7 Imaj7", "C") == ["Dm7", "G7", "Cmaj7"]
    assert symbols("vii°", "C") == ["Bdim"]
    assert symbols("viio", "C") == ["Bdim"]
    assert symbols("iiø7", "C") == ["Dm7b5"]
    assert symbols("bVII bVI", "C") == ["Bb", "Ab"]
    assert symbols("I V vi IV", "Eb major") == ["Eb", "Bb", "Cm", "Ab"]


def test_roman_minor():
    assert symbols("i VI III VII", "A minor") == ["Am", "F", "C", "G"]
    assert symbols("i iv v", "A minor") == ["Am", "Dm", "Em"]
    assert symbols("i V7", "A minor") == ["Am", "E7"]  # upper-case V = major chord
    assert symbols("bVII bVI", "A minor") == ["G", "F"]  # accidentals are relative to the parallel major
    assert symbols("i VI III VII", "C minor") == ["Cm", "Ab", "Eb", "Bb"]


def test_roman_chord_pitches():
    am, f = parse_progression("i VI", "A minor")
    assert am.pitches(3) == [57, 60, 64]
    assert f.pitches(3) == [53, 57, 60]


def test_roman_needs_key():
    with pytest.raises(TheoryError, match="needs a key"):
        parse_progression("I IV V")


def test_chord_symbols():
    assert parse_progression("Am F C G")[0].pitches(3) == [57, 60, 64]
    assert theory.parse_chord_symbol("F#m7").pitches(3) == [54, 57, 61, 64]
    assert theory.parse_chord_symbol("Bbmaj7").pitches(2) == [46, 50, 53, 57]
    assert theory.parse_chord_symbol("G7sus4").intervals == (0, 5, 7, 10)
    assert theory.parse_chord_symbol("C/E").pitches(3) == [40, 48, 52, 55]
    assert symbols("Am | F, C - G") == ["Am", "F", "C", "G"]
    assert symbols(["Am", "Dm7"]) == ["Am", "Dm7"]
    with pytest.raises(TheoryError, match="Unknown chord quality"):
        theory.parse_chord_symbol("Cblah")
    with pytest.raises(TheoryError):
        parse_progression("")


def test_seventh_and_triad():
    k = parse_key("A minor")
    chords = parse_progression("i VI III VII", k)
    assert [theory.to_seventh(c, k).symbol for c in chords] == ["Am7", "Fmaj7", "Cmaj7", "G7"]
    assert theory.to_seventh(parse_progression("I", "C")[0], parse_key("C")).symbol == "Cmaj7"
    assert theory.to_seventh(theory.parse_chord_symbol("Dm")).symbol == "Dm7"  # no key: by quality
    assert theory.to_triad(theory.parse_chord_symbol("G7")).intervals == (0, 4, 7)
    assert theory.to_triad(theory.parse_chord_symbol("Bm7b5")).quality == "dim"


def test_key_signature_names():
    assert parse_key("A minor").mido_key_signature() == "Am"
    assert parse_key("Bb").mido_key_signature() == "Bb"
    assert parse_key("D dorian").mido_key_signature() is None
