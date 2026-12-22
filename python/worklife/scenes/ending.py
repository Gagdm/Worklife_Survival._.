"""Fim da jornada e agradecimento à Academy."""

from __future__ import annotations

import pygame

from worklife import adinha, theme
from worklife.canvas import Canvas
from worklife.flow import Step
from worklife.motion import ease_out, progress
from worklife.scenes.base import Scene
from worklife.scenes.office import ADINHA_X, GROUND, LETTERS_PER_SECOND
from worklife.ui import Button, balloon

HEIGHT = 280


class EndingScene(Scene):
    fade_in = 0.6

    def enter(self, step: Step) -> None:
        super().enter(step)
        self.last = step is Step.CREDITS
        score = sum(self.game.results)
        self.perfect = score == len(self.story.chapters)
        self.reaction = self.story.endings[score].reaction
        if not self.last:
            self.message = self.story.endings[score]
        else:
            self.message = self.story.credits if self.perfect else self.story.credits_with_mistakes
        self.controls.buttons = []
        if not self.last:
            self.game.audio.play("correct" if score > 1 else "wrong")

    def skip(self) -> None:
        self.time = max(self.time, 6)

    def draw(self, canvas: Canvas) -> None:
        canvas.background("doorway")
        x, ground = canvas.width * (ADINHA_X + 0.01), canvas.height * GROUND
        # Nos agradecimentos ela já se recuperou, qualquer que tenha sido o placar.
        reaction = "proud" if self.last else self.reaction
        adinha.draw_reaction(canvas, reaction, x, ground, HEIGHT, self.time)
        time = self.time - (0.5 if not self.last else 0)
        if time > 0:
            self._draw_speech(canvas, x, ground, time)

    def _draw_speech(self, canvas: Canvas, x: float, ground: float, time: float) -> None:
        mouth = x + 136, ground - 138
        left = mouth[0] + 34
        width = min(760, canvas.width - left - 40)
        inner = width - 76
        size = theme.TITLE - 2 if self.last else theme.TITLE + 4

        def write(px: float, y: float, draw: bool) -> float:
            top, budget = y, int(time * LETTERS_PER_SECOND)
            for text, scale, color, weight in (
                (self.message.eyebrow, theme.CAPTION + 3, theme.RED, "bold"),
                (self.message.headline, size, theme.INK, "display"),
                *((text, theme.BODY + 1, theme.SECONDARY, "bold") for text in self.message.body),
            ):
                if text:
                    y += canvas.paragraph(
                        text, px, y, inner, scale, color, weight,
                        leading=1.26, draw=draw, reveal=max(0, budget),
                    ) + 6  # fmt: skip
                    budget -= len(text)
            return y - top

        height = write(0, 0, draw=False) + 88
        pop = 1 - ease_out(progress(time, 0, 0.25))
        rect = pygame.FRect(
            left, canvas.snap(canvas.height - 48 - height + pop * 26), width, height
        )
        balloon(canvas, rect, mouth)
        write(rect.x + 38, rect.y + 28, draw=True)

        if not self.controls.buttons:
            label = self.story.ui["replay" if self.last else "continue"]
            icon = "restart" if self.last else "play"
            self.controls.buttons = [Button(rect, self._continue, label, icon=icon)]
        button = self.controls.buttons[0]
        size = button.width(canvas), theme.BUTTON_HEIGHT
        button.rect = pygame.FRect(rect.right - size[0] - 30, rect.bottom - 42, *size)
        self.controls.draw(canvas)

    def _continue(self) -> None:
        self.game.audio.play("tap")
        self.game.advance()
