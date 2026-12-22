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
LEAF_GREEN = (150, 217, 12)
STEM_INK = (29, 33, 31)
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
        # "okays" só serve de base para "cheer".
        if not name.startswith("run") and name != "okays":
            _save(_pose(name), folder / f"{name}.webp")
    for name, build in REACTIONS.items():
        _save(build(), folder / f"{name}.webp")


# --------------------------------------------------------------------------- reações

# Centro e raio interno das lentes, na moldura.
LENSES = ((175.6, 225), (341.8, 225))
HAPPY_SHIFT = -10  # a pose "happy" fica um pouco mais à esquerda
LENS_RADIUS = 66
SPIRAL_INK = (92, 96, 95)
TEETH = (255, 224, 120)


def _area(left: float, top: float, right: float, bottom: float) -> tuple[slice, slice]:
    return (
        slice(round(top * DETAIL), round(bottom * DETAIL)),
        slice(round(left * DETAIL), round(right * DETAIL)),
    )


def _painted(image: Image.Image, paint) -> Image.Image:
    """Desenha por cima no dobro do tamanho e reduz, para as bordas ficarem suaves."""
    scale = DETAIL * 2
    layer = Image.new("RGBA", (FRAME[0] * scale, FRAME[1] * scale))
    paint(ImageDraw.Draw(layer), scale)
    return Image.alpha_composite(image, layer.resize(image.size, Image.LANCZOS))


def _stroke(draw: ImageDraw.ImageDraw, points: list, width: float, color: tuple) -> None:
    draw.line(points, fill=color, width=round(width), joint="curve")
    r = width / 2
    for x, y in (points[0], points[-1]):
        draw.ellipse([x - r, y - r, x + r, y + r], fill=color)


def _without_mouth() -> Image.Image:
    pixels = np.asarray(_pose("normal")).copy()
    y, x = np.mgrid[: pixels.shape[0], : pixels.shape[1]] / DETAIL
    mouth = (x > 236) & (x < 282) & (y > 258) & (y < 278)
    for left, top in LENSES:
        mouth &= np.hypot(x - left, y - top) > LENS_RADIUS + 7
    pixels[mouth] = ADINHA_RED
    return Image.fromarray(pixels)


def _cheer() -> Image.Image:
    """Braço levantado, de olho aberto. A piscadinha é animada pelo jogo."""
    pixels = np.asarray(_pose("okays")).copy()
    lens = _area(262, 140, 430, 300)
    pixels[lens] = np.asarray(_pose("normal"))[lens]
    return Image.fromarray(pixels)


def _awkward() -> Image.Image:
    """Sorriso amarelo e gotas de suor."""

    def grin(draw: ImageDraw.ImageDraw, scale: int) -> None:
        box = [value * scale for value in (223, 262, 294, 294)]
        draw.rounded_rectangle(box, 14 * scale, TEETH, STEM_INK, 5 * scale)
        for x in (241, 258.5, 276):
            _stroke(draw, [(x * scale, 266 * scale), (x * scale, 290 * scale)], 3 * scale, STEM_INK)
        _stroke(draw, [(227 * scale, 278 * scale), (290 * scale, 278 * scale)], 3 * scale, STEM_INK)

    pixels = np.asarray(_painted(_without_mouth(), grin)).copy()
    # As gotas são as da pose "despair".
    spot = _area(60, 95, 135, 165)
    sad = np.asarray(_pose("despair"))[spot]
    drops = sad[..., 2].astype(int) > sad[..., 0].astype(int) + 60
    pixels[spot][drops] = sad[drops]
    return Image.fromarray(pixels)


def _dizzy() -> Image.Image:
    """Olhos em espiral e boca torta."""

    def face(draw: ImageDraw.ImageDraw, scale: int) -> None:
        for (x, y), side in zip(LENSES, (1, -1)):
            box = [(x - 51) * scale, (y - 51) * scale, (x + 51) * scale, (y + 51) * scale]
            draw.ellipse(box, fill=(248, 255, 252))
            turns = np.linspace(0, 2.6 * 2 * np.pi, 150)
            reach = np.linspace(3, 43, 150)
            spiral_x = (x + side * np.cos(turns) * reach) * scale
            spiral_y = (y + np.sin(turns) * reach) * scale
            _stroke(draw, list(zip(spiral_x, spiral_y)), 7 * scale, SPIRAL_INK)
        wave_x = np.linspace(234, 284, 51)
        wave_y = 277 + 6 * np.sin((wave_x - 234) / 50 * 3 * np.pi)
        _stroke(draw, list(zip(wave_x * scale, wave_y * scale)), 5.5 * scale, STEM_INK)

    return _painted(_without_mouth(), face)


def _shrug() -> Image.Image:
    """Dá de ombros: a frente da pose normal com os braços erguidos da queda."""
    pixels = np.asarray(_without_mouth()).copy()
    rows = _area(0, 214, FRAME[0], 331)
    back = np.roll(np.asarray(_pose("fallFrame2")), 4 * DETAIL, axis=1)[rows]
    # O miolo do corpo continua igual; só os lados mudam.
    sides = np.ones(back.shape[:2], dtype=bool)
    sides[:, 100 * DETAIL : 418 * DETAIL] = False
    front = pixels[rows]
    front[sides] = 0
    arms = sides & (back[..., 3] > 0) & (back[..., 0] > 100)
    front[arms] = ADINHA_RED
    front[..., 3][arms] = back[..., 3][arms]

    def mouth(draw: ImageDraw.ImageDraw, scale: int) -> None:
        points = [((240 + i) * scale, (274 - i * 0.16) * scale) for i in range(38)]
        _stroke(draw, points, 5.5 * scale, STEM_INK)

    return _painted(Image.fromarray(pixels), mouth)


REACTIONS = {"cheer": _cheer, "awkward": _awkward, "dizzy": _dizzy, "shrug": _shrug}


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
    # Onde a peça encostava no corpo, a borda vinha misturada com o vermelho dele.
    reddish = crown & (red > green + 30)
    near_leaf = np.asarray(
        Image.fromarray((opaque & leaf).astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(7))
    )
    for near, color, amount in (
        (near_leaf > 0, LEAF_GREEN, green / LEAF_GREEN[1]),
        (near_leaf == 0, STEM_INK, 1 - red / ADINHA_RED[0]),
    ):
        edge = reddish & near
        crown_image[edge, :3] = color
        crown_image[edge, 3] = np.clip(amount[edge] * 255, 0, 255)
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


# O ícone é desenhado no dobro do tamanho e reduzido no fim.
ICON = 2048
LID = (236, 152, 137)
STAR = (255, 211, 92)
# Cor do centro, da borda e dos raios de luz do fundo.
ICON_LIGHT = (160, 232, 255), (30, 164, 238), (208, 246, 255)
ICON_DARK = (52, 66, 118), (17, 20, 44), (84, 100, 160)


def _sunburst(colors: tuple) -> Image.Image:
    """Céu com raios de luz, como o da tela inicial."""
    y, x = np.mgrid[:ICON, :ICON].astype(np.float32)
    x, y = x - ICON * 0.52, y - ICON * 0.5
    reach = np.hypot(x, y) / (ICON * 0.72)
    center, edge, ray = (np.array(color, dtype=np.float32) for color in colors)
    mix = np.clip(reach, 0, 1)[..., None]
    pixels = center * (1 - mix) + edge * mix
    rays = np.clip(np.sin(np.arctan2(y, x) * 9 + 0.3) * reach * 160 + 0.5, 0, 1)[..., None] * 0.36
    pixels = pixels * (1 - rays) + ray * rays
    return Image.fromarray(pixels.round().astype(np.uint8)).convert("RGBA")


def _winking() -> Image.Image:
    """A pose feliz com o olho direito fechado, traçada mais grossa para tamanhos pequenos."""

    def eyes(draw: ImageDraw.ImageDraw, scale: int) -> None:
        def disc(x: float, y: float, r: float, color: tuple) -> None:
            draw.ellipse(
                [(x - r) * scale, (y - r) * scale, (x + r) * scale, (y + r) * scale], color
            )

        other, (x, y) = ((x + HAPPY_SHIFT, y) for x, y in LENSES)
        disc(x, y, LENS_RADIUS + 6, STEM_INK)
        disc(x, y, LENS_RADIUS, LID)
        for angle in np.linspace(0.06, 0.94, 160) * np.pi:
            thick = 5 + 4 * np.sin(angle)
            disc(x + np.cos(angle) * 46, y - 12 + np.sin(angle) * 32, thick, STEM_INK)
        disc(other[0] + 13, other[1] - 15, 10, (248, 255, 252))  # um brilho no olho aberto

    return _painted(_pose("happy"), eyes)


def _thumbs_up() -> Image.Image:
    """Mão fechada com o polegar para cima, com o mesmo traço dos óculos."""
    image = Image.new("RGBA", (900, 900))
    draw = ImageDraw.Draw(image)
    for grow, color in ((30, STEM_INK), (0, ADINHA_RED)):
        width = 95 + grow
        draw.line([(300, 440), (285, 250)], color, width * 2)
        for x, y in ((300, 440), (285, 250)):
            draw.ellipse([x - width, y - width, x + width, y + width], color)
        box = [170 - grow, 400 - grow, 650 + grow, 800 + grow]
        draw.rounded_rectangle(box, 140 + grow, color)
    for y in (500, 600, 700):
        _stroke(draw, [(500, y), (610, y)], 28, STEM_INK)
    return image.rotate(9, Image.BICUBIC)


def _draw_icon_star(image: Image.Image, x: float, y: float, size: float, turn: float) -> None:
    angles = np.radians(turn) + np.arange(8) * np.pi / 4
    reach = np.where(np.arange(8) % 2 == 0, size, size * 0.42)
    points = list(zip(x + np.cos(angles) * reach, y + np.sin(angles) * reach))
    draw = ImageDraw.Draw(image)
    draw.line([*points, *points[:2]], STEM_INK, 60, joint="curve")
    draw.polygon(points, STAR)


def _icon(background: Image.Image) -> Image.Image:
    """Adinha piscando, com uma estrela no olho e o polegar para cima.

    São poucos elementos, grandes e dentro da área que o iOS não corta.
    """
    adinha = _winking()
    zoom = 4.3 / DETAIL
    size = round(adinha.width * zoom), round(adinha.height * zoom)
    adinha = adinha.resize(size, Image.LANCZOS).rotate(-7, Image.BICUBIC, expand=True)
    corner = round(ICON * 0.545 - adinha.width / 2), round(ICON * 0.5 - adinha.height / 2)
    background.alpha_composite(adinha, corner)
    background.alpha_composite(_thumbs_up(), (40, 1010))
    _draw_icon_star(background, 1765, 760, 230, 12)
    _draw_icon_star(background, 1870, 1170, 76, -8)
    return background.resize((ICON // 2, ICON // 2), Image.LANCZOS)


def build_app_icon() -> None:
    """Ícones de 1024 × 1024, o tamanho que a Apple pede: o sistema gera os menores.

    São três versões: clara, escura e a de um tom só, que o iOS colore.
    """
    folder = IOS_ICON.parent
    folder.mkdir(parents=True, exist_ok=True)
    light = _icon(_sunburst(ICON_LIGHT))
    light.convert("RGB").save(IOS_ICON, optimize=True)
    dark = _icon(_sunburst(ICON_DARK))
    dark.convert("RGB").save(folder / "AppIcon-Dark.png", optimize=True)
    tinted = _icon(Image.new("RGBA", (ICON, ICON), (0, 0, 0, 255))).convert("L")
    # O vermelho fica escuro em cinza; clarear mantém a silhueta visível.
    tinted = tinted.point(lambda value: round(255 * (value / 255) ** 0.72))
    tinted.save(folder / "AppIcon-Tinted.png", optimize=True)

    # Na janela do Python não há máscara do sistema, então os cantos já vêm redondos.
    mask = Image.new("L", (ICON, ICON))
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, ICON - 1, ICON - 1], ICON * 0.225, 255)
    light.putalpha(mask.resize(light.size, Image.LANCZOS))
    light.resize((256, 256), Image.LANCZOS).save(SHARED / "images" / "icon.webp", lossless=True)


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
