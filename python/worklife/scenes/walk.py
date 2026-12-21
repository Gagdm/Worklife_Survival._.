"""Caminhada entre as salas."""

from __future__ import annotations

from worklife import adinha, theme
from worklife.canvas import Canvas
from worklife.flow import Step
from worklife.motion import ease_in_out, lerp, progress
from worklife.scenes.base import Scene
from worklife.scenes.office import ADINHA_HEIGHT, ADINHA_X, GROUND

STEP_LENGTH = 210  # distância percorrida em um ciclo, para o pé não deslizar


class WalkScene(Scene):
    DURATION = 2.6

    def enter(self, step: Step) -> None:
        super().enter(step)
        self.leaving = step is Step.LEAVE
        chapters = self.story.chapters
        index = self.game.flow.chapter
        self.current = chapters[index].background
        self.next = None if self.leaving else chapters[index + 1].background

    def update(self, delta: float) -> None:
        super().update(delta)
        if self.time >= self.DURATION:
            self.game.advance()

    def skip(self) -> None:
        self.time = max(self.time, self.DURATION - 0.1)

    def draw(self, canvas: Canvas) -> None:
        t = ease_in_out(progress(self.time, 0.2, self.DURATION - 0.3))
        x, ground = canvas.width * ADINHA_X, canvas.height * GROUND
        if self.leaving:
            # No último mês ela sai pela direita e o cenário clareia.
            travelled = t * canvas.width
            canvas.background(self.current)
            adinha.draw_walking(
                canvas, x + travelled, ground, ADINHA_HEIGHT, travelled / STEP_LENGTH
            )
            canvas.fill(theme.WHITE, progress(self.time, self.DURATION - 0.7, 0.6))
            return
        travelled = t * canvas.width
        canvas.background(self.current, -travelled)
        canvas.background(self.next, lerp(canvas.width, 0, t))
        if progress(self.time, 0.2, self.DURATION - 0.3) >= 1:
            adinha.draw(canvas, "normal", x, ground, ADINHA_HEIGHT)
        else:
            adinha.draw_walking(canvas, x, ground, ADINHA_HEIGHT, 0.25 + travelled / STEP_LENGTH)
