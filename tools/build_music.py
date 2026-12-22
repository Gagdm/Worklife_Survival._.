"""Compõe a trilha do jogo: um verso contido que explode em um refrão pesado e melódico.

A composição é original e está inteira neste arquivo. Os instrumentos são gravações reais,
nota por nota, todas em domínio público (CC0), e as guitarras e o baixo passam por capturas
de amplificadores de verdade no formato do Neural Amp Modeler. Nada disso vai para o
repositório, só a música pronta. Para gerar de novo:

    mkdir sons && cd sons
    git clone --depth 1 https://github.com/freepats/electric-guitar-FSBS-direct
    git clone --depth 1 https://github.com/freepats/electric-bass-YR
    git clone --depth 1 https://github.com/sfzinstruments/karoryfer.big-rusty-drums
    git clone --depth 1 https://github.com/pelennor2170/NAM_models
    cd ..
    pip install numpy
    python tools/build_music.py sons        # requer ffmpeg
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import wave
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

# Cada instrumento já usa um processador inteiro.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

OUTPUT = Path(__file__).resolve().parent.parent / "shared" / "audio" / "theme.mp3"
SOUNDS = Path(sys.argv[1] if len(sys.argv) > 1 else "sons").resolve()
GUITAR = SOUNDS / "electric-guitar-FSBS-direct" / "samples" / "bridge"
BASS = SOUNDS / "electric-bass-YR" / "samples" / "pick"
DRUMS = SOUNDS / "karoryfer.big-rusty-drums" / "Samples"
AMPS = SOUNDS / "NAM_models"

HIGH_GAIN = "Phillipe P Bugera6262-Lead-NoDrive-Cab-ESR0,009.nam"
MARSHALL = "Phillipe P JVM-OD2-RD-NoDrive-Cab-ESR0,006.nam"
CLEAN = "Phillipe P Bug333-Clean-Cab-ESR0,007.nam"
BASS_DRIVE = "Jason Z Tech21 dUg DP3X bass preamp pedal all dimed no shift.nam"

RATE = 48_000
BEAT = 60 / 88
random = np.random.default_rng(26)

# ---------------------------------------------------------------------- partitura
# Notas em MIDI. Ré menor, com a guitarra afinada mais grave que o normal.

INTRO, VERSE, BUILD, CHORUS, RUSH, SOLO, QUIET, FINALE, ENDING = 0, 4, 12, 16, 24, 28, 36, 40, 48
BARS = 52

A, B_FLAT, C, D, F, G = 33, 34, 36, 38, 41, 43
CHORUS_ROOTS = [B_FLAT, F, C, D, B_FLAT, F, C, A]
VERSE_ROOTS = [D, B_FLAT, G, A, D, B_FLAT, G, A]

# Dedilhado do verso: as quatro cordas de cada acorde.
CHORDS = {
    D: (50, 57, 62, 65),
    B_FLAT: (46, 53, 58, 62),
    G: (43, 50, 58, 62),
    A: (45, 52, 57, 61),
}

# Riff: (tempo, duração, semitons acima de ré, abafado).
RIFF = [
    *[(0, 1, 0, False), (1, 0.25, 0, True), (1.25, 0.25, 0, True), (1.5, 0.5, 3, False)],
    *[(2, 0.25, 0, True), (2.25, 0.25, 0, True), (2.5, 0.5, 1, False), (3, 0.5, 0, False)],
    *[(3.5, 0.25, 0, True), (3.75, 0.25, 0, True)],
    *[(4, 1, 0, False), (5, 0.25, 0, True), (5.25, 0.25, 0, True), (5.5, 0.5, 3, False)],
    *[(6, 0.25, 0, True), (6.25, 0.25, 0, True), (6.5, 0.5, 5, False), (7, 1, 6, False)],
]

# Base do refrão e do solo: acordes abertos com galopes abafados no meio.
WALL = [
    *[(0, 1.5, False), (1.5, 0.25, True), (1.75, 0.25, True), (2, 0.5, False)],
    *[(2.5, 0.25, True), (2.75, 0.25, True), (3, 0.5, False), (3.5, 0.5, False)],
]

# Melodias: (tempo, duração, nota) ou (tempo, duração, nota, nota de onde a corda é puxada).
VERSE_TUNE = [
    *[(0.5, 0.5, 69), (1, 1, 74), (2, 0.5, 72), (2.5, 1.5, 69)],
    *[(4.5, 0.5, 70), (5, 1, 74), (6, 0.5, 72), (6.5, 1.5, 70)],
    *[(8.5, 0.5, 67), (9, 1, 74), (10, 0.5, 72), (10.5, 1, 70), (11.5, 0.5, 67)],
    *[(12, 2, 69), (14, 1, 73), (15, 1, 76)],
]
HOOK = [
    *[(0, 1.5, 77, 76), (1.5, 0.5, 74), (2, 1, 70), (3, 0.5, 74), (3.5, 0.5, 77)],
    *[(4, 2.5, 81, 79), (6.5, 0.5, 79), (7, 1, 77)],
    *[(8, 1.5, 79, 77), (9.5, 0.5, 76), (10, 1, 72), (11, 0.5, 76), (11.5, 0.5, 79)],
    *[(12, 2, 77), (14, 0.5, 76), (14.5, 1.5, 74)],
    *[(16, 1.5, 77, 76), (17.5, 0.5, 74), (18, 1, 70), (19, 0.5, 74), (19.5, 0.5, 77)],
    *[(20, 2.5, 84, 82), (22.5, 0.5, 82), (23, 1, 81)],
    *[(24, 1.5, 79), (25.5, 0.5, 81), (26, 1, 79), (27, 1, 76)],
    *[(28, 2, 76, 74), (30, 2, 73)],
]
GUITAR_SOLO = [
    *[(0, 1.5, 81, 79), (1.5, 0.5, 77), (2, 1, 74), (3, 0.5, 77), (3.5, 0.5, 79)],
    *[(4, 2, 82, 81), (6, 0.5, 81), (6.5, 0.5, 77), (7, 1, 74)],
    *[(8, 0.5, 79), (8.5, 0.5, 82), (9, 1.5, 86, 84), (10.5, 0.5, 84), (11, 0.5, 82)],
    *[(11.5, 0.5, 79), (12, 2, 81, 79), (14, 1, 85), (15, 1, 88, 86)],
    *[(16, 1.5, 89, 88), (17.5, 0.5, 86)],
    *[(18 + step / 4, 0.25, note) for step, note in enumerate((86, 84, 81, 79, 84, 81, 79, 77))],
    *[(20 + step / 4, 0.25, note) for step, note in enumerate((82, 81, 77, 74, 81, 77, 74, 70))],
    *[(22, 1, 74, 72), (23, 1, 77)],
    *[(24, 0.5, 86), (24.5, 0.5, 84), (25, 0.5, 82), (25.5, 0.5, 79), (26, 1, 82), (27, 1, 86)],
    *[(28, 2.5, 88, 86), (30.5, 0.5, 86), (31, 1, 85)],
]

# ---------------------------------------------------------------------- ferramentas


def seconds(length: float) -> np.ndarray:
    return np.arange(int(length * RATE)) / RATE


@cache
def recording(path: Path) -> np.ndarray:
    """Gravação em estéreo, a partir do ataque."""
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        path,
        "-ac",
        "2",
        "-ar",
        str(RATE),
        "-f",
        "f32le",
        "-",
    ]
    raw = subprocess.run(command, check=True, capture_output=True).stdout
    samples = np.frombuffer(raw, np.float32).reshape(-1, 2)
    loud = np.abs(samples).max(axis=1)
    return samples[max(0, int(np.argmax(loud > 0.08 * loud.max())) - RATE // 1000) :]


class Track:
    """Uma faixa da mixagem, da primeira à última nota."""

    def __init__(self, channels: int = 1) -> None:
        size = int((BARS * 4 * BEAT + 2) * RATE)
        block = 1 << 18  # tamanho que a transformada de Fourier resolve depressa
        self.samples = np.zeros((-(-size // block) * block, channels), np.float32)

    def add(self, beat: float, sound: np.ndarray, volume: float = 1) -> None:
        start = max(0, int(beat * BEAT * RATE))
        end = min(start + len(sound), len(self.samples))
        self.samples[start:end] += volume * sound[: end - start].reshape(end - start, -1)

    @property
    def mono(self) -> np.ndarray:
        return self.samples[:, 0]


def equalize(samples: np.ndarray, curve: Callable[[np.ndarray], np.ndarray]) -> np.ndarray:
    """Muda o timbre. `curve` diz o ganho de cada frequência, em hertz."""
    hertz = np.fft.rfftfreq(len(samples), 1 / RATE)
    gain = curve(hertz).reshape(-1, *[1] * (samples.ndim - 1))
    return np.fft.irfft(np.fft.rfft(samples, axis=0) * gain, len(samples), axis=0)


def low(cut: float, order: int = 2) -> Callable[[np.ndarray], np.ndarray]:
    return lambda hertz: 1 / np.sqrt(1 + (hertz / cut) ** (2 * order))


def high(cut: float, order: int = 2) -> Callable[[np.ndarray], np.ndarray]:
    return lambda hertz: 1 / np.sqrt(1 + (cut / np.maximum(hertz, 1)) ** (2 * order))


def bell(center: float, decibels: float, width: float = 1) -> Callable[[np.ndarray], np.ndarray]:
    """Realça ou recua a região em volta de uma frequência. `width` é em oitavas."""

    def curve(hertz: np.ndarray) -> np.ndarray:
        distance = np.log2(np.maximum(hertz, 1) / center) / width
        return 10 ** (decibels / 20 * np.exp(-(distance**2)))

    return curve


def room(samples: np.ndarray, length: float, tone: float) -> np.ndarray:
    """Reverberação em estéreo: o som repetido por um ruído que some aos poucos."""
    t = seconds(length)
    stereo = samples.reshape(len(samples), -1) * np.ones((1, 2))
    echo = random.normal(0, 1, (t.size, 2)) * np.exp(-6.9 * t / length)[:, None]
    echo /= np.sqrt(np.sum(echo**2, axis=0))
    wet = np.fft.rfft(stereo, axis=0) * np.fft.rfft(echo, len(stereo), axis=0)
    hertz = np.fft.rfftfreq(len(stereo), 1 / RATE)
    return np.fft.irfft(wet * (low(tone)(hertz) * high(250)(hertz))[:, None], len(stereo), axis=0)


class Amplifier:
    """Toca um arquivo do Neural Amp Modeler: uma WaveNet treinada com um amplificador real."""

    def __init__(self, name: str) -> None:
        model = json.loads((AMPS / name).read_text())
        weights = iter(np.array(model["weights"], np.float32))

        def take(*shape: int) -> np.ndarray:
            count = int(np.prod(shape))
            return np.fromiter(weights, np.float32, count).reshape(shape)

        self.groups = []
        for group in model["config"]["layers"]:
            size = group["channels"]
            entry = take(size, group["input_size"])
            layers = []
            for step in group["dilations"]:
                filters, offset, mix = take(size, size, 3), take(size, 1), take(size, 1)
                layers.append((step, filters, offset, mix, take(size, size), take(size, 1)))
            head = take(group["head_size"], size)
            bias = take(group["head_size"], 1) if group["head_bias"] else 0
            self.groups.append((entry, layers, head, bias))
        self.volume = take(1)[0]
        self.memory = sum(2 * layer[0] for _, layers, _, _ in self.groups for layer in layers)

    def play(self, samples: np.ndarray) -> np.ndarray:
        padded = np.concatenate([np.zeros(self.memory), samples]).astype(np.float32)
        block = 1 << 14
        blocks = range(0, len(samples), block)
        parts = [self._block(padded[start : start + block + self.memory]) for start in blocks]
        return np.concatenate(parts)

    def _block(self, samples: np.ndarray) -> np.ndarray:
        dry = signal = samples[None]
        total = None
        for entry, layers, head, bias in self.groups:
            signal = entry @ signal
            for step, filters, offset, mix, output, output_offset in layers:
                size = signal.shape[1] - 2 * step
                taps = (signal[:, tap * step : tap * step + size] for tap in range(3))
                bent = sum(filters[:, :, tap] @ part for tap, part in enumerate(taps))
                bent = np.tanh(bent + offset + mix @ dry[:, -size:])
                total = bent if total is None else total[:, -size:] + bent
                signal = signal[:, -size:] + output @ bent + output_offset
            total = head @ total + bias
        return total[0] * self.volume


# ---------------------------------------------------------------------- instrumentos

# Notas gravadas da guitarra, por corda: (nota, arquivo).
LOW_STRINGS = [
    [(36, "C2_s1"), (40, "E2_s1"), (41, "F2_s1")],
    [(45, "A2_s2"), (48, "C3_s2")],
    [(50, "D3_s3"), (52, "E3_s3"), (55, "G3_s4")],
]
HIGH_STRINGS = [
    *[(59, "B3_s5"), (61, "C#4_s5"), (64, "E4_s6"), (67, "G4_s6"), (71, "B4_s6"), (72, "C5_s6")],
    *[(74, "D5_s6"), (77, "F5_s6"), (80, "G#5_s6"), (82, "A#5_s6"), (85, "C#6_s6")],
]
EVERY_STRING = [note for string in LOW_STRINGS for note in string] + HIGH_STRINGS


def pluck(
    strings: list, note: float, length: float, pulled_from: float | None = None, vibrato: float = 0
) -> np.ndarray:
    """Uma nota de guitarra. A gravação é lida mais rápido ou devagar para puxar a corda."""
    original, name = min(strings, key=lambda string: abs(string[0] - note))
    takes = sorted(GUITAR.glob(f"{name}_0*.wav"))
    source = recording(takes[random.integers(len(takes))])[:, 0]
    t = seconds(length)
    pitch = np.full(t.size, note - original + random.normal(0, 0.02))
    if pulled_from is not None:
        pull = np.clip((t - 0.03) / min(0.16, length / 2), 0, 1)
        pitch += (pulled_from - note) * (1 - pull * pull * (3 - 2 * pull))
    if vibrato and length > 0.5:
        depth = np.clip((t - 0.25) / 0.4, 0, 1) * vibrato
        pitch += depth * np.sin(2 * np.pi * 5.6 * t)
    place = np.cumsum(2 ** (pitch / 12))
    source = source[: int(place[-1]) + 2]
    sound = np.interp(place, np.arange(source.size), source, right=0)
    return sound * np.minimum(1, (length - t) / 0.012)


def palm(sound: np.ndarray) -> np.ndarray:
    """A mão encostada nas cordas: o brilho some primeiro, e a nota logo depois."""
    t = np.arange(sound.size) / RATE
    dull = equalize(sound, low(420, 1))
    return (sound * np.exp(-t * 60) + 1.5 * dull * (1 - np.exp(-t * 60))) * np.exp(-t * 7)


def rhythm_guitar(take: int) -> np.ndarray:
    """Cada gravação sai um pouco diferente. Uma de cada lado, e o som fica largo."""
    global random
    random = np.random.default_rng(100 + take)
    track = Track()

    def chord(beat: float, root: float, length: float, muted: bool = False) -> None:
        late = random.normal(0, 0.004)
        for order, interval in enumerate((0, 7, 12)):
            sound = pluck(LOW_STRINGS[order], root + interval, length * BEAT)
            if muted:
                sound = palm(sound)
            track.add(beat + (late + order * 0.004) / BEAT, sound, (0.22, 0.17, 0.13)[order])

    def riff(bar: int) -> None:
        for beat, length, interval, muted in RIFF:
            chord(bar * 4 + beat, D + interval, length, muted)

    def wall(bar: int, roots: list) -> None:
        for index, root in enumerate(roots):
            for beat, length, muted in WALL:
                chord((bar + index) * 4 + beat, root, length, muted)

    if take % 2 == 0:
        riff(INTRO)
    riff(INTRO + 2)
    if take < 2:
        # Na segunda metade do verso ela ameaça por baixo da melodia.
        for index, root in enumerate(VERSE_ROOTS[4:]):
            for beat in (0, 0.5, 0.75, 1, 1.5, 1.75, 2, 2.5, 2.75, 3, 3.5, 3.75):
                chord((VERSE + 4 + index) * 4 + beat, root, 0.5 if beat % 1 == 0 else 0.25, True)
    # A tensão antes do refrão: abafada, crescendo, até o silêncio.
    for index, root in enumerate((G, A, B_FLAT)):
        for step in range(16):
            chord((BUILD + index) * 4 + step / 4, root, 0.25, muted=step % 16 not in (0, 14))
    for beat in (0, 0.75, 1.5):
        chord((BUILD + 3) * 4 + beat, A, 0.5)
    wall(CHORUS, CHORUS_ROOTS)
    # Corrida punk, em colcheias sem respiro.
    for index, root in enumerate((D, F, G, B_FLAT)):
        for step in range(8):
            chord((RUSH + index) * 4 + step / 2, root + (1 if step == 7 else 0), 0.5)
    wall(SOLO, VERSE_ROOTS)
    wall(FINALE, [*CHORUS_ROOTS[:-1], C])
    riff(ENDING)
    chord((ENDING + 2) * 4, D, 7)
    # Um pedal antes do amplificador corta o grave e empurra o médio: o ataque fica de metal.
    pushed = equalize(track.mono, lambda f: high(170, 1)(f) * bell(950, 7, 1.2)(f))
    tone = Amplifier(HIGH_GAIN if take < 2 else MARSHALL).play(pushed * 1.3)
    start, end = (int(bar * 4 * BEAT * RATE) for bar in (VERSE + 4, BUILD))
    tone[start:end] *= 0.55
    return equalize(
        tone,
        lambda f: (
            high(80, 3)(f)
            * low(8500)(f)
            * bell(105, 3, 0.6)(f)
            * bell(900, 4)(f)
            * bell(3600, -4, 0.8)(f)
        ),
    )


def mellow(hertz: np.ndarray) -> np.ndarray:
    return low(5000)(hertz) * bell(3200, -10, 1.1)(hertz) * bell(700, 3)(hertz)


def clean_guitar() -> np.ndarray:
    track = Track()
    for start, count in ((VERSE, 8), (QUIET, 4)):
        for index in range(count):
            notes = CHORDS[VERSE_ROOTS[index]]
            for step, string in enumerate((0, 1, 2, 3, 2, 1, 2, 1)):
                sound = pluck(EVERY_STRING, notes[string], 2.2 * BEAT)
                beat = (start + index) * 4 + step / 2 + random.normal(0, 0.008)
                track.add(beat, sound, 0.075 if step else 0.1)
    return equalize(Amplifier(CLEAN).play(track.mono), mellow)


def verse_lead() -> np.ndarray:
    """A melodia do verso, ainda baixa. Na volta, ela ganha um fio de distorção."""
    track = Track()
    for start in (VERSE, VERSE + 4, QUIET):
        for beat, length, note in VERSE_TUNE:
            sound = pluck(HIGH_STRINGS, note, length * BEAT, vibrato=0.15)
            track.add(start * 4 + beat + random.normal(0, 0.006), sound, 0.22)
    return equalize(Amplifier(CLEAN).play(track.mono), mellow)


def harmony(note: int, beat: float) -> int:
    """A terça de cima, dentro da escala. No acorde de lá, o dó sobe meio tom."""
    scale = [0, 2, 4, 5, 7, 9, 10]
    degree = scale.index(note % 12) if note % 12 in scale else 0
    above = scale[(degree + 2) % 7]
    return note + (above - note) % 12


def lead_guitar(second: bool) -> np.ndarray:
    global random
    random = np.random.default_rng(200 + second)
    track = Track()

    def play(bar: int, melody: list, shift: Callable[[int, float], int] | None = None) -> None:
        for beat, length, note, *pulled in melody:
            start = pulled[0] if pulled else None
            if shift:
                start = start and start - note + shift(note, beat)
                note = shift(note, beat)
            sound = pluck(HIGH_STRINGS, note, length * BEAT + 0.01, start, vibrato=0.3)
            track.add(bar * 4 + beat + random.normal(0, 0.005), sound, 0.42)

    if second:
        # A segunda guitarra só entra no fim, em terças com a primeira.
        play(FINALE, HOOK[:-2], harmony)
    else:
        # O grito que cai no silêncio antes do refrão.
        play(BUILD + 3, [(2.5, 1.5, 81, 77)])
        play(CHORUS, HOOK)
        play(SOLO, GUITAR_SOLO)
        play(QUIET + 3, [(3, 1, 74, 72)])
        play(FINALE, HOOK[:-2])
        play(ENDING - 1, [(0, 2, 76, 74), (2, 2, 79)])
        play(ENDING + 2, [(0, 6, 74, 72)])
    tone = Amplifier(HIGH_GAIN).play(equalize(track.mono, high(200)))
    return equalize(
        tone, lambda f: high(220)(f) * low(6000)(f) * bell(1000, 7, 1.2)(f) * bell(3300, -7)(f)
    )


def bass() -> np.ndarray:
    track = Track()
    names = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

    def play(beat: float, note: int, length: float, volume: float = 1) -> None:
        note = note if note < 40 else note - 12
        nearest = max(28, note)
        source = recording(BASS / f"{names[nearest % 12]}.flac")[:, 0]
        t = seconds(length * BEAT)
        place = np.arange(t.size) * 2 ** ((note - nearest) / 12)
        source = source[: int(place[-1]) + 2]
        sound = np.interp(place, np.arange(source.size), source, right=0)
        fade = np.minimum(1, (length * BEAT - t) / 0.015)
        track.add(beat + random.normal(0, 0.004), sound * fade, 0.3 * volume)

    def drive(bar: int, roots: list, volume: float = 1) -> None:
        for index, root in enumerate(roots):
            for step in range(8):
                play((bar + index) * 4 + step / 2, root, 0.5, volume)

    for bar in (INTRO + 2, ENDING):
        for beat, length, interval, _ in RIFF:
            play(bar * 4 + beat, D + interval, length)
    for index, root in enumerate(VERSE_ROOTS):
        steps = ((0, 2.5), (2.5, 1.5)) if index < 4 else ((0, 1.5), (1.5, 1), (2.5, 1.5))
        for beat, length in steps:
            play((VERSE + index) * 4 + beat, root, length, 0.6)
    drive(BUILD, [G, A, B_FLAT], 0.85)
    for beat in (0, 0.75, 1.5):
        play((BUILD + 3) * 4 + beat, A, 0.5)
    drive(CHORUS, CHORUS_ROOTS)
    drive(RUSH, [D, F, G, B_FLAT])
    drive(SOLO, VERSE_ROOTS)
    for index, root in enumerate(VERSE_ROOTS[:4]):
        play((QUIET + index) * 4, root, 4, 0.55)
    drive(FINALE, [*CHORUS_ROOTS[:-1], C])
    play((ENDING + 2) * 4, D, 7)
    deep = equalize(track.mono, lambda f: high(35)(f) * low(220)(f))
    growl = equalize(Amplifier(BASS_DRIVE).play(track.mono), lambda f: high(180)(f) * low(3200)(f))
    return level(deep, 0.1) + level(growl, 0.06)


def drums() -> np.ndarray:
    track = Track(channels=2)
    # Peça: microfones com o volume de cada um, prefixo do arquivo e força máxima.
    kit = {
        "kick": ((("kick_24/kick/kick", 1.1), ("kick_24/kick/oh", 0.8)), "k"),
        "snare": ((("snare_14/rimshot/top", 1), ("snare_14/rimshot/btm", 0.45),
                   ("snare_14/rimshot/oh", 1.4)), "sn_rims"),
        "stick": ((("snare_14/sidestick/top", 0.6), ("snare_14/sidestick/oh", 0.7)), "sn"),
        "tom": ((("tom_18/center/cl", 0.8), ("tom_18/center/oh", 0.7)), "t18"),
        "floor": ((("tom_22/center/cl", 0.9), ("tom_22/center/oh", 0.7)), "t22"),
        "crash": ((("crash_17/cr/oh", 1.5), ("crash_17/cr/cl", 0.3)), "cr"),
        "china": ((("china_18/cn/oh", 0.9),), "cn"),
        "ride": ((("ride_22/ed/oh", 0.8), ("ride_22/ed/cl", 0.3)), "rd"),
        "hat": ((("hihat_14/cl/oh", 0.7), ("hihat_14/cl/cl", 0.5)), "hh"),
    }  # fmt: skip

    def hit(piece: str, beat: float, force: float = 1, volume: float = 1) -> None:
        microphones = kit[piece][0]
        files = sorted((DRUMS / microphones[0][0]).glob("*.flac"), key=strength)
        # As gravações vão da batida mais fraca à mais forte, quatro de cada.
        layer = round((len(files) // 4 - 1) * force)
        name = files[layer * 4 + random.integers(4)].name
        late = random.normal(0, 0.003) / BEAT
        for folder, gain in microphones:
            path = DRUMS / folder / name
            if path.exists():
                track.add(beat + late, recording(path)[: 5 * RATE], gain * volume)

    def fill(beat: float) -> None:
        for step, piece in enumerate(["snare"] * 2 + ["tom"] * 3 + ["floor"] * 3):
            hit(piece, beat + step / 4, 0.8 + step * 0.025)

    def groove(bar: int, cymbal: str, kicks: tuple, filling: bool = False) -> None:
        first = bar * 4
        for beat in kicks:
            hit("kick", first + beat)
        for beat in (1,) if filling else (1, 3):
            hit("snare", first + beat)
        for beat in range(4):
            hit(cymbal, first + beat, 0.75 if beat else 0.9, 0.55)
        if filling:
            fill(first + 2)

    def loud(bar: int, count: int, cymbal: str) -> None:
        hit("china" if cymbal == "crash" else "crash", bar * 4)
        for index in range(count):
            # O bumbo dobra os galopes da guitarra.
            kicks = (0, 1.5, 1.75, 2, 2.5, 2.75) if bar >= CHORUS else (0, 0.75, 2, 2.5)
            groove(bar + index, cymbal, kicks, filling=index == count - 1)
            if index and index % 4 == 0:
                hit("china", (bar + index) * 4, 0.9, 0.8)

    fill((INTRO + 1) * 4 + 2)
    loud(INTRO + 2, 2, "crash")
    hit("crash", VERSE * 4, 0.8, 0.8)
    for index in range(8):
        first = (VERSE + index) * 4
        for beat in (0, 2.5) if index < 4 else (0, 0.75, 2.5):
            hit("kick", first + beat, 0.55, 0.8)
        for step in range(8 if index >= 4 else 4):
            beat = step / 2 if index >= 4 else step
            hit("hat", first + beat, 0.55 if step % 2 == 0 else 0.3, 0.7)
        if index >= 4:
            hit("stick", first + 2, 0.8)
    for step in range(24):
        hit("floor", BUILD * 4 + step / 2, 0.45 + step * 0.02, 0.6 + step * 0.015)
        if step % 2 == 0:
            hit("kick", BUILD * 4 + step / 2, 0.8, 0.8)
        if step >= 16:
            hit("snare", BUILD * 4 + step / 2, 0.4 + (step - 16) * 0.08, 0.8)
    for beat in (0, 0.75, 1.5):
        for piece in ("kick", "snare", "crash"):
            hit(piece, (BUILD + 3) * 4 + beat)
    loud(CHORUS, 8, "crash")
    for step in range(32):
        first = RUSH * 4 + step / 2
        hit("kick" if step % 2 == 0 else "snare", first)
        hit("crash", first, 0.6, 0.35)
        if step % 4 == 2:
            hit("kick", first + 0.25, 0.85, 0.8)
    loud(SOLO, 8, "ride")
    hit("crash", QUIET * 4)
    for bar in range(QUIET, QUIET + 3):
        for beat in (0, 2.5):
            hit("kick", bar * 4 + beat, 0.5, 0.8)
    fill((QUIET + 3) * 4 + 2)
    loud(FINALE, 8, "crash")
    loud(ENDING, 2, "crash")
    for piece in ("kick", "snare", "crash", "china"):
        hit(piece, (ENDING + 2) * 4)
    return track.samples


def strength(path: Path) -> tuple[int, str]:
    """Ordem de força da batida, tirada do nome: em `k_vl10_rr2`, 10."""
    return int(path.stem.split("_vl")[1].split("_")[0]), path.stem


# ---------------------------------------------------------------------- mixagem


def level(samples: np.ndarray, loudness: float) -> np.ndarray:
    """Iguala o volume médio dos trechos em que o instrumento toca."""
    playing = samples[np.abs(samples) > 0.05 * np.abs(samples).max()]
    return samples * loudness / np.sqrt(np.mean(playing**2))


def pan(samples: np.ndarray, side: float) -> np.ndarray:
    """De -1, esquerda, a 1, direita."""
    angle = (side + 1) * np.pi / 4
    return samples[:, None] * np.array([np.cos(angle), np.sin(angle)]) * np.sqrt(2)


def echoed(samples: np.ndarray) -> np.ndarray:
    delay = int(0.75 * BEAT * RATE)
    result = pan(samples, 0)
    for turn, volume, side in ((1, 0.26, -0.6), (2, 0.13, 0.6)):
        result[delay * turn :] += volume * pan(samples[: -delay * turn], side)
    return result


def mix() -> np.ndarray:
    with ProcessPoolExecutor() as pool:
        takes = [pool.submit(rhythm_guitar, take) for take in range(4)]
        leads = [pool.submit(lead_guitar, second) for second in (False, True)]
        others = [pool.submit(part) for part in (clean_guitar, verse_lead, bass, drums)]
        walls = [level(take.result(), 0.1) for take in takes]
        first, second = (level(lead.result(), 0.18) for lead in leads)
        clean, tune, low_end, kit = (part.result() for part in others)
    song = sum(pan(wall, side) for wall, side in zip(walls, (-0.95, 0.95, -0.6, 0.6)))
    song += pan(low_end, 0) * 1.1
    kit = equalize(kit, lambda f: bell(60, -6, 0.8)(f) * bell(3800, 4, 1.5)(f))
    kit = np.tanh(kit * 2.6)
    song += 0.85 * kit + 0.16 * room(kit, 1.2, 6000)
    song += echoed(first) + 0.2 * room(first, 2.2, 4000)
    song += 0.7 * pan(second, 0.35) + 0.12 * room(second, 2.2, 4000)
    clean, tune = level(clean, 0.08), level(tune, 0.12)
    song += pan(clean, -0.3) + 0.4 * room(clean, 2.8, 4500)
    song += echoed(tune) + 0.4 * room(tune, 2.8, 4500)
    # Limite suave: cola a banda e segura os picos sem estalar.
    song = np.tanh(song * 1.15)[: int(BARS * 4 * BEAT * RATE)]
    fade = seconds(2.5)
    song[-fade.size :] *= (np.linspace(1, 0, fade.size) ** 1.5)[:, None]
    return song * 0.8 / np.abs(song).max()


def main() -> None:
    song = mix()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "theme.wav"
        with wave.open(str(path), "wb") as file:
            file.setnchannels(2)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes((song * 32767).astype("<i2").tobytes())
        command = ["ffmpeg", "-y", "-v", "error", "-i", str(path), "-ar", "44100", "-b:a", "160k"]
        subprocess.run([*command, str(OUTPUT)], check=True)


if __name__ == "__main__":
    main()
