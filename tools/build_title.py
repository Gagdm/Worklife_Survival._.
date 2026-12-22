"""Desenha o título do jogo: letras de banda de rock com o acabamento do resto do cenário.

    pip install numpy pillow scipy
    python tools/build_title.py

As letras são próprias, feitas só de cortes retos. As pontas da primeira e da última crescem
para baixo e abraçam o telhado do prédio. As cores são chapadas e o contorno é grosso, como
nos botões, e a última letra termina na folha da adinha.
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
FIRE = (255, 178, 62)
EMBER = (218, 72, 28)
LEAF, LEAF_SHADE = (146, 214, 12), (98, 160, 14)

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


def rounded(mask: np.ndarray, radius: float) -> np.ndarray:
    """Tira o fio das pontas, para combinar com o traço macio do cenário."""
    core = ndimage.distance_transform_edt(mask) > radius
    return ndimage.distance_transform_edt(~core) < radius


def flames(size: tuple, scale: float, base: float) -> np.ndarray:
    """Área abaixo de uma linha de dentes inclinados, que corta as letras como um raio."""
    points = [(0, 400), (0, base)]
    for step in range(60):
        x = step * 34
        points += (
            [(x + 23, base - 13), (x + 17, base + 9)]
            if step % 2
            else [(x + 27, base - 6), (x + 22, base + 6)]
        )
    points += [(3000, base), (3000, 400)]
    image = Image.new("1", size)
    ImageDraw.Draw(image).polygon([(x * scale, y * scale) for x, y in points], 1)
    return np.array(image)


def leaf(size: tuple, scale: float, tip: tuple) -> tuple[np.ndarray, np.ndarray]:
    """A folha que nasce na ponta da lâmina, e a metade de baixo, mais escura."""
    t = np.linspace(0, 1, 60)
    spine = np.stack([46 * t, -30 * t - 10 * np.sin(np.pi * t)])
    belly = np.sin(np.pi * t**0.8)
    across = np.array([0.55, 0.84])
    masks = []
    for upper, lower in ((-13, 13), (0, 13)):
        sides = [spine + across[:, None] * belly * reach for reach in (upper, lower)]
        shape = np.concatenate([sides[0], sides[1][:, ::-1]], axis=1).T + tip
        image = Image.new("1", size)
        ImageDraw.Draw(image).polygon([tuple(point) for point in shape * scale], 1)
        masks.append(np.array(image))
    return masks[0], masks[1]


def lowered(mask: np.ndarray, distance: float) -> np.ndarray:
    """A forma e o rastro que ela deixa ao descer."""
    size = int(distance)
    return ndimage.maximum_filter1d(mask, size, axis=0, mode="constant", origin=(size - 1) // 2)


def main() -> None:
    text = "WORKLIFE SURVIVAL"
    letters, width = outlines(text)
    margin = 34
    scale = WIDTH * SAMPLES / (width + 2 * margin + 52)
    size = (WIDTH * SAMPLES, int(240 * scale))

    image = Image.new("1", size)
    draw = ImageDraw.Draw(image)
    for shapes in letters:
        for order, shape in enumerate(shapes):
            points = (stretched(point, width) for point in shape)
            draw.polygon([((x + margin) * scale, (y + 26) * scale) for x, y in points], 1 - order)
    face = rounded(np.array(image), 1.6 * scale)
    tip = stretched((width + 26, 62), width)
    green, shade = leaf(size, scale, (tip[0] + margin, tip[1] + 26))

    canvas = np.zeros((*face.shape, 4), np.float32)
    outside = ndimage.distance_transform_edt(~(face | green))
    # O volume desce dentro do próprio contorno, como a borda de baixo dos botões.
    canvas[lowered(outside < 7 * scale, 9 * scale)] = (*INK, 255)
    canvas[face] = (*PAPER, 255)
    # Lascas de cor menores que um dente parecem sujeira.
    fire = face & flames(size, scale, 86)
    pieces, count = ndimage.label(fire & ~flames(size, scale, 110))
    areas = ndimage.sum_labels(pieces > 0, pieces, range(count + 1))
    canvas[fire] = (*FIRE, 255)
    canvas[(areas < (7 * scale) ** 2)[pieces] & (pieces > 0)] = (*EMBER, 255)
    canvas[face & flames(size, scale, 110)] = (*EMBER, 255)
    canvas[green] = (*LEAF, 255)
    canvas[shade] = (*LEAF_SHADE, 255)
    picture = Image.fromarray(canvas.astype(np.uint8), "RGBA")
    picture = picture.resize((WIDTH, size[1] // SAMPLES), Image.Resampling.LANCZOS)
    picture = picture.crop((0, 0, WIDTH, picture.getbbox()[3]))
    picture.save(OUTPUT, quality=92, method=6)
    print(picture.size, OUTPUT.stat().st_size)


if __name__ == "__main__":
    main()
