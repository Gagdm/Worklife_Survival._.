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


def bounce(t: float) -> float:
    """Cai, quica uma vez e para. Nunca passa do chão."""
    if t < 0.62:
        return (t / 0.62) ** 2
    u = (t - 0.62) / 0.38
    return 1 - 0.24 * u * (1 - u)


class Gait:
    """Percurso a pé: arranca, mantém o ritmo e freia, com passos na medida.

    A cada instante guarda a distância percorrida, a fase do passo (um ciclo
    tem dois passos) e o tamanho da passada. Como a fase nasce da distância, o
    pé que está no chão nunca escorrega.
    """

    STEPS = 240

    def __init__(self, distance: float, duration: float, cycle: float, start: float = 0) -> None:
        self.start, self.duration = start, duration
        speeds = []
        for index in range(self.STEPS):
            t = (index + 0.5) / self.STEPS * duration
            speeds.append(ease_in_out(min(1, t / 0.4, (duration - t) / 0.5)))
        unit = distance / sum(speeds)
        strides = [max(0.35, speed) for speed in speeds]
        turns = sum(speed * unit / (cycle * stride) for speed, stride in zip(speeds, strides))
        # Ajusta a passada para terminar com os pés juntos, como começou.
        fit = turns / max(0.5, round(turns * 2) / 2)
        self._rows = [(0.0, 0.25, 0.0)]
        travelled, phase = 0.0, 0.25
        for speed, stride in zip(speeds, strides):
            stride *= fit
            travelled += speed * unit
            phase += speed * unit / (cycle * stride)
            self._rows.append((travelled, phase, stride))

    def at(self, time: float) -> tuple[float, float, float]:
        """Distância, fase e passada (0 a 1) no instante `time`."""
        position = progress(time, self.start, self.duration) * self.STEPS
        index = min(self.STEPS - 1, int(position))
        a, b = self._rows[index], self._rows[index + 1]
        return tuple(lerp(x, y, position - index) for x, y in zip(a, b))
