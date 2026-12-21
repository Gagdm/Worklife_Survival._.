"""Superfície de desenho em medidas lógicas.

As cenas pensam em uma tela de 1280 × 800. O Canvas converte para o tamanho
real da janela, então o jogo se adapta a qualquer resolução sem esticar a arte.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import cache, lru_cache

import pygame

from worklife import theme
from worklife.paths import RESOURCES, SHARED

BASE_SIZE = (1280, 800)
WORLD_SIZE = (1512, 982)  # tamanho dos cenários originais
_FONTS = {"medium": "Medium", "bold": "Bold", "black": "Black"}


@cache
def load_image(name: str) -> pygame.Surface:
    return pygame.image.load(SHARED / "images" / f"{name}.png").convert_alpha()


@lru_cache(maxsize=128)
def scaled_image(name: str, width: int, height: int) -> pygame.Surface:
    return pygame.transform.smoothscale(load_image(name), (max(1, width), max(1, height)))


@lru_cache(maxsize=128)
def font(weight: str, pixels: int) -> pygame.font.Font:
    return pygame.font.Font(RESOURCES / "fonts" / f"Nunito-{_FONTS[weight]}.ttf", pixels)


@lru_cache(maxsize=512)
def _text(text: str, weight: str, pixels: int, color: tuple) -> pygame.Surface:
    return font(weight, pixels).render(text, True, color)


@lru_cache(maxsize=256)
def _rounded(width: int, height: int, radius: int, color: tuple) -> pygame.Surface:
    """Retângulo de cantos suaves: desenhado grande e reduzido."""
    big = pygame.Surface((width * 3, height * 3), pygame.SRCALPHA)
    big.fill((*color[:3], 0))
    pygame.draw.rect(big, color, big.get_rect(), border_radius=radius * 3)
    image = pygame.transform.smoothscale(big, (width, height))
    # A redução deixa o miolo levemente translúcido; aqui ele volta a ser sólido.
    core = image.get_rect().inflate(-4, -4)
    if core.width > 0 and core.height > 0:
        pygame.draw.rect(image, color, core, border_radius=max(0, radius - 2))
    return image


@lru_cache(maxsize=16)
def _ellipse(width: int, height: int, color: tuple) -> pygame.Surface:
    big = pygame.Surface((width * 3, height * 3), pygame.SRCALPHA)
    big.fill((*color[:3], 0))
    pygame.draw.ellipse(big, color, big.get_rect())
    return pygame.transform.smoothscale(big, (width, height))


@lru_cache(maxsize=32)
def _shadow(width: int, height: int, radius: int, blur: int, alpha: int) -> pygame.Surface:
    surface = pygame.Surface((width + blur * 4, height + blur * 4), pygame.SRCALPHA)
    rect = pygame.Rect(blur * 2, blur * 2, width, height)
    pygame.draw.rect(surface, (0, 0, 0, alpha), rect, border_radius=radius)
    return pygame.transform.gaussian_blur(surface, blur)


@lru_cache(maxsize=512)
def _wrap(text: str, limit: float, weight: str, pixels: int) -> list[str]:
    measure = font(weight, pixels).size
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and measure(candidate)[0] > limit:
            lines.append(line)
            line = word
        else:
            line = candidate
    # Evita que a última linha fique com uma única palavra.
    if lines and " " not in line:
        head, _, tail = lines[-1].rpartition(" ")
        if head and measure(f"{tail} {line}")[0] <= limit:
            lines[-1], line = head, f"{tail} {line}"
    return [*lines, line]


class Canvas:
    def __init__(self, surface: pygame.Surface) -> None:
        self.surface = surface
        width, height = surface.get_size()
        self.scale = min(width / BASE_SIZE[0], height / BASE_SIZE[1])
        self.width = width / self.scale
        self.height = height / self.scale

    def px(self, value: float) -> int:
        return round(value * self.scale)

    def to_logical(self, position: tuple[int, int]) -> tuple[float, float]:
        return position[0] / self.scale, position[1] / self.scale

    # ------------------------------------------------------------------ formas

    def fill(self, color: tuple, alpha: float = 1) -> None:
        if alpha >= 1:
            self.surface.fill(color)
        elif alpha > 0:
            veil = pygame.Surface(self.surface.get_size())
            veil.fill(color)
            veil.set_alpha(round(alpha * 255))
            self.surface.blit(veil, (0, 0))

    def rounded(self, rect: pygame.FRect, radius: float, color: tuple, alpha: float = 1) -> None:
        width, height = self.px(rect.width), self.px(rect.height)
        if width <= 0 or height <= 0:
            return
        image = _rounded(width, height, min(self.px(radius), width // 2, height // 2), color)
        self._blit(image, self.px(rect.x), self.px(rect.y), alpha)

    def shadow(self, rect: pygame.FRect, radius: float, blur: float = 14, alpha: int = 60) -> None:
        soft = max(1, self.px(blur))
        size = self.px(rect.width), self.px(rect.height)
        image = _shadow(*size, self.px(radius), soft, alpha)
        self.surface.blit(image, (self.px(rect.x) - soft * 2, self.px(rect.y + 6) - soft * 2))

    def circle(self, x: float, y: float, radius: float, color: tuple, alpha: float = 1) -> None:
        box = pygame.FRect(x - radius, y - radius, radius * 2, radius * 2)
        self.rounded(box, radius, color, alpha)

    def ellipse(self, rect: pygame.FRect, color: tuple) -> None:
        self._blit(
            _ellipse(self.px(rect.width), self.px(rect.height), color),
            self.px(rect.x),
            self.px(rect.y),
        )

    def polygon(self, points: Sequence[tuple[float, float]], color: tuple) -> None:
        """Polígono com bordas suaves, para ícones e a ponta dos balões."""
        left, top = min(p[0] for p in points), min(p[1] for p in points)
        width, height = max(p[0] for p in points) - left, max(p[1] for p in points) - top
        size = max(1, self.px(width)), max(1, self.px(height))
        big = pygame.Surface((size[0] * 4, size[1] * 4), pygame.SRCALPHA)
        big.fill((*color[:3], 0))
        k = 4 * self.scale
        pygame.draw.polygon(big, color, [((x - left) * k, (y - top) * k) for x, y in points])
        small = pygame.transform.smoothscale(big, size)
        self.surface.blit(small, (self.px(left), self.px(top)))

    # ------------------------------------------------------------------ imagens

    def _blit(self, image: pygame.Surface, x: int, y: int, alpha: float = 1) -> None:
        if alpha <= 0:
            return
        if alpha < 1:
            image = image.copy()
            image.fill((255, 255, 255, round(alpha * 255)), special_flags=pygame.BLEND_RGBA_MULT)
        self.surface.blit(image, (x, y))

    def image(self, name: str, rect: pygame.FRect, alpha: float = 1) -> None:
        picture = scaled_image(name, self.px(rect.width), self.px(rect.height))
        self._blit(picture, self.px(rect.x), self.px(rect.y), alpha)

    def background(self, name: str, offset_x: float = 0) -> None:
        """Cenário preenchendo a tela, sem distorcer, com o chão sempre visível."""
        zoom = max(self.width / WORLD_SIZE[0], self.height / WORLD_SIZE[1])
        width, height = WORLD_SIZE[0] * zoom, WORLD_SIZE[1] * zoom
        picture = scaled_image(f"backgrounds/{name}", self.px(width) + 1, self.px(height) + 1)
        crop_x = self.px((width - self.width) / 2)
        crop_y = self.px((height - self.height) * 0.85)
        area = pygame.Rect(crop_x, crop_y, self.surface.get_width() + 1, self.surface.get_height())
        self.surface.blit(picture, (self.px(offset_x), 0), area)

    # ------------------------------------------------------------------ texto

    def text_size(self, text: str, size: float, weight: str = "medium") -> tuple[float, float]:
        width, height = font(weight, self.px(size)).size(text)
        return width / self.scale, height / self.scale

    def text(
        self,
        text: str,
        x: float,
        y: float,
        size: float,
        color: tuple = theme.INK,
        weight: str = "medium",
        align: str = "left",
        alpha: float = 1,
    ) -> None:
        image = _text(text, weight, self.px(size), color)
        shift = {"left": 0, "center": image.get_width() / 2, "right": image.get_width()}[align]
        self._blit(image, round(x * self.scale - shift), self.px(y), alpha)

    def wrap(self, text: str, width: float, size: float, weight: str = "medium") -> list[str]:
        return _wrap(text, width * self.scale, weight, self.px(size))

    def paragraph(
        self,
        text: str,
        x: float,
        y: float,
        width: float,
        size: float,
        color: tuple = theme.INK,
        weight: str = "medium",
        align: str = "left",
        alpha: float = 1,
        leading: float = 1.32,
        draw: bool = True,
    ) -> float:
        """Escreve com quebra de linha e devolve a altura ocupada."""
        lines = self.wrap(text, width, size, weight)
        if draw and alpha > 0:
            anchor = {"left": x, "center": x + width / 2, "right": x + width}[align]
            for index, line in enumerate(lines):
                self.text(
                    line, anchor, y + index * size * leading, size, color, weight, align, alpha
                )
        return len(lines) * size * leading
