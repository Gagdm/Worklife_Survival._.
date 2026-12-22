"""Aberturas: primeiro o estúdio, depois a Academy.

O estúdio termina em branco, a cor de fundo da Academy, então uma continua na
outra sem piscar. Um toque pula cada uma, porque a HIG pede que as pessoas
cheguem logo ao jogo.
"""

from __future__ import annotations

import math
from concurrent.futures import Future, ThreadPoolExecutor

import pygame

from worklife import theme
from worklife.canvas import CLEAR, Canvas, disc
from worklife.motion import bounce, ease_in, ease_in_out, ease_out, lerp, progress, spring
from worklife.paths import SHARED
from worklife.scenes.base import Scene

FRAME_RATE = 30


class FrameStrip:
    """Quadros de uma animação, prontos um pouco antes da hora.

    Abrir e reduzir cada imagem leva quase o tempo de um quadro. Isso acontece em
    paralelo, e os quadros que já passaram saem da memória.
    """

    AHEAD = 12

    def __init__(self, folder: str, last: int, size: float) -> None:
        self.folder, self.last, self.size = folder, last, size
        self._frames: dict[int, Future] = {}
        self._pixels = 0
        self._worker = ThreadPoolExecutor(max_workers=1)

    def _load(self, index: int, pixels: int) -> tuple[pygame.Surface, pygame.Rect]:
        path = SHARED / "images" / "animations" / self.folder / f"{index:03}.webp"
        image = pygame.transform.smoothscale(pygame.image.load(path), (pixels, pixels))
        # Só a parte desenhada: copiar o vazio em volta também custa. A procura é
        # feita em uma miniatura, porque na imagem inteira ela pararia o jogo.
        small = pygame.transform.smoothscale(image, (pixels // 8, pixels // 8))
        x, y, w, h = (value * 8 for value in small.get_bounding_rect())
        box = pygame.Rect(x - 16, y - 16, w + 32, h + 32).clip(image.get_rect())
        return image.subsurface(box).convert(CLEAR), box

    def draw(self, canvas: Canvas, index: int, x: float, y: float, size: float) -> None:
        """Desenha um quadro centralizado em (x, y)."""
        index, pixels = min(self.last, max(0, index)), canvas.px(self.size)
        if pixels != self._pixels:
            self._pixels, self._frames = pixels, {}
        for old in [key for key in self._frames if key < index]:
            self._frames.pop(old).cancel()
        for key in range(index, min(self.last, index + self.AHEAD) + 1):
            if key not in self._frames:
                self._frames[key] = self._worker.submit(self._load, key, pixels)
        image, box = self._frames[index].result()
        ratio = size / self.size
        if ratio != 1:
            smaller = max(1, round(box.w * ratio)), max(1, round(box.h * ratio))
            image = pygame.transform.smoothscale(image, smaller)
        left, top = (x - size / 2) * canvas.scale, (y - size / 2) * canvas.scale
        canvas.surface.blit(image, (round(left + box.x * ratio), round(top + box.y * ratio)))


class StudioScene(Scene):
    """LGBTarde: um fim de tarde com as cores do arco-íris.

    A maçã cai no horizonte e se parte. Com o impacto, o arco-íris abre como um
    sol se pondo, e as letras caem do céu ao redor da maçã, que vira o "a".
    """

    fade_in = 0
    LAST_FRAME = 57
    DROP = 0.45
    BURST = 0.5
    MERGE = 1.75
    CLOSE = 4.55
    END = 5.1

    SKY = (255, 233, 194)
    SEA = (47, 38, 92)
    # De fora para dentro, na ordem do arco-íris.
    BANDS = (
        (218, 52, 23), (255, 138, 38), (255, 201, 60),
        (110, 184, 48), (46, 158, 224), (128, 78, 190),
    )  # fmt: skip
    LETTER = 158

    def __init__(self, game) -> None:
        super().__init__(game)
        self.apple = FrameStrip("apple", self.LAST_FRAME, 400)

    def update(self, delta: float) -> None:
        super().update(delta)
        self.sound_at(self.DROP - 0.05, "land")
        self.sound_at(self.MERGE + 0.2, "correct")
        if self.time >= self.END:
            self.game.advance()

    def draw(self, canvas: Canvas) -> None:
        horizon = canvas.height * 0.68
        middle = canvas.width / 2
        sky = theme.mix(theme.WHITE, self.SKY, ease_out(progress(self.time, 0, 0.35)))
        # Embaixo do horizonte vem o mar, que sobe até ele no começo.
        settled = self.time > 0.4
        canvas.rect(
            pygame.FRect(0, 0, canvas.width, horizon + 1 if settled else canvas.height), sky
        )
        self._draw_rainbow(canvas, middle, horizon)
        self._draw_name(canvas, middle, horizon)
        closing = progress(self.time, self.CLOSE, self.END - self.CLOSE - 0.05)
        if closing > 0:
            reach = math.hypot(canvas.width, canvas.height)
            canvas.circle(middle, horizon - 60, max(1, ease_in(closing) * reach), theme.WHITE)

    def _draw_rainbow(self, canvas: Canvas, x: float, horizon: float) -> None:
        scale = canvas.scale
        center = x * scale, horizon * scale
        # O mar cobre a metade de baixo dos círculos, então ela nem é desenhada.
        canvas.surface.set_clip((0, 0, canvas.surface.get_width(), canvas.px(horizon)))
        for index, color in enumerate(self.BANDS):
            opening = spring(progress(self.time, self.BURST + index * 0.07, 0.9))
            if opening <= 0:
                continue
            # Cada faixa respira de leve, em tempos diferentes.
            sway = 5 * math.sin(self.time * 1.7 - index * 0.7)
            radius = ((520 - index * 62) * opening + sway * min(1, opening)) * scale
            disc(canvas.surface, color, center, radius)
        sun = spring(progress(self.time, self.BURST + 0.45, 0.8))
        if sun > 0:
            disc(canvas.surface, theme.PAPER, center, 152 * sun * scale)
        canvas.surface.set_clip(None)

        # O mar sobe junto com o céu, para a maçã ter onde cair.
        rise = (1 - ease_out(progress(self.time, 0, 0.4))) * canvas.height * 0.4
        canvas.rect(pygame.FRect(0, horizon + rise, canvas.width, canvas.height), self.SEA)
        # Reflexo do arco-íris na água, em traços que ondulam.
        for row in range(7):
            for index in range(-5, 7):
                band = self.BANDS[(row * 2 + index) % len(self.BANDS)]
                order = abs(index - 0.5) + row * 0.8
                show = ease_out(progress(self.time, self.BURST + 0.35 + order * 0.07, 0.5))
                if show <= 0:
                    continue
                drift = 14 * math.sin(self.time * 1.5 + row * 1.3 + index)
                offset = (row % 2) * 58
                width = (92 - row * 7 + 26 * math.sin(index * 2.4 + row)) * show
                left = x - 58 + index * 118 + offset + drift - width / 2
                # O brilho se concentra embaixo do sol e afina com a distância.
                spread = 600 - row * 62
                fade = max(0.0, 1 - abs(left + width / 2 - x) / spread) ** 0.8 * (1 - row * 0.07)
                if fade <= 0.03:
                    continue
                bar = pygame.FRect(left, horizon + 26 + row * 31, width, 9)
                canvas.rounded(bar, 4.5, theme.mix(self.SEA, band, fade))

    def _draw_name(self, canvas: Canvas, middle: float, horizon: float) -> None:
        size = self.LETTER
        studio = self.story.studio
        letters = [*studio["before"], None, *studio["after"]]
        slot = 134  # espaço da maçã no lugar da letra "a"
        widths = [
            canvas.text_size(letter, size, "display")[0] + 15 if letter else slot
            for letter in letters
        ]
        x = middle - sum(widths) / 2
        top = horizon - canvas.baseline(size, "display")
        # O contorno também fica acima da linha do mar: nada do nome entra na água.
        top -= size * 0.145
        for index, (letter, width) in enumerate(zip(letters, widths)):
            if letter is None:
                apple_x, wave = x + slot / 2 - 2, index
            else:
                begin = self.MERGE + 0.12 + abs(index - len(studio["before"])) * 0.075
                fall = progress(self.time, begin, 0.6)
                if fall > 0:
                    height = (1 - bounce(fall)) * horizon + self._hover(index) * fall
                    canvas.sign_text(
                        letter, x + width / 2, top - height, size, theme.WHITE, theme.INK
                    )
            x += width

        merge = ease_in_out(progress(self.time, self.MERGE, 0.55))
        fall = ease_in(progress(self.time, 0, self.DROP))
        box = lerp(400, 160, merge)
        # A maçã termina a 43,6% do centro do quadro, e encosta na linha do mar.
        # Depois que o nome se forma, ela flutua no mesmo ritmo das letras vizinhas.
        hover = self._hover(wave) * progress(self.time, self.MERGE + 0.4, 0.6)
        y = lerp(-260, horizon - box * 0.436 - hover, fall)
        x = lerp(middle, apple_x, merge)
        frame = int(max(0, self.time - self.DROP) * FRAME_RATE * 1.25)
        self.apple.draw(canvas, frame, x, y, box)

    def _hover(self, index: int) -> float:
        """Altura acima da água, em uma onda que passa pelas letras. Nunca é negativa."""
        return 3.5 * (1 + math.sin(self.time * 2.4 - index * 0.8))

    def skip(self) -> None:
        self.game.advance()


class AcademyScene(Scene):
    """A maçã vira corações; quando eles viram maçã de novo, entra o nome."""

    fade_in = 0
    LAST_FRAME = 131
    CAPTION = 3.25  # instante em que os corações voltam a ser maçã
    END = 5.4

    def __init__(self, game) -> None:
        super().__init__(game)
        self.heart = FrameStrip("heart", self.LAST_FRAME, 560)

    def update(self, delta: float) -> None:
        super().update(delta)
        if self.time >= self.END:
            self.game.advance()

    def draw(self, canvas: Canvas) -> None:
        canvas.fill(theme.WHITE)
        middle, center_y = canvas.width / 2, canvas.height * 0.43
        self.heart.draw(canvas, int(self.time * FRAME_RATE), middle, center_y, 560)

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
