"""Aberturas: primeiro o estúdio, depois a Academy.

As duas usam fundo branco, então uma continua na outra sem piscar. Um toque
pula a animação, porque a HIG pede que as pessoas cheguem logo ao jogo.
"""

from __future__ import annotations

import pygame

from worklife import theme
from worklife.canvas import Canvas
from worklife.motion import ease_in, ease_in_out, ease_out, lerp, progress
from worklife.scenes.base import Scene

FRAME_RATE = 30


def draw_frame(canvas: Canvas, folder: str, index: int, x: float, y: float, size: float) -> None:
    """Desenha um quadro centralizado em (x, y)."""
    rect = pygame.FRect(x - size / 2, y - size / 2, size, size)
    canvas.image(f"animations/{folder}/{index:03}", rect)


class StudioScene(Scene):
    """A maçã partida cai, se abre e vira a letra "a" de LGBTarde."""

    fade_in = 0
    LAST_FRAME = 57
    DROP = 0.45
    MERGE = 1.75
    END = 4.1

    def update(self, delta: float) -> None:
        super().update(delta)
        self.sound_at(self.DROP - 0.05, "land")
        if self.time >= self.END:
            self.game.advance()

    def draw(self, canvas: Canvas) -> None:
        canvas.fill(theme.WHITE)
        size = 144
        left, right = self.story.studio["before"], self.story.studio["after"]
        left_width = canvas.text_size(left, size, "black")[0]
        right_width = canvas.text_size(right, size, "black")[0]
        slot = 126  # espaço ocupado pela maçã no lugar da letra
        start = (canvas.width - left_width - slot - right_width) / 2
        middle_y = canvas.height / 2

        merge = ease_in_out(progress(self.time, self.MERGE, 0.6))
        fall = ease_in(progress(self.time, 0, self.DROP))
        x = lerp(canvas.width / 2, start + left_width + slot / 2, merge)
        y = lerp(-260, middle_y, fall) + lerp(0, 9, merge)
        apple = lerp(430, 150, merge)

        # O nome sai de trás da maçã, para os dois lados.
        reveal = ease_out(progress(self.time, self.MERGE + 0.25, 0.6))
        top = middle_y - canvas.text_size(left, size, "black")[1] / 2
        shift = (1 - reveal) * 70
        canvas.text(
            left, start + left_width + shift, top, size, theme.INK, "black", "right", reveal
        )
        canvas.text(
            right, start + left_width + slot - shift, top, size, theme.INK, "black", alpha=reveal
        )

        frame = int(max(0, self.time - self.DROP) * FRAME_RATE * 1.25)
        draw_frame(canvas, "apple", min(self.LAST_FRAME, frame), x, y, apple)
        canvas.fill(theme.WHITE, ease_in_out(progress(self.time, self.END - 0.4, 0.4)))

    def skip(self) -> None:
        self.game.advance()


class AcademyScene(Scene):
    """A maçã vira corações; quando eles viram maçã de novo, entra o nome."""

    fade_in = 0
    LAST_FRAME = 131
    CAPTION = 3.25  # instante em que os corações voltam a ser maçã
    END = 5.4

    def update(self, delta: float) -> None:
        super().update(delta)
        if self.time >= self.END:
            self.game.advance()

    def draw(self, canvas: Canvas) -> None:
        canvas.fill(theme.WHITE)
        middle, center_y = canvas.width / 2, canvas.height * 0.43
        frame = min(self.LAST_FRAME, int(self.time * FRAME_RATE))
        draw_frame(canvas, "heart", frame, middle, center_y, 560)

        show = ease_out(progress(self.time, self.CAPTION, 0.6))
        rise = (1 - show) * 14
        academy = self.story.academy
        y = center_y + 150 + rise
        canvas.text(
            academy["name"], middle, y, theme.LARGE_TITLE, theme.INK, "bold", "center", show
        )
        canvas.text(academy["years"], middle, y + 56, 22, theme.SECONDARY, "medium", "center", show)
        cover = (
            1 - progress(self.time, 0, 0.3) + ease_in_out(progress(self.time, self.END - 0.4, 0.4))
        )
        canvas.fill(theme.WHITE, min(1, cover))

    def skip(self) -> None:
        self.game.advance()
