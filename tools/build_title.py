"""Desenha o título do jogo como o letreiro de uma banda de metal.

    pip install numpy pillow scipy
    python tools/build_title.py

As letras são próprias, feitas só de cortes retos, como chapas de aço. As pontas da primeira
e da última crescem para baixo e abraçam o telhado do prédio.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

OUTPUT = Path(__file__).resolve().parent.parent / "shared" / "images" / "title.webp"
WIDTH = 2400
SAMPLES = 2  # desenha maior e reduz, para as bordas ficarem lisas

INK = (30, 14, 12)
BLOOD = (150, 24, 14)
STEEL = [(62, 66, 78), (104, 111, 126), (158, 167, 182), (214, 221, 230), (255, 255, 255)]

# Letra: largura e contornos em um quadro de 100 de altura. O segundo contorno é o furo.
LETTERS = {
    "W": (124, [[(-16, 0), (30, 0), (42, 60), (52, 18), (72, 18), (82, 60), (94, 0), (128, 0),
                 (100, 100), (76, 100), (62, 58), (46, 100), (30, 128), (20, 100), (2, 14)]]),
    "O": (84, [[(16, 0), (68, 0), (84, 16), (84, 84), (68, 100), (16, 100), (0, 84), (0, 16)],
               [(32, 25), (52, 25), (57, 30), (57, 70), (52, 75), (32, 75), (27, 70), (27, 30)]]),
    "R": (84, [[(-6, 0), (66, 0), (82, 16), (82, 46), (68, 58), (92, 112), (56, 100), (42, 64),
                (27, 64), (27, 100), (0, 100), (0, 12)],
               [(27, 23), (51, 23), (55, 27), (55, 38), (51, 42), (27, 42)]]),
    "K": (84, [[(-6, 0), (27, 0), (27, 37), (52, 0), (88, -4), (54, 46), (94, 112), (56, 100),
                (36, 67), (27, 79), (27, 100), (0, 100), (0, 12)]]),
    "L": (68, [[(-6, 0), (27, 0), (27, 74), (74, 70), (62, 100), (0, 100), (0, 12)]]),
    "I": (27, [[(-6, 0), (27, 0), (27, 88), (33, 100), (0, 100), (0, 12)]]),
    "F": (66, [[(-6, 0), (78, -4), (64, 25), (27, 25), (27, 40), (60, 38), (50, 63), (27, 63),
                (27, 92), (13, 112), (0, 92), (0, 12)]]),
    "E": (70, [[(-6, 0), (80, -4), (64, 25), (27, 25), (27, 38), (60, 36), (50, 60), (27, 60),
                (27, 75), (80, 71), (66, 100), (0, 100), (0, 12)]]),
    "S": (78, [[(16, 0), (90, -4), (72, 25), (32, 25), (27, 30), (27, 36), (31, 40), (64, 40),
                (79, 55), (79, 84), (63, 100), (-12, 106), (6, 75), (47, 75), (52, 70), (52, 66),
                (48, 62), (16, 62), (0, 47), (0, 16)]]),
    "U": (82, [[(-6, 0), (27, 0), (27, 70), (32, 75), (50, 75), (55, 70), (55, 0), (88, 0),
                (82, 12), (82, 84), (66, 100), (16, 100), (0, 84), (0, 12)]]),
    "V": (88, [[(-8, 0), (28, 0), (44, 60), (60, 0), (96, 0), (58, 96), (44, 118), (30, 96)]]),
    "A": (88, [[(30, 0), (58, 0), (96, 104), (60, 100), (55, 80), (33, 80), (28, 100), (-8, 104)],
               [(38, 58), (50, 58), (44, 34)]]),
}  # fmt: skip
# O último L vira uma lâmina.
BLADE = (100, [[(-6, 0), (27, 0), (27, 74), (128, 62), (62, 102), (14, 128), (0, 100), (0, 12)]])
GAP, SPACE = 17, 44


def outlines(text: str) -> tuple[list, float]:
    """Contornos de cada letra, já em linha, e a largura do conjunto."""
    letters, x = [], 0.0
    for index, letter in enumerate(text):
        if letter == " ":
            x += SPACE
            continue
        width, shapes = BLADE if index == len(text) - 1 else LETTERS[letter]
        letters.append([[(x + px, py) for px, py in shape] for shape in shapes])
        x += width + GAP
    return letters, x - GAP


def stretched(point: tuple, width: float) -> tuple:
    """As letras das pontas são mais altas, e o conjunto fica em arco."""
    x, y = point
    side = abs(2 * x / width - 1)
    return x, y * (1 + 0.5 * side**2.4) - 10 * side**2.4


def chisel(mask: np.ndarray) -> np.ndarray:
    """Tom de aço de cada ponto, como se a letra fosse talhada até uma aresta no meio."""
    height = ndimage.gaussian_filter(ndimage.distance_transform_edt(mask), 4)
    down, right = np.gradient(height)
    light = -(0.82 * down + 0.45 * right) / np.maximum(np.hypot(down, right), 1e-6)
    # `light` é negativo nas faces viradas para a luz, que vem de cima e da esquerda.
    return np.digitize(-light, [-0.75, -0.15, 0.3, 0.78])


def lowered(mask: np.ndarray, distance: float) -> np.ndarray:
    """A forma e o rastro que ela deixa ao descer."""
    size = int(distance)
    return ndimage.maximum_filter1d(mask, size, axis=0, mode="constant", origin=(size - 1) // 2)


def main() -> None:
    text = "WORKLIFE SURVIVAL"
    letters, width = outlines(text)
    margin = 34
    scale = WIDTH * SAMPLES / (width + 2 * margin + 26)
    size = (WIDTH * SAMPLES, int(240 * scale))

    whole = np.zeros(size[::-1], bool)
    tones = np.zeros(size[::-1], np.uint8)
    for shapes in letters:
        image = Image.new("1", size)
        draw = ImageDraw.Draw(image)
        for order, shape in enumerate(shapes):
            points = (stretched(point, width) for point in shape)
            draw.polygon([((x + margin) * scale, (y + 26) * scale) for x, y in points], 1 - order)
        left, top, right, bottom = image.getbbox()
        area = np.s_[top - 1 : bottom + 1, left - 1 : right + 1]
        mask = np.array(image)[area]
        tones[area][mask] = chisel(mask)[mask]
        whole[area] |= mask

    outside = ndimage.distance_transform_edt(~whole)
    canvas = np.zeros((*whole.shape, 4), np.float32)
    # O volume desce em vermelho escuro, dentro de um contorno só.
    canvas[lowered(outside < 9 * scale, 10 * scale)] = (*INK, 255)
    canvas[lowered(outside < 5.5 * scale, 7 * scale)] = (*BLOOD, 255)
    canvas[outside < 3 * scale] = (*INK, 255)
    canvas[whole] = np.array([(*color, 255) for color in STEEL], np.float32)[tones[whole]]
    picture = Image.fromarray(canvas.astype(np.uint8), "RGBA")
    picture = picture.resize((WIDTH, size[1] // SAMPLES), Image.Resampling.LANCZOS)
    picture = picture.crop((0, 0, WIDTH, picture.getbbox()[3]))
    picture.save(OUTPUT, quality=92, method=6)
    print(picture.size, OUTPUT.stat().st_size)


if __name__ == "__main__":
    main()
