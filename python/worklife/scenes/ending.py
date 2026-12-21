"""Fim da jornada e agradecimento à Academy."""

from __future__ import annotations

import math

import pygame

from worklife import adinha, theme
from worklife.canvas import Canvas
from worklife.flow import Step
from worklife.motion import ease_out, progress
from worklife.scenes.base import Scene
from worklife.scenes.office import ADINHA_X, GROUND
from worklife.ui import Button, balloon

ACCENT = (126, 63, 17)


class EndingScene(Scene):
    fade_in = 0.6

    def enter(self, step: Step) -> None:
        super().enter(step)
        self.last = step is Step.CREDITS
        self.message = self.story.credits if self.last else self.story.ending
        self.controls.buttons = []
        if not self.last:
            self.game.audio.play("correct")

    def skip(self) -> None:
        self.time = max(self.time, 1.5)

    def draw(self, canvas: Canvas) -> None:
        canvas.background("doorway")
        x, ground = canvas.width * (ADINHA_X + 0.01), canvas.height * GROUND
        if self.last:
            pose = "okays" if self.time % 3 < 1.6 else "happy"
            adinha.draw_idle(canvas, x, ground, 270, self.time, pose)
        else:
            hop = 34 * abs(math.sin(self.time * 5)) if self.time < 1.885 else 0
            adinha.draw_idle(canvas, x, ground - hop, 270, self.time, "happy")
        show = ease_out(progress(self.time, 0.5 if not self.last else 0, 0.4))
        if show <= 0:
            return

        width = min(720, canvas.width * 0.6)
        inner = width - theme.MARGIN * 2 - 8
        height = self._content(canvas, 0, 0, inner, draw=False)
        rect = pygame.FRect(canvas.width * 0.32, 0, width, height + theme.MARGIN * 2)
        rect.centery = canvas.height * 0.42
        rect.bottom = max(rect.bottom, ground - 270)
        rect.y += (1 - show) * 24
        balloon(canvas, rect, (x + 118, ground - 232))
        self._content(canvas, rect.x + theme.MARGIN + 4, rect.y + theme.MARGIN, inner, draw=True)

    def _content(self, canvas: Canvas, x: float, y: float, width: float, draw: bool) -> float:
        top = y
        if self.message.eyebrow:
            y += (
                canvas.paragraph(
                    self.message.eyebrow, x, y, width, theme.CAPTION + 2, ACCENT, "bold", draw=draw
                )
                + 4
            )
        size = 28 if self.last else 36
        y += (
            canvas.paragraph(
                self.message.headline, x, y, width, size, weight="black", draw=draw, leading=1.22
            )
            + 12
        )
        for text in self.message.body:
            y += canvas.paragraph(text, x, y, width, theme.BODY + 2, theme.SECONDARY, draw=draw) + 8
        y += 16
        label = self.story.ui["replay" if self.last else "continue"]
        button_width = canvas.text_size(label, theme.HEADLINE, "bold")[0] + 60
        if draw:
            rect = pygame.FRect(x + width - button_width, y, button_width, theme.MIN_TARGET)
            if not self.controls.buttons:
                self.controls.buttons = [Button(rect, self._continue, label, accent=ACCENT)]
            self.controls.buttons[0].rect = rect
            self.controls.draw(canvas)
        return y + theme.MIN_TARGET - top

    def _continue(self) -> None:
        self.game.audio.play("tap")
        self.game.advance()
