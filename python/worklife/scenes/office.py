"""Escritório: a chegada, a situação do mês e a pergunta."""

from __future__ import annotations

import math

import pygame

from worklife import adinha, theme
from worklife.canvas import Canvas, Light
from worklife.flow import Step
from worklife.motion import ease_in, ease_out, progress, spring
from worklife.scenes.base import Scene
from worklife.scenes.facade import iris
from worklife.ui import Button, balloon, calendar

ADINHA_X = 0.16
GROUND = 0.93
ADINHA_HEIGHT = 250
SIDE = 40  # respiro até a borda da tela
LETTERS_PER_SECOND = 70


def room_light(canvas: Canvas) -> Light:
    """A luz que acompanha a adinha nas salas, parada ou caminhando."""
    return canvas.width * ADINHA_X, canvas.height * GROUND, ADINHA_HEIGHT, 0.62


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
        self.time = max(self.time, self._balloon_at + 4)

    def update(self, delta: float) -> None:
        super().update(delta)
        if self.step is Step.PREMISE:
            self.sound_at(self.LAND, "land")

    def draw(self, canvas: Canvas) -> None:
        x, ground = canvas.width * ADINHA_X, canvas.height * GROUND
        canvas.background(self.chapter.background, light=room_light(canvas))
        if self.step is not Step.PREMISE:
            self._draw_calendar(canvas)
        if self.step is Step.PREMISE and self.time < self._balloon_at + 0.4:
            self._draw_arrival(canvas, x, ground)
        else:
            adinha.draw_shadow(canvas, x, ground, ADINHA_HEIGHT)
            pose = "happy" if self.step is Step.PREMISE else "normal"
            adinha.draw_idle(canvas, x, ground, ADINHA_HEIGHT, self.time, pose)
        if self.time > self._balloon_at:
            if self.step is Step.QUESTION:
                self._draw_question(canvas)
            else:
                self._draw_speech(canvas)
        if self.step is Step.PREMISE:
            iris(canvas, x, ground - 100, ease_in(progress(self.time, 0, 0.7)))

    def _draw_arrival(self, canvas: Canvas, x: float, ground: float) -> None:
        """Termina a queda de bundinha, quica e se vira para a frente."""
        if self.time < self.LAND:
            y = ground - (1 - ease_in(progress(self.time, 0.1, self.LAND - 0.1))) * canvas.height
            adinha.draw(canvas, "fallFrame2", x, y, ADINHA_HEIGHT, 1.04)
            return
        bounce = progress(self.time, self.LAND, 0.5)
        squash = 1 - 0.16 * math.exp(-4 * bounce) * math.cos(bounce * 11)
        adinha.draw_shadow(canvas, x, ground, ADINHA_HEIGHT)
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

    def _draw_calendar(self, canvas: Canvas) -> None:
        drop = spring(progress(self.time, 0.05, 0.6)) if self.step is Step.BRIEFING else 1
        top = 38 - (1 - drop) * 140
        calendar(canvas, canvas.width / 2, top, self.chapter.month, self.chapter.topic, self.accent)

    # ------------------------------------------------------------------ fala

    def _mouth(self, canvas: Canvas) -> tuple[float, float]:
        """De onde sai a fala: ao lado do rosto dela."""
        return canvas.width * ADINHA_X + 122, canvas.height * GROUND - 122

    def _draw_speech(self, canvas: Canvas) -> None:
        """Balão baixo, na altura dela: a sala continua visível em cima."""
        premise = self.step is Step.PREMISE
        source = self.story.premise if premise else self.chapter
        left = self._mouth(canvas)[0] + 34
        width = min(720, canvas.width - left - SIDE)
        inner = width - 76
        time = self.time - self._balloon_at
        reveal = int(time * LETTERS_PER_SECOND)

        def write(x: float, y: float, draw: bool) -> float:
            top, budget = y, reveal
            y += canvas.paragraph(
                source.headline, x, y, inner, theme.TITLE, theme.INK, "display",
                leading=1.2, draw=draw, reveal=budget,
            ) + 8  # fmt: skip
            budget -= len(source.headline)
            for text in source.body:
                y += canvas.paragraph(
                    text, x, y, inner, theme.BODY + 1, theme.SECONDARY, "bold",
                    draw=draw, reveal=max(0, budget),
                ) + 4  # fmt: skip
                budget -= len(text)
            return y - top

        height = write(0, 0, draw=False) + 86
        pop = 1 - ease_out(progress(time, 0, 0.25))
        rect = pygame.FRect(
            left, canvas.snap(canvas.height - 48 - height + pop * 26), width, height
        )
        balloon(canvas, rect, self._mouth(canvas))
        write(rect.x + 38, rect.y + 28, draw=True)

        if not self.controls.buttons:
            label = self.story.ui["continue"]
            self.controls.buttons = [Button(rect, self._continue, label, icon="play")]
        # O botão morde a borda do balão, então não rouba espaço do texto.
        button = self.controls.buttons[0]
        size = button.width(canvas), theme.BUTTON_HEIGHT
        button.rect = pygame.FRect(rect.right - size[0] - 30, rect.bottom - 42, *size)
        self.controls.draw(canvas)

    def _draw_question(self, canvas: Canvas) -> None:
        """Pergunta curta no balão e respostas lado a lado, no chão da sala."""
        order = self.game.flow.order
        options = [self.chapter.options[index] for index in order]
        if not self.controls.buttons:
            self.controls.buttons = [
                Button(
                    pygame.FRect(0, 0, 1, 1),
                    lambda option=order[index]: self._choose(option),
                    option.text,
                    "option",
                    theme.PAPER,
                    badge="AB"[index],
                )
                for index, option in enumerate(options)
            ]
        left = canvas.width * ADINHA_X + 156
        gap = 22
        width = (canvas.width - left - SIDE - gap) / 2
        texts = [
            canvas.paragraph(option.text, 0, 0, width - 111, theme.BODY, weight="bold", draw=False)
            for option in options
        ]
        height = max(100, max(texts) + 48)
        top = canvas.height - 30 - height
        for index, button in enumerate(self.controls.buttons):
            enter = 1 - spring(progress(self.time, 0.12 + index * 0.1, 0.55))
            button.rect = pygame.FRect(
                left + index * (width + gap), top + enter * 60, width, height
            )

        question = self.story.question
        size = theme.TITLE + 2
        ask = canvas.text_size(question, size, "display")
        rect = pygame.FRect(left, top - ask[1] - 72, ask[0] + 84, ask[1] + 46)
        balloon(canvas, rect, self._mouth_above(canvas))
        canvas.text(question, rect.x + 42, rect.y + 23, size, theme.INK, "display")
        self.controls.draw(canvas)

    def _mouth_above(self, canvas: Canvas) -> tuple[float, float]:
        return canvas.width * ADINHA_X + 116, canvas.height * GROUND - 172

    def _continue(self) -> None:
        self.game.audio.play("tap")
        self.game.advance()

    def _choose(self, index: int) -> None:
        self.game.choose(index)
