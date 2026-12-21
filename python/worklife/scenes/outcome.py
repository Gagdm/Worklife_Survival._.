"""Resultado da escolha.

A primeira versão colocava doze linhas centralizadas com o mesmo peso. Aqui a
leitura tem ordem: à esquerda, a reação (o que aconteceu com a adinha); à
direita, o caso real, com título, fatos em lista e o aprendizado em destaque.
"""

from __future__ import annotations

import math
import random

import pygame

from worklife import adinha, theme
from worklife.canvas import Canvas
from worklife.flow import Step
from worklife.motion import ease_out, progress
from worklife.scenes.base import Scene
from worklife.ui import Button, card

CONFETTI = [(255, 185, 78), (150, 222, 12), (218, 52, 23), (64, 156, 255), (175, 110, 220)]


class OutcomeScene(Scene):
    def enter(self, step: Step) -> None:
        super().enter(step)
        flow = self.game.flow
        self.chapter = self.game.chapter
        self.outcome = self.chapter.outcome(flow.choice)
        self.correct = self.chapter.options[flow.choice].correct
        self.accent = theme.rgb(self.chapter.accent)
        self.tint = theme.rgb(self.chapter.tint)
        self._blocks = 0
        chance = random.Random(7)
        self.pieces = [
            (
                chance.random(),
                chance.random(),
                chance.uniform(0.6, 1.2),
                chance.choice(CONFETTI),
                chance.random(),
            )
            for _ in range(46)
        ]

    def update(self, delta: float) -> None:
        super().update(delta)
        self.sound_at(0.15, "correct" if self.correct else "wrong")

    def skip(self) -> None:
        self.time = max(self.time, 3.5)

    def draw(self, canvas: Canvas) -> None:
        canvas.fill(self.tint)
        split = canvas.width * 0.39
        self._draw_reaction(canvas, split)
        margin = 32
        area = pygame.FRect(
            split, margin, canvas.width - split - margin, canvas.height - margin * 2
        )
        self._draw_case(canvas, area)

    # ------------------------------------------------------------------ reação

    def _draw_reaction(self, canvas: Canvas, width: float) -> None:
        center = width / 2
        ground = canvas.height * 0.56
        soft = theme.mix(self.tint, self.accent, 0.16)
        canvas.circle(center, ground - 125, 190 * ease_out(progress(self.time, 0, 0.5)), soft)
        canvas.ellipse(
            pygame.FRect(center - 100, ground - 14, 200, 26),
            theme.mix(self.tint, self.accent, 0.34),
        )
        if self.correct:
            hop = 26 * abs(math.sin(self.time * 5.2)) if self.time < 2.42 else 0
            adinha.draw_idle(canvas, center, ground - hop, 250, self.time, "happy")
            self._draw_confetti(canvas, width)
        else:
            self._draw_cloud(canvas, center, ground - 330)
            shiver = math.sin(self.time * 30) * 3 if self.time < 0.8 else 0
            adinha.draw_idle(canvas, center + shiver, ground, 250, self.time, "despair")

        show = ease_out(progress(self.time, 0.15, 0.45))
        text_width = width - 88
        y = ground + 78 + (1 - show) * 16
        size = 46 if self.correct else 32
        y += canvas.paragraph(
            self.outcome.headline, 44, y, text_width, size, theme.INK, "black", "center", show, 1.15
        )
        canvas.paragraph(
            self.outcome.message,
            44,
            y + 10,
            text_width,
            21,
            theme.SECONDARY,
            "medium",
            "center",
            show,
        )

    def _draw_confetti(self, canvas: Canvas, width: float) -> None:
        for x, delay, speed, color, phase in self.pieces:
            time = self.time - delay * 0.9
            if time <= 0:
                continue
            y = -20 + time * speed * 300
            if y > canvas.height * 0.86:
                continue
            fade = 1 - progress(y, canvas.height * 0.62, canvas.height * 0.24)
            sway = math.sin(time * 3 + phase * 6) * 16
            flip = abs(math.cos(time * 5 + phase * 6))
            size = pygame.FRect(x * width + sway, y, 5 + round(flip * 3) * 3, 9)
            canvas.rounded(size, 3, color, fade)

    def _draw_cloud(self, canvas: Canvas, x: float, y: float) -> None:
        color = theme.mix(self.tint, self.accent, 0.42)
        drift = math.sin(self.time * 1.1) * 8
        drop = theme.mix(self.accent, theme.WHITE, 0.3)
        for index in range(5):
            fall = (self.time * 0.9 + index * 0.37) % 1
            drop_x = x + drift - 64 + index * 32
            canvas.rounded(pygame.FRect(drop_x, y + 24 + fall * 62, 5, 15), 2.5, drop, 1 - fall)
        for dx, dy, radius in ((-54, 8, 28), (-18, -12, 38), (28, -4, 33), (62, 10, 25)):
            canvas.circle(x + dx + drift, y + dy, radius, color)
        canvas.rounded(pygame.FRect(x - 80 + drift, y + 6, 166, 30), 15, color)

    # ------------------------------------------------------------------ caso real

    def _draw_case(self, canvas: Canvas, area: pygame.FRect) -> None:
        ui = self.story.ui
        inner = area.inflate(-72, -56)
        button_width = canvas.text_size(ui["continue"], theme.HEADLINE, "bold")[0] + 60
        footer = theme.MIN_TARGET + 24

        # Usa o maior tamanho de texto que cabe no cartão.
        size = theme.BODY + 3.0
        while (
            size > 14 and self._case_text(canvas, inner, size, draw=False) > inner.height - footer
        ):
            size -= 0.5
        used = self._case_text(canvas, inner, size, draw=False)
        # O cartão tem a altura do conteúdo e fica centralizado.
        inner.height, center = used + footer, inner.centery
        inner.centery = center
        card(canvas, inner.inflate(72, 56))
        self._case_text(canvas, inner, size, draw=True)
        button = pygame.FRect(
            inner.right - button_width,
            inner.bottom - theme.MIN_TARGET,
            button_width,
            theme.MIN_TARGET,
        )

        if not self.controls.buttons:
            self.controls.buttons = [
                Button(button, self._continue, ui["continue"], accent=self.accent)
            ]
        self.controls.buttons[0].rect = button
        self.controls.draw(canvas)

    def _show(self, draw: bool) -> tuple[float, float]:
        """Cada bloco entra um pouco depois do anterior."""
        if not draw:
            return 0, 0
        show = ease_out(progress(self.time, 0.35 + self._blocks * 0.16, 0.4))
        self._blocks += 1
        return show, (1 - show) * 14

    def _case_text(self, canvas: Canvas, box: pygame.FRect, size: float, draw: bool) -> float:
        self._blocks = 0
        outcome, chapter = self.outcome, self.chapter
        x, y, width = box.x, box.y, box.width

        show, shift = self._show(draw)
        label = f"{self.story.ui['case']}  ·  {chapter.topic}"
        y += canvas.paragraph(
            label,
            x,
            y + shift,
            width,
            theme.CAPTION + 1,
            self.accent,
            "bold",
            alpha=show,
            draw=draw,
        )
        y += (
            canvas.paragraph(
                chapter.case_name,
                x,
                y + shift,
                width,
                34,
                theme.INK,
                "black",
                alpha=show,
                draw=draw,
                leading=1.2,
            )
            + 6
        )
        if outcome.contrast:
            show, shift = self._show(draw)
            y += (
                canvas.paragraph(
                    outcome.contrast,
                    x,
                    y + shift,
                    width,
                    size + 1,
                    theme.INK,
                    "bold",
                    alpha=show,
                    draw=draw,
                )
                + 8
            )
        show, shift = self._show(draw)
        y += (
            canvas.paragraph(
                outcome.intro, x, y + shift, width, size, theme.SECONDARY, alpha=show, draw=draw
            )
            + 14
        )

        for fact in chapter.case_facts:
            show, shift = self._show(draw)
            if draw:
                canvas.circle(x + 7, y + shift + size * 0.7, 4.5, self.accent, show)
            y += (
                canvas.paragraph(
                    fact, x + 28, y + shift, width - 28, size, theme.INK, alpha=show, draw=draw
                )
                + 9
            )

        if outcome.conclusion:
            show, shift = self._show(draw)
            y += (
                canvas.paragraph(
                    outcome.conclusion,
                    x,
                    y + 4 + shift,
                    width,
                    size,
                    theme.INK,
                    "bold",
                    alpha=show,
                    draw=draw,
                )
                + 14
            )
        if not self.correct:
            show, shift = self._show(draw)
            padding = 18
            text = width - padding * 2
            title = canvas.paragraph(
                self.story.ui["learned"], 0, 0, text, theme.CAPTION, weight="bold", draw=False
            )
            height = (
                title
                + canvas.paragraph(self.story.lesson, 0, 0, text, size, draw=False)
                + padding * 1.6
            )
            if draw:
                panel = pygame.FRect(x, y + shift, width, height)
                canvas.rounded(panel, theme.RADIUS_CONTROL, self.tint, show)
                top = panel.y + padding * 0.8
                canvas.paragraph(
                    self.story.ui["learned"],
                    x + padding,
                    top,
                    text,
                    theme.CAPTION,
                    self.accent,
                    "bold",
                    alpha=show,
                )
                canvas.paragraph(
                    self.story.lesson,
                    x + padding,
                    top + title,
                    text,
                    size,
                    theme.INK,
                    "bold",
                    alpha=show,
                )
            y += height
        return y - box.y

    def _continue(self) -> None:
        self.game.audio.play("tap")
        self.game.advance()
