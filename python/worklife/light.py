"""Luz em volta da adinha, que a separa do fundo.

A arte é toda chapada, então a profundidade vem da claridade: um halo quente atrás
dela e o resto do lugar um pouco mais escuro. Os valores são os de `LightView.swift`.
"""

from __future__ import annotations

from functools import lru_cache

import pygame

from worklife.motion import lerp

GLOW = (255, 250, 228)
SHADE = (26, 12, 24)
AMBER = (190, 98, 22)  # penumbra do letreiro, que é creme
CELL = 12  # a luz varia devagar: um desenho pequeno, ampliado, tem o mesmo resultado


def _smooth(value: float, start: float, end: float) -> float:
    t = max(0.0, min(1.0, (value - start) / (end - start)))
    return t * t * (3 - 2 * t)


@lru_cache(maxsize=8)
def light(
    width: int,
    height: int,
    x: int,
    y: int,
    radius: int,
    glow: float = 0.62,
    shade: float = 0.2,
    tone: tuple = SHADE,
) -> pygame.Surface:
    """Camada com o halo centrado em (x, y) e a penumbra a partir de `radius`, em pixels."""
    across, down = max(2, width // CELL), max(2, height // CELL)
    small = pygame.Surface((across, down), pygame.SRCALPHA)
    for row in range(down):
        for column in range(across):
            dx = (column + 0.5) / across * width - x
            dy = (row + 0.5) / down * height - y
            distance = (dx * dx + dy * dy) ** 0.5 / radius
            if distance < 1:
                color, alpha = GLOW, glow * (1 - _smooth(distance, 0.3, 1))
            else:
                color, alpha = tone, lerp(0, shade, _smooth(distance, 1, 2.6))
            small.set_at((column, row), (*color, round(alpha * 255)))
    return pygame.transform.smoothscale(small, (width, height))
