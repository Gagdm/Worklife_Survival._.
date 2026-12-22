"""Gera os recursos de shared/ a partir da arte original em design/.

Só precisa ser executado quando a arte original mudar:

    pip install pillow numpy
    python tools/build_assets.py

O áudio também é gerado aqui (requer ffmpeg para o MP3), o que mantém o
repositório livre de músicas com direitos autorais de terceiros.
"""

from __future__ import annotations

import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "design"
SHARED = ROOT / "shared"
IOS_ICON = ROOT / "ios/WorklifeSurvival/Assets.xcassets/AppIcon.appiconset/AppIcon.png"

ADINHA_RED = (218, 52, 23, 255)
FRAME_SIZE = 1000  # suficiente para telas Retina
SAMPLE_RATE = 44_100


# --------------------------------------------------------------------------- animações


def _remove_white(frame: Image.Image) -> Image.Image:
    """Troca o fundo branco por transparência, preservando as bordas suaves."""
    pixels = np.asarray(frame, dtype=np.float32)
    darkest = pixels.min(axis=2)
    background = Image.fromarray(((darkest > 247) * 255).astype(np.uint8))
    near_edge = np.asarray(background.filter(ImageFilter.MaxFilter(5))) > 0
    alpha = np.where(near_edge, np.clip((247 - darkest) / 200, 0, 1), 1)
    solid = np.maximum(alpha, 0.01)[..., None]
    color = np.clip((pixels - 255 * (1 - solid)) / solid, 0, 255)
    color[alpha == 0] = 255
    rgba = np.dstack([color, alpha * 255]).round().astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def _save(image: Image.Image, path: Path) -> None:
    """Grava sem perda, estendendo a cor das bordas para a área transparente.

    Sem isso, ao mudar de tamanho a borda se mistura com o preto escondido nos
    pixels transparentes e ganha um contorno sujo.
    """
    if image.mode == "RGBA":
        soft = image.convert("RGBa").filter(ImageFilter.BoxBlur(4))
        halo = np.asarray(soft.convert("RGBA"))
        pixels = np.asarray(image).copy()
        hidden = pixels[..., 3] == 0
        pixels[hidden, :3] = halo[hidden, :3]
        image = Image.fromarray(pixels)
    image.save(path, lossless=True, quality=100, method=4, exact=True)


def build_animation(name: str, first: int, last: int) -> None:
    """Extrai os quadros do APNG, recortando a marca-d'água do rodapé."""
    folder = SHARED / "images" / "animations" / name
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.*"):
        old.unlink()
    source = Image.open(DESIGN / "animations" / f"{name}.png")
    for index, number in enumerate(range(first, last + 1)):
        source.seek(number)
        frame = source.convert("RGB").crop((160, 100, 1760, 1700))
        frame = _remove_white(frame.resize((FRAME_SIZE, FRAME_SIZE), Image.LANCZOS))
        _save(frame, folder / f"{index:03}.webp")


# --------------------------------------------------------------------------- adinha


def _blob(
    size: tuple[int, int], points: list[tuple[float, float, float]], zoom: float = 1
) -> Image.Image:
    """Desenha uma forma arredondada: círculos (x, y, raio) unidos entre si."""
    scale = 4
    image = Image.new("RGBA", (size[0] * scale, size[1] * scale), ADINHA_RED[:3] + (0,))
    draw = ImageDraw.Draw(image)
    steps = 40
    for (x0, y0, r0), (x1, y1, r1) in zip(points, points[1:], strict=False):
        for step in range(steps + 1):
            t = step / steps
            x, y, r = (zoom * (a + (b - a) * t) for a, b in ((x0, x1), (y0, y1), (r0, r1)))
            box = [(x - r) * scale, (y - r) * scale, (x + r) * scale, (y + r) * scale]
            draw.ellipse(box, fill=ADINHA_RED)
    return image.resize(size, Image.LANCZOS)


# Escala e posição de cada desenho original (3072 px) dentro da moldura de 510 × 450.
POSES = {
    "normal": (2.648, 851, 985),
    "okays": (2.648, 851, 985),
    "happy": (3.1, 770, 841),
    "despair": (3.092, 739, 845),
    "fallFrame1": (2.927, 791, 800),
    "fallFrame2": (2.93, 779, 807),
    "runFrame1": (4.067, 499, 621),
}
FRAME = (510, 450)
DETAIL = 3  # pixels por unidade da moldura


def _pose(name: str) -> Image.Image:
    """Recorta a pose do desenho original, já na resolução final."""
    zoom, left, top = POSES[name]
    source = Image.open(DESIGN / "adinha" / f"{name}.png").convert("RGBa")
    box = (left, top, left + FRAME[0] * zoom, top + FRAME[1] * zoom)
    size = FRAME[0] * DETAIL, FRAME[1] * DETAIL
    return source.resize(size, Image.LANCZOS, box=box).convert("RGBA")


def build_poses() -> None:
    folder = SHARED / "images" / "adinha"
    folder.mkdir(parents=True, exist_ok=True)
    for name in POSES:
        if not name.startswith("run"):
            _save(_pose(name), folder / f"{name}.webp")


def build_walk_rig() -> None:
    """Separa a adinha de lado em corpo, folhinha e braço.

    As pernas são desenhadas pelo próprio jogo. Com as peças soltas, a
    caminhada é calculada a 60 quadros por segundo, em vez de alternar só dois
    desenhos.
    """
    folder = SHARED / "images" / "adinha"
    body = _pose("runFrame1")
    width, height = body.size
    # Da metade para baixo, a silhueta vira uma curva única, sem braços nem pés.
    scale = DETAIL * 2
    keep = Image.new("L", (width * 2, height * 2), 0)
    draw = ImageDraw.Draw(keep)
    draw.rectangle([0, 0, width * 2, 199 * scale], fill=255)
    draw.ellipse([value * scale for value in (82, 6, 444, 394)], fill=255)
    mask = np.asarray(keep.resize(body.size, Image.LANCZOS), dtype=np.uint16)
    pixels = np.asarray(body).copy()
    empty = pixels[..., 3] < 250
    empty[: 200 * DETAIL] = False
    pixels[empty] = ADINHA_RED
    pixels[..., 3] = (pixels[..., 3].astype(np.uint16) * mask // 255).astype(np.uint8)

    # A folha e o cabinho viram outra peça, que balança com um leve atraso.
    limit = 118 * DETAIL
    red, green, blue = (pixels[..., channel].astype(int) for channel in range(3))
    solid = pixels[..., 3] > 0
    opaque = pixels[..., 3] > 200
    leaf = (green > 150) & (green > red + 20) & (blue < 90)
    stem = (red < 75) & (green < 75)
    core = opaque & (leaf | stem)
    core[limit:] = False
    grown = Image.fromarray((core * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))
    crown = solid & (np.asarray(grown) > 0)
    crown_image = pixels.copy()
    crown_image[~crown] = 0
    columns = np.flatnonzero(core.any(axis=0))
    skin = opaque & (red > 200) & (green < 80) & ~crown
    first, last = columns[0] - 8, columns[-1] + 8
    tops = np.argmax(skin[:, [first, last]], axis=0)
    pixels[crown] = 0
    for column in range(first, last + 1):
        # Refaz o topo do corpo que estava escondido atrás da folha.
        t = (column - first) / (last - first)
        top = round(tops[0] + (tops[1] - tops[0]) * t + 5 * DETAIL * np.sin(np.pi * t))
        pixels[: top - 1, column] = 0
        pixels[top:limit, column] = ADINHA_RED
    _save(Image.fromarray(pixels), folder / "walkBody.webp")
    _save(Image.fromarray(crown_image), folder / "walkCrown.webp")
    arm = _blob((60 * DETAIL, 90 * DETAIL), [(30, 22, 20), (28, 62, 22)], DETAIL)
    _save(arm, folder / "walkArm.webp")


def build_app_icon() -> None:
    """Ícone do app iOS: 1024 × 1024, sem transparência, como pede a HIG."""
    size = 1024
    top, bottom = np.array([255, 214, 140]), np.array([255, 171, 64])
    ramp = np.linspace(0, 1, size)[:, None, None]
    pixels = np.broadcast_to(top + (bottom - top) * ramp, (size, size, 3)).astype(np.uint8)
    icon = Image.fromarray(pixels.copy())
    adinha = Image.open(SHARED / "images" / "adinha" / "happy.webp").convert("RGBA")
    adinha = adinha.crop(adinha.getbbox())
    width = 760
    adinha = adinha.resize((width, round(adinha.height * width / adinha.width)), Image.LANCZOS)
    icon.paste(adinha, ((size - width) // 2, (size - adinha.height) // 2 + 6), adinha)
    IOS_ICON.parent.mkdir(parents=True, exist_ok=True)
    icon.save(IOS_ICON, optimize=True)


# --------------------------------------------------------------------------- cenários


def _enlarge(image: Image.Image, factor: int) -> Image.Image:
    """Amplia arte chapada mantendo o contorno nítido.

    A ampliação comum borra as bordas. Aqui cada pixel é empurrado para a cor
    mais próxima da vizinhança, menos onde a cor varia aos poucos, como na luz
    das luminárias.
    """
    size = image.width * factor, image.height * factor
    big = image.resize(size, Image.BICUBIC)
    window = factor * 2 + 1
    value = np.asarray(big, dtype=np.float32)
    low = np.asarray(big.filter(ImageFilter.MinFilter(window)), dtype=np.float32)
    high = np.asarray(big.filter(ImageFilter.MaxFilter(window)), dtype=np.float32)
    span = high - low
    t = np.clip((value - low) / np.maximum(span, 1), 0, 1)
    t = np.clip((t - 0.5) * factor * 1.4 + 0.5, 0, 1)
    edge = span.max(axis=2, keepdims=True) > 14
    return Image.fromarray(np.where(edge, low + span * t, value).round().astype(np.uint8))


def build_backgrounds() -> None:
    folder = SHARED / "images" / "backgrounds"
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("orangeOffice", "purpleOffice", "greenOffice", "blueOffice", "doorway"):
        source = Image.open(DESIGN / "backgrounds" / f"{name}.png").convert("RGB")
        _save(_enlarge(source, 2), folder / f"{name}.webp")


# --------------------------------------------------------------------------- áudio


def _note(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def _pluck(freq: float, seconds: float, volume: float, decay: float) -> np.ndarray:
    """Timbre macio de marimba."""
    t = np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE
    tone = np.sin(2 * np.pi * freq * t)
    tone += 0.30 * np.sin(2 * np.pi * freq * 4 * t) * np.exp(-t * decay * 3)
    tone += 0.12 * np.sin(2 * np.pi * freq * 2 * t)
    attack = np.minimum(1, t / 0.004)
    release = np.minimum(1, (seconds - t) / 0.02)
    return volume * tone * np.exp(-t * decay) * attack * release


def _save_wav(path: Path, samples: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(SAMPLE_RATE)
        file.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())


def build_audio() -> None:
    folder = SHARED / "audio"
    folder.mkdir(parents=True, exist_ok=True)

    beat = 60 / 104
    chords = [(48, 64, 67, 71), (45, 60, 64, 67), (41, 60, 65, 69), (43, 62, 65, 71)]
    melodies = [
        [76, None, 79, 76, None, 74, 72, None, 72, None, 76, 72, None, 71, 69, None,
         69, None, 72, 77, None, 76, 74, None, 74, 76, 74, 71, None, 67, 71, None],
        [84, None, 83, 79, None, 76, 79, None, 81, None, 79, 76, None, 72, 76, None,
         77, None, 81, 84, None, 81, 77, None, 79, None, 77, 74, 71, None, 74, None],
    ]  # fmt: skip
    total = int(len(melodies) * 2 * 16 * beat * SAMPLE_RATE)
    song = np.zeros(total)

    def add(start_beat: float, sound: np.ndarray) -> None:
        # O fim da música "vaza" para o começo: o loop não tem emenda audível.
        index = (int(start_beat * beat * SAMPLE_RATE) + np.arange(sound.size)) % total
        song[index] += sound

    for section in range(len(melodies) * 2):
        base = section * 16
        for bar, (bass, *triad) in enumerate(chords):
            for hit, note in ((0, bass), (1.5, bass + 7), (2, bass + 12), (3, bass + 7)):
                add(base + bar * 4 + hit, _pluck(_note(note), 0.9, 0.17, 4))
            for hit in (1, 3):
                for note in triad:
                    add(base + bar * 4 + hit, _pluck(_note(note), 0.4, 0.045, 9))
        for step, note in enumerate(melodies[section // 2]):
            if note is not None:
                add(base + step / 2, _pluck(_note(note), 0.8, 0.14, 5.5))
    song *= 0.7 / np.abs(song).max()

    with tempfile.TemporaryDirectory() as temp:
        raw = Path(temp) / "theme.wav"
        _save_wav(raw, song)
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-b:a", "96k",
             "-map_metadata", "-1", str(folder / "theme.mp3")],
            check=True,
        )  # fmt: skip

    def sequence(notes: list[int], gap: float, volume: float, decay: float) -> np.ndarray:
        out = np.zeros(int((gap * len(notes) + 0.5) * SAMPLE_RATE))
        for index, note in enumerate(notes):
            sound = _pluck(_note(note), 0.45, volume, decay)
            start = int(index * gap * SAMPLE_RATE)
            out[start : start + sound.size] += sound
        return out

    _save_wav(folder / "tap.wav", _pluck(_note(79), 0.09, 0.35, 40))
    _save_wav(folder / "correct.wav", sequence([72, 76, 79, 84], 0.09, 0.32, 7))
    _save_wav(folder / "wrong.wav", sequence([67, 64, 60], 0.16, 0.32, 7))

    t = np.arange(int(1.1 * SAMPLE_RATE)) / SAMPLE_RATE
    pitch = 1100 * np.exp(-t * 1.6) + 25 * np.sin(2 * np.pi * 7 * t)
    whistle = 0.22 * np.sin(2 * np.pi * np.cumsum(pitch) / SAMPLE_RATE)
    whistle *= np.minimum(1, t / 0.05) * np.minimum(1, (1.1 - t) / 0.1)
    _save_wav(folder / "fall.wav", whistle)

    t = np.arange(int(0.35 * SAMPLE_RATE)) / SAMPLE_RATE
    pitch = 170 * np.exp(-t * 9) + 60
    thud = 0.7 * np.sin(2 * np.pi * np.cumsum(pitch) / SAMPLE_RATE) * np.exp(-t * 14)
    _save_wav(folder / "land.wav", thud * np.minimum(1, (0.35 - t) / 0.05))


if __name__ == "__main__":
    build_animation("apple", 17, 74)
    build_animation("heart", 0, 131)
    build_poses()
    build_walk_rig()
    build_backgrounds()
    build_app_icon()
    build_audio()
