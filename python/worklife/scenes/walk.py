"""Caminhada entre as salas."""

from __future__ import annotations

import math

from worklife import adinha, theme
from worklife.canvas import Canvas
from worklife.flow import Step
from worklife.motion import Gait, progress
from worklife.scenes.base import Scene
from worklife.scenes.office import ADINHA_HEIGHT, ADINHA_X, GROUND, room_light


class WalkScene(Scene):
    fade_in = 0
    START = 0.15

    def enter(self, step: Step) -> None:
        super().enter(step)
        self.leaving = step is Step.LEAVE
        self.scrolls = not self.leaving
        chapters = self.story.chapters
        index = self.game.flow.chapter
        self.current = chapters[index].background
        self.next = None if self.leaving else chapters[index + 1].background
        # A distância muda com a largura da janela; o percurso é refeito junto.
        self._gait: tuple[float, Gait] | None = None

    @property
    def _walk_time(self) -> float:
        """Janelas largas têm mais chão, então a caminhada dura um pouco mais."""
        return min(4.2, max(3.2, 3.4 * self.game.canvas.width / 1280))

    @property
    def duration(self) -> float:
        return self.START + self._walk_time + 0.3

    def update(self, delta: float) -> None:
        super().update(delta)
        if self.time >= self.duration:
            self.game.advance()

    def skip(self) -> None:
        self.time = max(self.time, self.duration - 0.1)

    def _walk(self, distance: float) -> tuple[float, float, float]:
        if not self._gait or self._gait[0] != distance:
            cycle = adinha.CYCLE * ADINHA_HEIGHT
            self._gait = distance, Gait(distance, self._walk_time, cycle, self.START)
        return self._gait[1].at(self.time)

    def draw(self, canvas: Canvas) -> None:
        travelled, phase, stride = self._walk(canvas.width)
        x, ground = canvas.width * ADINHA_X, canvas.height * GROUND
        canvas.background(self.current, 0 if self.leaving else -travelled)
        if self.leaving:
            # No último mês ela sai pela direita e o cenário clareia.
            x += travelled
        else:
            canvas.background(self.next, canvas.width - travelled)

        canvas.light(room_light(canvas))
        adinha.draw_shadow(canvas, x, ground, ADINHA_HEIGHT)
        if self.START <= self.time < self.START + self._walk_time:
            adinha.draw_walking(canvas, x, ground, ADINHA_HEIGHT, phase, stride)
        else:
            # Vira de lado e de frente com uma mola curta, em vez de um corte seco.
            settle = progress(self.time, self.START + self._walk_time, 0.3)
            squash = 1 - 0.03 * math.cos(settle * 7) * (1 - settle)
            if self.time < self.START:
                squash = 1 - 0.03 * progress(self.time, 0, self.START)
            adinha.draw(canvas, "normal", x, ground, ADINHA_HEIGHT, squash)
        if self.leaving:
            canvas.fill(theme.WHITE, progress(self.time, self.duration - 0.7, 0.6))
