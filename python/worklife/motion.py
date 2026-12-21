"""Curvas de animação. Todas recebem e devolvem valores de 0 a 1."""

import math


def progress(time: float, start: float, duration: float) -> float:
    """Quanto da animação já passou, limitado entre 0 e 1."""
    return max(0.0, min(1.0, (time - start) / duration))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_in(t: float) -> float:
    return t * t


def ease_out(t: float) -> float:
    return 1 - (1 - t) ** 3


def ease_in_out(t: float) -> float:
    return t * t * (3 - 2 * t)


def spring(t: float) -> float:
    """Chega ao destino passando um pouco do ponto, como uma mola."""
    if t in (0, 1):
        return t
    return 1 - math.exp(-6.5 * t) * math.cos(9 * t)
