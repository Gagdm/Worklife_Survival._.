"""Escritório: a chegada, a situação do mês e a pergunta."""

from __future__ import annotations

import math

import pygame

from worklife import adinha, theme
from worklife.canvas import Canvas
from worklife.flow import Step
from worklife.motion import ease_in, ease_out, progress
from worklife.scenes.base import Scene
from worklife.scenes.facade import iris
from worklife.ui import Button, balloon

ADINHA_X = 0.16
GROUND = 0.93
ADINHA_HEIGHT = 230


class OfficeScene(Scene):
    fade_in = 0  # chega pelo círculo que abre ou pela caminhada
    LAND = 0.75
    TURN = 1.35

    def enter(self, step: Step) -> None:
        super().enter(step)
        self.step = step
        self.chapter = self.game.chapter
        self.accent = theme.rgb(self.chapter.accent)
        self.controls.buttons = []

    @property
    def _balloon_at(self) -> float:
        return 1.7 if self.step is Step.PREMISE else 0.2 if self.step is Step.BRIEFING else 0

    def skip(self) -> None:
        self.time = max(self.time, self._balloon_at + 0.5)

    def update(self, delta: float) -> None:
        super().update(delta)
        if self.step is Step.PREMISE:
            self.sound_at(self.LAND, "land")

    def draw(self, canvas: Canvas) -> None:
        canvas.background(self.chapter.background)
        x, ground = canvas.width * ADINHA_X, canvas.height * GROUND
        if self.step is Step.PREMISE and self.time < self._balloon_at + 0.4:
            self._draw_arrival(canvas, x, ground)
        else:
            pose = "happy" if self.step is Step.PREMISE else "normal"
            adinha.draw_idle(canvas, x, ground, ADINHA_HEIGHT, self.time, pose)
        show = ease_out(progress(self.time, self._balloon_at, 0.35))
        if show > 0:
            self._draw_balloon(canvas, show)
        if self.step is Step.PREMISE:
            iris(canvas, x, ground - 100, ease_in(progress(self.time, 0, 0.7)))

    def _draw_arrival(self, canvas: Canvas, x: float, ground: float) -> None:
        """Termina a queda de bundinha, quica e se vira para a frente."""
        if self.time < self.LAND:
            y = ground - (1 - ease_in(progress(self.time, 0.1, self.LAND - 0.1))) * canvas.height
            adinha.draw(canvas, "fallFrame2", x, y, ADINHA_HEIGHT, 1.08)
            return
        bounce = progress(self.time, self.LAND, 0.5)
        squash = 1 - 0.32 * math.exp(-4 * bounce) * math.cos(bounce * 11)
        self._draw_dust(canvas, x, ground, bounce)
        pose = "fallFrame1" if self.time < self.TURN else "despair"
        adinha.draw(canvas, pose, x, ground, ADINHA_HEIGHT, squash)

    @staticmethod
    def _draw_dust(canvas: Canvas, x: float, ground: float, t: float) -> None:
        for side in (-1, 1):
            for index in range(3):
                reach = ease_out(t) * (110 + index * 34)
                radius = (20 - index * 4) * (1 - t * 0.5)
                canvas.circle(
                    x + side * reach,
                    ground - 8 - index * 14 * t,
                    radius,
                    theme.WHITE,
                    0.7 * (1 - t),
                )

    # ------------------------------------------------------------------ balão

    def _draw_balloon(self, canvas: Canvas, show: float) -> None:
        width = min(720, canvas.width * 0.6)
        left = canvas.width * 0.30
        inner = width - theme.MARGIN * 2 - 8
        height = self._content(canvas, 0, 0, inner, draw=False)
        rect = pygame.FRect(left, 0, width, height + theme.MARGIN * 2)
        rect.centery = canvas.height * 0.46
        # Em janelas altas o balão desce, para continuar perto da adinha.
        rect.bottom = max(rect.bottom, canvas.height * GROUND - ADINHA_HEIGHT)
        rect.y += (1 - show) * 24
        tip = canvas.width * ADINHA_X + 104, canvas.height * GROUND - 196
        balloon(canvas, rect, tip)
        self._content(canvas, rect.x + theme.MARGIN + 4, rect.y + theme.MARGIN, inner, draw=True)

    def _content(self, canvas: Canvas, x: float, y: float, width: float, draw: bool) -> float:
        """Mede ou desenha o conteúdo do balão. Devolve a altura total."""
        if self.step is Step.QUESTION:
            return self._question(canvas, x, y, width, draw)
        story = self.story
        premise = self.step is Step.PREMISE
        source = story.premise if premise else self.chapter
        top = y
        if not premise:
            y += self._eyebrow(canvas, x, y, width, draw)
        y += canvas.paragraph(
            source.headline, x, y, width, theme.TITLE + 4, weight="black", draw=draw, leading=1.2
        )
        y += 12
        for text in source.body:
            y += canvas.paragraph(text, x, y, width, theme.BODY + 2, theme.SECONDARY, draw=draw) + 8
        y += 16
        size = (
            canvas.text_size(story.ui["continue"], theme.HEADLINE, "bold")[0] + 60,
            theme.MIN_TARGET,
        )
        if draw:
            rect = pygame.FRect(x + width - size[0], y, *size)
            if not self.controls.buttons:
                self.controls.buttons = [
                    Button(rect, self._continue, story.ui["continue"], accent=self.accent)
                ]
            self.controls.buttons[0].rect = rect
            self.controls.draw(canvas)
        return y + size[1] - top

    def _eyebrow(self, canvas: Canvas, x: float, y: float, width: float, draw: bool) -> float:
        text = f"{self.chapter.month}  ·  {self.chapter.topic}"
        return (
            canvas.paragraph(text, x, y, width, theme.CAPTION + 2, self.accent, "bold", draw=draw)
            + 4
        )

    def _question(self, canvas: Canvas, x: float, y: float, width: float, draw: bool) -> float:
        top = y
        y += self._eyebrow(canvas, x, y, width, draw)
        y += canvas.paragraph(
            self.story.question,
            x,
            y,
            width,
            theme.TITLE + 4,
            weight="black",
            draw=draw,
            leading=1.2,
        )
        y += 18
        if draw and not self.controls.buttons:
            for index, option in enumerate(self.chapter.options):
                self.controls.buttons.append(
                    Button(
                        pygame.FRect(0, 0, 1, 1),
                        lambda index=index: self._choose(index),
                        option.text,
                        "option",
                        self.accent,
                        badge="AB"[index],
                    )
                )
        for index, option in enumerate(self.chapter.options):
            text = canvas.paragraph(
                option.text, 0, 0, width - 92, theme.BODY, weight="bold", draw=False
            )
            height = max(72, text + 32)
            if draw:
                self.controls.buttons[index].rect = pygame.FRect(x, y, width, height)
            y += height + 12
        if draw:
            self.controls.draw(canvas)
        return y - 12 - top

    def _continue(self) -> None:
        self.game.audio.play("tap")
        self.game.advance()

    def _choose(self, index: int) -> None:
        self.game.choose(index)
