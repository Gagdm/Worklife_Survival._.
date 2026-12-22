"""O talo com a folha e as maçãs do placar.

O desenho vem de shared/content/fruit.json, o mesmo arquivo da versão iOS. O
talo e a folha são uma peça só: nos botões e nas maçãs, é sempre a mesma.
"""

from __future__ import annotations

import json
import math
from functools import lru_cache

import pygame

from worklife import theme
from worklife.canvas import Canvas
from worklife.paths import SHARED

UNRIPE = (74, 70, 72)
BRUISED = (150, 62, 38)
BRUISE = (96, 38, 26)
WILTED = (142, 138, 52)


@lru_cache(maxsize=1)
def _shapes() -> dict:
    return json.loads((SHARED / "content" / "fruit.json").read_text(encoding="utf-8"))


def around(x: float, y: float, points: list, size: float, turn: float = 0) -> list:
    """Coloca na tela um desenho feito em torno de (0, 0)."""
    cos, sin = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return [(x + (a * cos - b * sin) * size, y + (a * sin + b * cos) * size) for a, b in points]


def _grow(points: list, amount: float) -> list:
    """Contorno com a mesma espessura em toda a volta, inclusive nas pontas."""
    grown = []
    for index, (x, y) in enumerate(points):
        (x0, y0), (x1, y1) = points[index - 1], points[(index + 1) % len(points)]
        before = math.atan2(y - y0, x - x0) - math.pi / 2
        after = math.atan2(y1 - y, x1 - x) - math.pi / 2
        turn = (after - before + math.pi) % math.tau - math.pi
        # Nas pontas a borda faz a volta em arco.
        for step in range(5) if abs(turn) > 0.5 else (2,):
            angle = before + turn * step / 4
            grown.append((x + math.cos(angle) * amount, y + math.sin(angle) * amount))
    return grown


def sprout(
    canvas: Canvas,
    x: float,
    y: float,
    size: float,
    sway: float = 0,
    color: tuple = theme.LEAF,
    line: float = theme.OUTLINE * 0.8,
) -> None:
    """Talo e folha. (x, y) é o pé do talo; `sway` inclina a peça inteira."""
    shapes = _shapes()["sprout"]
    blade = around(x, y, shapes["leaf"], size, sway)
    canvas.polygon(around(x, y, shapes["stem"], size, sway), theme.INK)
    canvas.polygon(_grow(blade, line), theme.INK)
    canvas.polygon(blade, color)


def apple(
    canvas: Canvas, x: float, y: float, size: float, correct: bool | None, squash: float = 1
) -> None:
    """Maçã do placar: escura (sem resposta), madura (acerto) ou amassada (erro).

    A silhueta também muda, para não depender só da cor.
    """
    shapes = _shapes()["apple"]
    line = 3

    def place(points: list) -> list:
        return [(x + px * size / squash, y + (py * squash + 0.5 * (1 - squash)) * size)
                for px, py in points]  # fmt: skip

    body = place(shapes["bruised" if correct is False else "whole"])
    color = {None: UNRIPE, True: theme.RED, False: BRUISED}[correct]
    leaf = {None: theme.mix(UNRIPE, theme.INK, 0.3), True: theme.LEAF, False: WILTED}[correct]
    # A folha murcha tomba junto com o talo.
    sway, top = (38, -0.2) if correct is False else (0, -0.36)
    foot = place([(0, top)])[0]
    sprout(canvas, *foot, size * 0.5, sway, leaf, 2.2)
    canvas.polygon(_grow(body, line), theme.INK)
    canvas.polygon(body, color)
    if correct:
        canvas.polygon(place(shapes["shine"]), theme.PAPER)
    elif correct is False:
        for mark in shapes["marks"]:
            canvas.polygon(place(mark), BRUISE)


@lru_cache(maxsize=16)
def _picture(scale: float, size: float, correct: bool | None) -> pygame.Surface:
    side = math.ceil(size * 2.4 * scale)
    canvas = Canvas(pygame.Surface((side, side), pygame.SRCALPHA))
    canvas.scale = scale
    apple(canvas, size * 1.2, size * 1.2, size, correct)
    return canvas.surface


def still_apple(canvas: Canvas, x: float, y: float, size: float, correct: bool | None) -> None:
    """A mesma maçã, parada: desenhada uma vez e guardada."""
    corner = canvas.px(x - size * 1.2), canvas.px(y - size * 1.2)
    canvas.surface.blit(_picture(canvas.scale, size, correct), corner)


def star(canvas: Canvas, x: float, y: float, size: float, turn: float, outline: float = 0) -> None:
    """Estrelinha de quatro pontas."""
    points = []
    for index in range(8):
        reach = size if index % 2 == 0 else size * 0.36
        angle = math.radians(turn) + index * math.pi / 4
        points.append((x + math.cos(angle) * reach, y + math.sin(angle) * reach))
    if outline:
        canvas.polygon(_grow(points, outline), theme.INK)
    canvas.polygon(points, theme.STAR)
