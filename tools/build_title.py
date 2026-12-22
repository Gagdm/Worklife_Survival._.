"""Desenha o título do jogo: letras de banda de rock com o acabamento do resto do cenário.

    pip install numpy pillow scipy
    python tools/build_title.py

As letras são próprias, feitas de cortes retos. O "O" é uma maçã, no vermelho da adinha. As
pontas da primeira e da última letra crescem para baixo e abraçam o telhado do prédio. Cada
letra tem a borda de baixo mais escura e o contorno grosso, como os botões.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

OUTPUT = Path(__file__).resolve().parent.parent / "shared" / "images" / "title.webp"
WIDTH = 2400
SAMPLES = 2  # desenha maior e reduz, para as bordas ficarem lisas

INK = (62, 27, 4)
PAPER = (255, 246, 226)
RED, RED_SHADE, RED_LIGHT = (218, 52, 23), (170, 34, 14), (240, 96, 58)
LEAF, LEAF_SHADE = (146, 214, 12), (98, 160, 14)


def apple() -> tuple:
    """O "O": corpo largo, com a covinha em cima e os dois pés embaixo."""
    t = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    x = 47 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.82
    y = -46 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.8
    y += np.where(y < 0, 9 * np.exp(-((x / 15) ** 2)), -5 * np.exp(-((x / 11) ** 2)))
    x *= 1 - 0.07 * y / 46
    hole = [(47 + 13 * np.cos(angle), 56 + 15 * np.sin(angle)) for angle in t]
    return 94, [list(zip(47 + x, 55 + y)), hole]


# Letra: largura e contornos em um quadro de 100 de altura. O segundo contorno é o furo.
LETTERS = {
    "W": (124, [[(-14, 0), (30, 0), (42, 58), (52, 14), (72, 14), (82, 58), (94, 0), (128, 0),
                 (102, 100), (76, 100), (62, 60), (48, 100), (32, 130), (22, 100), (2, 14)]]),
    "O": apple(),
    "R": (84, [[(-6, 0), (66, 0), (82, 16), (82, 46), (68, 58), (88, 100), (56, 100), (42, 64),
                (27, 64), (27, 100), (0, 100), (0, 12)],
               [(27, 23), (51, 23), (55, 27), (55, 38), (51, 42), (27, 42)]]),
    "K": (84, [[(-6, 0), (27, 0), (27, 37), (52, 0), (90, 0), (54, 46), (90, 100), (56, 100),
                (36, 67), (27, 79), (27, 100), (0, 100), (0, 12)]]),
    "L": (72, [[(-6, 0), (27, 0), (27, 75), (80, 75), (70, 100), (0, 100), (0, 12)]]),
    "I": (27, [[(-6, 0), (27, 0), (27, 88), (33, 100), (0, 100), (0, 12)]]),
    "F": (66, [[(-6, 0), (74, 0), (64, 25), (27, 25), (27, 40), (60, 40), (50, 63), (27, 63),
                (27, 100), (0, 100), (0, 12)]]),
    "E": (70, [[(-6, 0), (76, 0), (66, 25), (27, 25), (27, 38), (60, 38), (50, 60), (27, 60),
                (27, 75), (78, 75), (68, 100), (0, 100), (0, 12)]]),
    "S": (78, [[(16, 0), (86, 0), (72, 25), (32, 25), (27, 30), (27, 36), (31, 40), (64, 40),
                (79, 55), (79, 84), (63, 100), (-8, 100), (6, 75), (47, 75), (52, 70), (52, 66),
                (48, 62), (16, 62), (0, 47), (0, 16)]]),
    "U": (82, [[(-6, 0), (27, 0), (27, 70), (32, 75), (50, 75), (55, 70), (55, 0), (88, 0),
                (82, 12), (82, 84), (66, 100), (16, 100), (0, 84), (0, 12)]]),
    "V": (88, [[(-8, 0), (28, 0), (44, 60), (60, 0), (96, 0), (60, 100), (28, 100)]]),
    "A": (88, [[(30, 0), (58, 0), (92, 100), (60, 100), (55, 80), (33, 80), (28, 100), (-4, 100)],
               [(38, 58), (50, 58), (44, 34)]]),
}  # fmt: skip
# O último L vira uma lâmina.
BLADE = (92, [[(-6, 0), (27, 0), (27, 75), (118, 66), (64, 101), (18, 130), (0, 100), (0, 12)]])
GAP, SPACE = 17, 52
MARGIN, TOP, HEIGHT = 40, 36, 260


class Sheet:
    """A folha de desenho, medida nas unidades das letras."""

    def __init__(self, width: float) -> None:
        self.width = width
        self.scale = WIDTH * SAMPLES / (width + 2 * MARGIN)
        self.size = WIDTH * SAMPLES, int(HEIGHT * self.scale)

    def fill(self, *shapes: list) -> np.ndarray:
        """Área dentro do primeiro contorno, menos os furos."""
        image = Image.new("1", self.size)
        draw = ImageDraw.Draw(image)
        for order, shape in enumerate(shapes):
            points = [(x * self.scale, y * self.scale) for x, y in shape]
            draw.polygon(points, 0 if order else 1)
        return np.array(image)

    def placed(self, x: float, y: float) -> tuple:
        """As letras crescem do meio para as pontas, no caimento do telhado."""
        side = abs(2 * x / self.width - 1)
        return x + MARGIN, TOP + y * (0.93 + 0.5 * side**1.25)


def word(text: str, last: tuple | None = None) -> tuple[list, float]:
    """Contornos de cada letra, já em linha, e a largura da palavra."""
    letters, x = [], 0.0
    for index, letter in enumerate(text):
        width, shapes = last if last and index == len(text) - 1 else LETTERS[letter]
        letters.append([[(x + px, py) for px, py in shape] for shape in shapes])
        x += width + GAP
    return letters, x - GAP


def rounded(mask: np.ndarray, radius: float) -> np.ndarray:
    """Tira o fio das pontas, para combinar com o traço macio do cenário."""
    core = ndimage.distance_transform_edt(mask) > radius
    return ndimage.distance_transform_edt(~core) < radius


def lowered(mask: np.ndarray, distance: float) -> np.ndarray:
    """A forma e o rastro que ela deixa ao descer."""
    size = int(distance)
    return ndimage.maximum_filter1d(mask, size, axis=0, mode="constant", origin=(size - 1) // 2)


def leaf(x: float, y: float) -> tuple[list, list]:
    """A folha que nasce em (x, y), e a metade de baixo dela, mais escura."""
    t = np.linspace(0, 1, 60)
    spine = np.stack([38 * t, -25 * t - 8 * np.sin(np.pi * t)])
    belly = np.sin(np.pi * t**0.8) * np.array([[0.55], [0.84]])
    halves = []
    for reach in (-10.5, 0):
        edge = np.concatenate([spine + belly * reach, (spine + belly * 10.5)[:, ::-1]], axis=1)
        halves.append([(x + px, y + py) for px, py in edge.T])
    return halves[0], halves[1]


def main() -> None:
    words = word("WORKLIFE"), word("SURVIVAL", last=BLADE)
    # As duas palavras têm oito letras e ficam com a mesma largura.
    half = max(width for _, width in words)
    sheet = Sheet(2 * half + SPACE)
    face = np.zeros(sheet.size[::-1], bool)
    for (letters, width), start in zip(words, (0, half + SPACE)):
        for shapes in letters:
            stretch = half / width
            face |= sheet.fill(
                *([sheet.placed(start + x * stretch, y) for x, y in shape] for shape in shapes)
            )
    scale = sheet.scale
    face = rounded(face, 2.2 * scale)

    middle = MARGIN + (LETTERS["W"][0] + GAP + 47) * half / words[0][1]
    twig = [(-5, 54), (6, 54), (3, 34), (-9, 30), (-11, 36), (-6, 40)]
    stem = sheet.fill([(middle + x, y) for x, y in twig])
    green, shade = (sheet.fill(shape) for shape in leaf(middle + 2, 42))

    around = ndimage.distance_transform_edt(~face)
    canvas = np.zeros((*face.shape, 4), np.float32)
    layers = (
        (lowered(around < 9.5 * scale, 10 * scale), INK),
        (ndimage.distance_transform_edt(~(green | stem)) < 4.5 * scale, INK),
        (around < 4.6 * scale, PAPER),
        (face, RED),
        (face & ~np.roll(face, -int(9 * scale), axis=0), RED_SHADE),
        (face & ~np.roll(face, int(6 * scale), axis=0), RED_LIGHT),
        (stem, INK),
        (green, LEAF),
        (shade, LEAF_SHADE),
    )
    for area, color in layers:
        canvas[area] = (*color, 255)
    picture = Image.fromarray(canvas.astype(np.uint8), "RGBA")
    picture = picture.resize((WIDTH, sheet.size[1] // SAMPLES), Image.Resampling.LANCZOS)
    picture = picture.crop((0, 0, WIDTH, picture.getbbox()[3]))
    picture.save(OUTPUT, quality=92, method=6)
    print(picture.size)


if __name__ == "__main__":
    main()
