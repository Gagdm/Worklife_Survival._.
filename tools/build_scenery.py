"""Desenha a cidade da tela inicial e a entrada do prédio, da tela final.

A cidade vai para shared/content/scenery.json. A entrada é o mesmo prédio visto
da calçada e vira a imagem shared/images/backgrounds/doorway.webp.

A cidade é feita só de formas simples (retângulo, polígono, elipse), as mesmas
do desenho da primeira versão. Como cada jogo desenha as formas direto na tela,
nada perde definição no zoom nem em telas Retina.

    pip install pillow
    python tools/build_scenery.py

Cada camada tem uma profundidade: 0 fica parada como o céu, 1 acompanha o
prédio principal e mais de 1 passa na frente dele (paralaxe).

Formas: ["r", cor, x, y, largura, altura], ["p", cor, x1, y1, x2, y2, ...] e
["e", cor, centro x, centro y, raio x, raio y].
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from PIL import Image, ImageDraw

SHARED = Path(__file__).resolve().parent.parent / "shared"
OUTPUT = SHARED / "content/scenery.json"
DOORWAY = SHARED / "images/backgrounds/doorway.webp"
CENTER = 756
LEFT, RIGHT, FLOOR = -620, 2130, 1420  # sobra para telas largas, altas e para a paralaxe

WALL, WALL_LIGHT, WALL_DARK = "#7E3F11", "#955021", "#653009"
GLASS, GLASS_LIGHT, GLASS_DARK = "#FFB94E", "#FFD084", "#F29B31"
CREAM, CREAM_DARK = "#FFEBB9", "#EBCB87"
INK = "#1D211F"

Shape = list


def mix(a: str, b: str, t: float) -> str:
    one, two = (tuple(int(c[i : i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(one, two))


def rect(color: str, x: float, y: float, w: float, h: float) -> Shape:
    return ["r", color, round(x, 1), round(y, 1), round(w, 1), round(h, 1)]


def poly(color: str, *points: float) -> Shape:
    return ["p", color, *(round(value, 1) for value in points)]


def oval(color: str, x: float, y: float, rx: float, ry: float) -> Shape:
    return ["e", color, round(x, 1), round(y, 1), round(rx, 1), round(ry, 1)]


# --------------------------------------------------------------------------- céu


def cloud(x: float, y: float, size: float, color: str) -> list[Shape]:
    """Nuvem recortada: base reta e três topos redondos."""
    s = size
    return [
        oval(color, x - 62 * s, y - 16 * s, 34 * s, 26 * s),
        oval(color, x - 14 * s, y - 34 * s, 44 * s, 40 * s),
        oval(color, x + 42 * s, y - 20 * s, 38 * s, 30 * s),
        oval(color, x - 82 * s, y - 2 * s, 18 * s, 14 * s),
        oval(color, x + 82 * s, y - 2 * s, 18 * s, 14 * s),
        rect(color, x - 82 * s, y - 16 * s, 164 * s, 28 * s),
    ]


def sky() -> list[Shape]:
    """Halos claros atrás do prédio, no lugar do brilho do céu original."""
    base = "#4AD4FF"
    rings = ((900, 0.16), (720, 0.32), (550, 0.48), (390, 0.62))
    return [oval(mix(base, "#FFFFFF", t), CENTER, 560, r, r) for r, t in rings]


# --------------------------------------------------------------------------- prédios


def windows(
    x: float, y: float, w: float, h: float, size: tuple, gap: tuple, colors: list, chance
) -> list[Shape]:
    """Grade de janelas centralizada na fachada. Cor None deixa o vão apagado."""
    columns = max(1, int((w - gap[0]) // (size[0] + gap[0])))
    margin = (w - columns * size[0] - (columns - 1) * gap[0]) / 2
    shapes, top = [], y + gap[1] * 1.3
    while top + size[1] < y + h:
        for column in range(columns):
            color = chance.choice(colors)
            if color:
                left = x + margin + column * (size[0] + gap[0])
                shapes.append(rect(color, left, top, *size))
        top += size[1] + gap[1]
    return shapes


def rooftop(kind: str, x: float, y: float, w: float, color: str) -> list[Shape]:
    middle = x + w / 2
    if kind == "antenna":
        return [rect(color, middle - 1.5, y - 64, 3, 64), rect(color, middle - 10, y - 46, 20, 3),
                rect(color, middle - 6, y - 56, 12, 3)]  # fmt: skip
    if kind == "tank":
        left = x + w * 0.58
        return [
            rect(color, left + 4, y - 18, 4, 18), rect(color, left + 32, y - 18, 4, 18),
            rect(color, left, y - 48, 40, 32),
            poly(color, left - 4, y - 48, left + 20, y - 64, left + 44, y - 48),
        ]  # fmt: skip
    if kind == "step":
        return [rect(color, x + w * 0.18, y - 26, w * 0.64, 26),
                rect(color, x + w * 0.34, y - 44, w * 0.32, 18)]  # fmt: skip
    if kind == "slope":
        return [poly(color, x, y, x + w, y, x + w, y - 40)]
    if kind == "gable":
        return [poly(color, x, y, middle, y - 30, x + w, y)]
    if kind == "box":
        return [rect(color, x + w * 0.16, y - 16, w * 0.26, 16)]
    return []


def tower(x, y, w, color, kind, chance, glass, size, gap, side=0.16) -> list[Shape]:
    """Um prédio: volume, lateral na sombra, platibanda, telhado e janelas."""
    dark = mix(color, "#5A2B08", side)
    shade = w * 0.2 if x + w / 2 < CENTER else -w * 0.2
    shapes = rooftop(kind, x, y, w, dark)
    shapes.append(rect(color, x, y, w, FLOOR - y))
    # O sol está atrás do prédio principal, então a sombra fica do lado de fora.
    shapes.append(rect(dark, x if shade > 0 else x + w + shade, y, abs(shade), FLOOR - y))
    shapes.append(rect(mix(color, "#FFFFFF", 0.35), x, y, w, 5))
    inner = x + shade if shade > 0 else x
    shapes += windows(inner, y, w - abs(shade), 700 - (y - 420), size, gap, glass, chance)
    return shapes


def far(chance) -> list[Shape]:
    """Silhueta azulada: longe, o ar tira o contraste e puxa a cor para o céu."""
    shapes, x = [], LEFT
    kinds = ["", "antenna", "step", "", "slope", "box", "tank"]
    while x < RIGHT:
        width = chance.choice((58, 70, 84, 100))
        # Os mais altos ficam perto do centro e formam um vale para o título.
        height = 285 + 150 * min(1, abs(x + width / 2 - CENTER) / 900) + chance.uniform(-52, 70)
        color = chance.choice(("#B4E4F2", "#A6DDF0", "#BFE9F3"))
        kind = chance.choice(kinds)
        shapes += rooftop(kind, x, height, width, color)
        shapes.append(rect(color, x, height, width, FLOOR - height))
        lit = mix(color, "#FFFFFF", 0.38)
        shapes += windows(x, height, width, 380, (8, 12), (11, 17), [lit, lit, None], chance)
        x += width + chance.choice((-6, 0, 14))
    return shapes


def middle(chance) -> list[Shape]:
    shapes = []
    towers = [
        (-560, 520, 120, "tank"), (-420, 455, 108, "step"), (-300, 540, 130, "box"),
        (-150, 430, 116, "antenna"), (-20, 520, 100, "slope"), (92, 392, 122, "tank"),
        (232, 470, 104, "step"), (1176, 452, 108, "slope"), (1296, 378, 126, "antenna"),
        (1440, 500, 112, "box"), (1566, 420, 118, "tank"), (1700, 520, 120, "step"),
        (1836, 440, 124, "gable"), (1980, 510, 130, "box"),
    ]  # fmt: skip
    for x, y, w, kind in towers:
        color = chance.choice(("#FBF3BE", "#F7E3A6", "#FCEBB4"))
        glass = [mix(color, "#E9A94C", 0.5), mix(color, "#E9A94C", 0.32), None]
        shapes += tower(x, y, w, color, kind, chance, glass, (14, 18), (12, 18), 0.1)
    return shapes


def near(chance) -> list[Shape]:
    shapes = []
    towers = [
        (-600, 640, 170, "box"), (-400, 560, 150, "gable"), (-220, 650, 160, "tank"),
        (-66, 560, 134, "box"), (150, 600, 128, "step"), (1250, 432, 132, "box"),
        (1400, 610, 128, "tank"), (1546, 560, 146, "gable"), (1710, 640, 160, "step"),
        (1890, 570, 170, "box"),
    ]  # fmt: skip
    for x, y, w, kind in towers:
        color = chance.choice(("#FFC863", "#F9B954", "#FFD07A"))
        glass = ["#FFF0C4", "#FFE6A6", mix(color, WALL, 0.36), mix(color, WALL, 0.24)]
        shapes += tower(x, y, w, color, kind, chance, glass, (20, 26), (16, 22), 0.2)
    return shapes


def neighbors(chance) -> list[Shape]:
    """Os dois prédios de tijolo que já ladeavam a fachada na primeira versão."""
    shapes = []
    for x, y, w, kind in (
        (-520, 690, 230, "tank"), (-270, 610, 210, "box"), (-40, 544, 190, "tank"),
        (1352, 544, 194, "box"), (1570, 620, 220, "tank"), (1810, 680, 260, "box"),
    ):  # fmt: skip
        color = "#9B4E17" if kind == "tank" else "#A4561C"
        glass = [GLASS, "#FFD58D", "#7C3A0E", "#8A430F"]
        shapes += tower(x, y, w, color, kind, chance, glass, (30, 40), (22, 30), 0.35)
        for floor in range(3):
            shapes.append(rect("#B2662C", x, y + 5 + floor * 210, w, 4))
    return shapes


# --------------------------------------------------------------------------- escritório


def pane(x: float, y: float, w: float, h: float, style: int) -> list[Shape]:
    """Janela com moldura, peitoril e um detalhe da sala lá dentro."""
    shapes = [
        rect(WALL_DARK, x - 7, y - 7, w + 14, h + 14),
        rect(GLASS, x, y, w, h),
        rect(GLASS_DARK, x, y, w, 9),
    ]
    if style == 1:  # persiana pela metade
        shapes += [rect(CREAM if row % 2 else CREAM_DARK, x, y + row * 9, w, 9) for row in range(6)]
    elif style == 2:  # estante e livros
        shapes.append(rect(GLASS_DARK, x, y + 82, w * 0.62, 6))
        for index, height in enumerate((34, 42, 30, 38)):
            shapes.append(rect(GLASS_LIGHT, x + 10 + index * 14, y + 82 - height, 10, height))
    elif style == 3:  # luminária e mesa
        lamp = x + w * 0.66
        shapes += [
            poly(GLASS_LIGHT, lamp - 8, y + 44, lamp + 8, y + 44, lamp + 34, y + h, lamp - 34,
                 y + h),
            rect(WALL, lamp - 1, y, 2, 30),
            poly(WALL, lamp - 5, y + 30, lamp + 5, y + 30, lamp + 14, y + 44, lamp - 14, y + 44),
        ]  # fmt: skip
    elif style == 5:  # a sala que a câmera mostra de perto na abertura
        shapes += room()
        shapes.append(rect(WALL_LIGHT, x - 12, y + h + 7, w + 24, 8))
        return shapes
    elif style == 4:  # planta no peitoril
        pot = x + w * 0.24
        shapes += [
            oval("#8DB52C", pot - 9, y + h - 48, 8, 22),
            oval("#7AA120", pot + 9, y + h - 44, 8, 20),
            oval("#9CC935", pot, y + h - 56, 8, 26),
            poly(CREAM, pot - 15, y + h - 26, pot + 15, y + h - 26, pot + 10, y + h, pot - 10,
                 y + h),
        ]  # fmt: skip
    shapes.append(
        poly(mix(GLASS, "#FFFFFF", 0.3), x + w * 0.5, y, x + w * 0.62, y, x + w * 0.22, y + h,
             x + w * 0.1, y + h)
        if style == 0
        else rect(GLASS_DARK, x, y + h - 5, w, 5)
    )  # fmt: skip
    shapes.append(rect(WALL_LIGHT, x - 12, y + h + 7, w + 24, 8))
    return shapes


def building() -> list[Shape]:
    """O prédio da primeira versão, com volume, cornijas, pilares e janelas."""
    shapes = [
        # Alas laterais.
        rect(WALL, 247, 444, 1018, FLOOR - 444),
        rect(WALL_DARK, 247, 444, 26, FLOOR - 444),
        rect(WALL_DARK, 1239, 444, 26, FLOOR - 444),
        rect(WALL_LIGHT, 239, 436, 1034, 12),
        rect(WALL_DARK, 247, 448, 1018, 8),
    ]
    for x in (293, 1098):
        # Vidraças altas divididas em folhas.
        shapes.append(rect(WALL_DARK, x - 7, 484, 135, FLOOR - 484))
        shapes.append(rect(GLASS, x, 491, 121, FLOOR - 491))
        shapes.append(rect(GLASS_DARK, x, 491, 121, 10))
        for start in (520, 760, 1000):
            shapes.append(poly(GLASS_LIGHT, x + 66, start, x + 96, start, x + 36, start + 170,
                               x + 6, start + 170))  # fmt: skip
        shapes.append(rect(WALL, x + 57, 491, 7, FLOOR - 491))
        shapes += [rect(WALL, x, y, 121, 8) for y in (612, 736, 860, 984, 1108)]
    shapes += [
        # Torre central.
        poly(WALL, 414, 234, 756, 168, 1098, 234, 1098, 470, 414, 470),
        rect(WALL, 414, 234, 684, FLOOR - 234),
        rect(WALL_DARK, 414, 240, 18, FLOOR - 240),
        rect(WALL_DARK, 1080, 240, 18, FLOOR - 240),
        poly(WALL_LIGHT, 400, 238, 400, 226, 756, 157, 1112, 226, 1112, 238, 756, 170),
        # Letreiro, que serve de palco para a adinha.
        rect(WALL_DARK, 482, 235, 548, 200),
        rect(CREAM_DARK, 494, 247, 524, 184),
        rect(CREAM, 494, 257, 524, 174),
    ]
    # Lâmpadas do letreiro.
    bulbs = [(488 + index * 26.8, 241) for index in range(21)]
    bulbs += [(side, 241 + index * 27) for side in (488, 1024) for index in range(1, 7)]
    shapes += [oval("#FFD98A", x, y, 4.5, 4.5) for x, y in bulbs]
    shapes += [rect(WALL_LIGHT, 470, 431, 572, 14), rect(WALL_DARK, 482, 445, 548, 7)]
    styles = ((3, 5, 1), (4, 1, 2), (0, 3, 4), (1, 2, 0))
    for row, kinds in enumerate(styles):
        y = 520.5 + row * 236
        for x, kind in zip((494.5, 684.5, 874.5), kinds):
            shapes += pane(x, y, 144, 160, kind)
        shapes.append(rect(WALL_DARK, 432, y + 192, 648, 5))
    return shapes


def room() -> list[Shape]:
    """Sala vista de perto pela janela do meio, onde a adinha passa."""
    x, y = 684.5, 520.5
    wall, dark, light = "#FFC871", "#D98A2B", "#FFDFA6"
    lamp = x + 112
    return [
        rect(wall, x, y, 144, 160),
        rect("#F6B552", x, y + 118, 144, 42),
        rect(light, x, y + 114, 144, 4),
        # Janela dos fundos com a cidade ao longe.
        rect(dark, x + 12, y + 18, 46, 58),
        rect("#A9E4F6", x + 15, y + 21, 40, 52),
        rect("#CDEFF6", x + 20, y + 44, 10, 29),
        rect("#BCE8F3", x + 31, y + 34, 9, 39),
        rect("#CDEFF6", x + 42, y + 50, 11, 23),
        rect(dark, x + 34, y + 21, 2, 52),
        # Quadro de metas.
        rect(CREAM, x + 68, y + 26, 26, 20),
        rect("#DA3417", x + 72, y + 38, 4, 5),
        rect(GLASS_DARK, x + 78, y + 34, 4, 9),
        rect("#7FA32A", x + 84, y + 30, 4, 13),
        # Luminária.
        poly(light, lamp - 8, y + 34, lamp + 8, y + 34, lamp + 30, y + 160, lamp - 30, y + 160),
        rect(INK, lamp - 0.6, y, 1.2, 24),
        poly(INK, lamp - 4, y + 24, lamp + 4, y + 24, lamp + 12, y + 35, lamp - 12, y + 35),
        # Planta no canto.
        oval("#7AA120", x + 8, y + 104, 6, 20),
        oval("#9CC935", x + 17, y + 100, 6, 24),
        poly(CREAM, x + 2, y + 122, x + 24, y + 122, x + 20, y + 142, x + 6, y + 142),
    ]


def tree(
    x: float, top: float, size: float, floor: float = FLOOR, full: bool = False
) -> list[Shape]:
    """`full` fecha a copa embaixo com mais folhagem redonda, no lugar do tronco."""
    dark, light = "#4E7A1E", "#6B9C2A"
    skirt = [
        oval(dark, x - 64 * size, top + 104 * size, 74 * size, 64 * size),
        oval(dark, x + 64 * size, top + 104 * size, 74 * size, 64 * size),
        oval(dark, x, top + 140 * size, 96 * size, 74 * size),
    ]
    return [
        rect("#5B2C0C", x - 7, top, 14, floor - top),
        *(skirt if full else []),
        oval(dark, x, top + 6, 92 * size, 78 * size),
        oval(dark, x - 58 * size, top + 44, 60 * size, 52 * size),
        oval(dark, x + 58 * size, top + 44, 60 * size, 52 * size),
        oval(light, x - 14 * size, top - 14, 66 * size, 52 * size),
        oval(light, x - 60 * size, top + 32, 38 * size, 30 * size),
        oval("#86B838", x - 26 * size, top - 30, 30 * size, 20 * size),
    ]


def garden(chance) -> list[Shape]:
    """Copas de árvore na frente de tudo, nos cantos, para dar profundidade."""
    shapes = []
    for x in (-560, -380, -190, -20, 128, 1384, 1532, 1700, 1890, 2060):
        size = chance.uniform(0.9, 1.15)
        top = 880 - 60 * min(1, abs(x - CENTER) / 900) + chance.uniform(-14, 14)
        shapes += tree(x, top, size, full=True)
    return shapes


# --------------------------------------------------------------------------- entrada

STREET = 1262  # altura da calçada, nas medidas da fachada
ZOOM = 1.25


def entrance() -> list[Shape]:
    """Térreo do prédio: a porta sob uma marquise igual ao letreiro."""
    top = 1016
    shapes = [
        rect(WALL, 432, 954, 648, STREET - 954),
        rect(WALL_DARK, 482, top - 6, 548, STREET - top + 6),
    ]
    for x in (494, 836):
        shapes += [
            rect(GLASS, x, top, 182, STREET - top),
            poly(GLASS_LIGHT, x + 96, top, x + 136, top, x + 66, STREET, x + 26, STREET),
        ]
    # Porta aberta, com a luz de dentro.
    shapes += [
        rect(CREAM_DARK, 692, top, 128, STREET - top),
        rect(CREAM, 700, top + 8, 112, STREET - top - 8),
        # Marquise.
        rect(WALL_DARK, 462, 958, 588, 50),
        rect(CREAM_DARK, 474, 966, 564, 34),
        rect(CREAM, 474, 972, 564, 28),
        rect(WALL_LIGHT, 450, 1002, 612, 14),
        rect(WALL_DARK, 462, 1016, 588, 7),
    ]
    shapes += [oval("#FFD98A", 468 + index * 26.2, 962, 4.5, 4.5) for index in range(23)]
    for x in (458, 1054):
        # Vasos dos dois lados da porta.
        shapes += [
            oval("#8DB52C", x - 11, STREET - 62, 10, 30),
            oval("#7AA120", x + 12, STREET - 58, 10, 26),
            oval("#9CC935", x, STREET - 72, 10, 34),
            poly(CREAM, x - 21, STREET - 38, x + 21, STREET - 38, x + 15, STREET, x - 15, STREET),
        ]
    # Rodapé das alas e árvores nas pontas.
    shapes += [rect(WALL_DARK, x, STREET - 16, 141, 16) for x in (273, 1098)]
    return shapes + tree(168, 1130, 0.85, STREET) + tree(1344, 1130, 0.85, STREET)


def pavement() -> list[Shape]:
    left, width = CENTER - 700, 1400
    shapes = [
        rect("#C2B2A2", left, STREET, width, 124),
        rect("#D3C5B6", left, STREET, width, 5),
        rect("#94857A", left, STREET + 124, width, 36),
        rect("#5F5550", left, STREET + 160, width, 60),
    ]
    for x in range(-560, 561, 160):
        # Juntas da calçada, que se abrem para quem olha.
        near, far = CENTER + x * 1.16, CENTER + x
        shapes.append(poly("#AE9D8D", far - 1, STREET + 5, far + 1, STREET + 5,
                           near + 1.6, STREET + 124, near - 1.6, STREET + 124))  # fmt: skip
    return shapes


def draw_doorway(sky_colors: list[str], shapes: list[Shape]) -> None:
    """Desenha a vista da calçada no dobro do tamanho e reduz, para suavizar as bordas."""
    width, height, detail = 1512, 982, 4
    picture = Image.new("RGB", (width * detail, height * detail))
    draw = ImageDraw.Draw(picture)
    for y in range(picture.height):
        draw.line([0, y, picture.width, y], fill=mix(*sky_colors, y / picture.height))
    # A calçada começa a três quartos da altura, como na arte original.
    left, top = CENTER - width / 2 / ZOOM, STREET - 736 / ZOOM

    def place(x: float, y: float) -> tuple[float, float]:
        return (x - left) * ZOOM * detail, (y - top) * ZOOM * detail

    for kind, color, *values in shapes:
        if kind == "p":
            draw.polygon([place(*p) for p in zip(values[::2], values[1::2])], fill=color)
        elif kind == "r":
            x, y, w, h = values
            (x0, y0), (x1, y1) = place(x, y), place(x + w, y + h)
            draw.rectangle([round(x0), round(y0), round(x1) - 1, round(y1) - 1], fill=color)
        else:
            x, y, rx, ry = values
            draw.ellipse([*place(x - rx, y - ry), *place(x + rx, y + ry)], fill=color)
    picture = picture.resize((width * 2, height * 2), Image.LANCZOS)
    picture.save(DOORWAY, lossless=True, quality=100, method=4)


def main() -> None:
    chance = random.Random(26)
    clouds = (
        cloud(120, 210, 1.15, "#E6F9FF") + cloud(610, 96, 0.8, "#D9F5FF")
        + cloud(1090, 330, 0.9, "#D9F5FF") + cloud(1420, 170, 1.3, "#F2FCFF")
        + cloud(-330, 130, 1.0, "#E6F9FF") + cloud(1890, 260, 1.1, "#E6F9FF")
    )  # fmt: skip
    scenery = {
        "sky": ["#2FC4F7", "#8FE3FF"],
        "layers": [
            {"name": "halo", "depth": 0, "shapes": sky()},
            {"name": "clouds", "depth": 0.08, "drift": 5, "shapes": clouds},
            {"name": "far", "depth": 0.2, "shapes": far(chance)},
            {"name": "middle", "depth": 0.42, "shapes": middle(chance)},
            {"name": "near", "depth": 0.66, "shapes": near(chance)},
            {"name": "neighbors", "depth": 0.86, "shapes": neighbors(chance)},
            {"name": "building", "depth": 1, "shapes": building()},
            {"name": "garden", "depth": 1.3, "shapes": garden(chance)},
        ],
        "room": room(),
    }
    text = json.dumps(scenery, ensure_ascii=False, separators=(",", ":"))
    # Uma forma por linha deixa as mudanças legíveis no git.
    OUTPUT.write_text(text.replace('],["', '],\n["') + "\n", encoding="utf-8")

    behind = [shape for layer in scenery["layers"][3:-1] for shape in layer["shapes"]]
    draw_doorway(scenery["sky"], behind + entrance() + pavement())


if __name__ == "__main__":
    main()
