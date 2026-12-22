"""Superfície de desenho em medidas lógicas.

As cenas pensam em uma tela de 1280 × 800. O Canvas converte para o tamanho
real da janela, então o jogo se adapta a qualquer resolução sem esticar a arte.
"""

from __future__ import annotations

import math
import time
from collections.abc import Sequence
from functools import lru_cache

import pygame

from worklife import theme
from worklife.light import light as light_layer
from worklife.paths import RESOURCES, SHARED

BASE_SIZE = (1280, 800)
WORLD_SIZE = (1512, 982)  # tamanho dos cenários originais
_FONTS = {
    "medium": RESOURCES / "fonts" / "Nunito-Medium.ttf",
    "bold": RESOURCES / "fonts" / "Nunito-Bold.ttf",
    "display": SHARED / "fonts" / "TitanOne-Regular.ttf",
}


# O formato da tela: copiar entre superfícies iguais é bem mais rápido.
OPAQUE = pygame.Surface((1, 1), depth=32)
CLEAR = pygame.Surface((1, 1), pygame.SRCALPHA)


@lru_cache(maxsize=24)
def load_image(name: str) -> pygame.Surface:
    image = pygame.image.load(SHARED / "images" / f"{name}.webp")
    return image.convert(CLEAR)


@lru_cache(maxsize=48)
def scaled_image(name: str, width: int, height: int) -> pygame.Surface:
    return pygame.transform.smoothscale(_nearest(name, width), (max(1, width), max(1, height)))


@lru_cache(maxsize=24)
def _half(name: str, level: int) -> pygame.Surface:
    image = _half(name, level - 1) if level > 1 else load_image(name)
    return pygame.transform.smoothscale(image, (image.get_width() // 2, image.get_height() // 2))


def _nearest(name: str, width: int) -> pygame.Surface:
    """Versão já reduzida mais próxima do tamanho pedido, que é mais rápida de ajustar."""
    level = 0
    while load_image(name).get_width() >> (level + 1) >= max(64, width):
        level += 1
    return _half(name, level) if level else load_image(name)


@lru_cache(maxsize=10)
def background_image(name: str, width: int, height: int) -> pygame.Surface:
    """Cenário já no tamanho da janela.

    Tem um cache só dele: os muitos tamanhos da adinha expulsavam os cenários do
    outro, e refazer um deles no meio da caminhada travava o jogo.
    """
    image = pygame.image.load(SHARED / "images" / "backgrounds" / f"{name}.webp").convert(OPAQUE)
    return pygame.transform.smoothscale(image, (width, height))


@lru_cache(maxsize=128)
def font(weight: str, pixels: int) -> pygame.font.Font:
    return pygame.font.Font(_FONTS[weight], pixels)


@lru_cache(maxsize=512)
def _text(text: str, weight: str, pixels: int, color: tuple) -> pygame.Surface:
    return font(weight, pixels).render(text, True, color)


@lru_cache(maxsize=48)
def _sign(text: str, pixels: int, color: tuple, ink: tuple) -> tuple[pygame.Surface, int]:
    line, lip = max(2, round(pixels * 0.055)), max(2, round(pixels * 0.085))
    dark = _text(text, "display", pixels, ink)
    pad = line + 1
    size = dark.get_width() + pad * 2, dark.get_height() + pad * 2 + lip
    image = pygame.Surface(size, pygame.SRCALPHA)
    ring = [
        (math.cos(a) * line, math.sin(a) * line) for a in (i * math.tau / 24 for i in range(24))
    ]
    for drop in {0, lip // 2, lip}:
        for dx, dy in ring:
            image.blit(dark, (round(pad + dx), round(pad + dy + drop)))
    image.blit(_text(text, "display", pixels, color), (pad, pad))
    return image, pad


@lru_cache(maxsize=6)
def _dimmed(name: str, width: int, height: int, color: tuple, percent: int) -> pygame.Surface:
    """Imagem opaca já escurecida, para não misturar a tela inteira a cada quadro."""
    image = background_image(name, width, height).copy()
    veil = _veil(image.get_size(), color)
    veil.set_alpha(round(percent * 2.55))
    image.blit(veil, (0, 0))
    return image


@lru_cache(maxsize=4)
def _veil(size: tuple[int, int], color: tuple) -> pygame.Surface:
    veil = pygame.Surface(size)
    veil.fill(color)
    return veil


@lru_cache(maxsize=256)
def _disc(radius: int, color: tuple) -> pygame.Surface:
    big = pygame.Surface((radius * 6, radius * 6), pygame.SRCALPHA)
    big.fill((*color[:3], 0))
    pygame.draw.circle(big, color, (radius * 3, radius * 3), radius * 3)
    return pygame.transform.smoothscale(big, (radius * 2, radius * 2))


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


@lru_cache(maxsize=96)
def _polygon(points: tuple, color: tuple, detail: int) -> pygame.Surface:
    """Polígono suave. Os pontos vêm em pixels, a partir do canto (0, 0)."""
    width = math.ceil(max(x for x, _ in points)) + 1
    height = math.ceil(max(y for _, y in points)) + 1
    big = pygame.Surface((width * detail, height * detail), pygame.SRCALPHA)
    big.fill((*color[:3], 0))
    pygame.draw.polygon(big, color, [(x * detail, y * detail) for x, y in points])
    return pygame.transform.smoothscale(big, (width, height))


def disc(surface: pygame.Surface, color: tuple, center: tuple, radius: float) -> None:
    """Círculo grande e suave: um polígono de muitos lados com a borda suavizada.

    `aacircle` percorre a área inteira e fica caro em telas Retina.
    """
    if radius < 2:
        return
    count = max(24, round(4.5 * math.sqrt(radius)))
    edge = [
        (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a))
        for a in (math.tau * step / count for step in range(count))
    ]
    pygame.draw.polygon(surface, color, edge)
    pygame.draw.aalines(surface, color, True, edge)


def _typeset(text: str) -> list[str]:
    """Separa as palavras, mantendo juntas as que não podem ficar sozinhas.

    São as de uma letra, no fim de uma linha, e as últimas do parágrafo.
    """
    *words, line = text.split() or [""]
    while words and len(line) < 12:
        line = f"{words.pop()} {line}"
    groups, loose = [], ""
    for word in words:
        loose += word
        if len(word) == 1 and word.isalpha():
            loose += " "
        else:
            groups.append(loose)
            loose = ""
    return [*groups, loose + line]


@lru_cache(maxsize=512)
def _wrap(text: str, limit: float, weight: str, pixels: int, balanced: bool) -> list[str]:
    measure = font(weight, pixels).size
    words = _typeset(text)

    def fill(width: float) -> list[str]:
        lines = [words[0]]
        for word in words[1:]:
            candidate = f"{lines[-1]} {word}"
            if measure(candidate)[0] > width:
                lines.append(word)
            else:
                lines[-1] = candidate
        return lines

    lines = fill(limit)
    if balanced and len(lines) > 1:
        # Estreita até o limite em que o texto ganharia uma linha.
        narrow, fits = limit / 2, limit
        while fits - narrow > 2:
            middle = (narrow + fits) / 2
            attempt = fill(middle)
            if len(attempt) > len(lines) or max(measure(line)[0] for line in attempt) > middle:
                narrow = middle
            else:
                fits = middle
        lines = fill(fits)
    return lines


# Imagem, recorte e posição horizontal, em pixels. A posição pode ter fração.
Layer = tuple[pygame.Surface, pygame.Rect, float]
# Luz em volta da adinha: posição dos pés, altura dela e força do halo (0 a 1).
Light = tuple[float, float, float, float]
_lit_rooms: dict[tuple, pygame.Surface] = {}


class Canvas:
    def __init__(self, surface: pygame.Surface) -> None:
        self.surface = surface
        width, height = surface.get_size()
        self.scale = min(width / BASE_SIZE[0], height / BASE_SIZE[1])
        self.width = width / self.scale
        self.height = height / self.scale
        # Cenários que a placa de vídeo desenha atrás desta tela, quando a cena rola.
        self.layers: list[Layer] | None = None

    def px(self, value: float) -> int:
        return round(value * self.scale)

    def to_logical(self, position: tuple[int, int]) -> tuple[float, float]:
        return position[0] / self.scale, position[1] / self.scale

    # ------------------------------------------------------------------ formas

    def fill(self, color: tuple, alpha: float = 1) -> None:
        if alpha >= 1:
            self.surface.fill(color)
        elif alpha > 0:
            veil = _veil(self.surface.get_size(), color)
            veil.set_alpha(round(alpha * 255))
            self.surface.blit(veil, (0, 0))

    def rounded(self, rect: pygame.FRect, radius: float, color: tuple, alpha: float = 1) -> None:
        width, height = self.px(rect.width), self.px(rect.height)
        if width <= 0 or height <= 0:
            return
        corner = min(self.px(radius), width // 2, height // 2)
        if alpha >= 1 and corner > 0:
            self._rounded_solid(self.px(rect.x), self.px(rect.y), width, height, corner, color)
            return
        image = _rounded(width, height, corner, color)
        self._blit(image, self.px(rect.x), self.px(rect.y), alpha)

    def _rounded_solid(
        self, x: int, y: int, width: int, height: int, corner: int, color: tuple
    ) -> None:
        """Quatro cantos em cache e o miolo preenchido: barato em qualquer tamanho."""
        disc, right, bottom = _disc(corner, color), width - corner, height - corner
        for dx, cut_x in ((0, 0), (right, corner)):
            for dy, cut_y in ((0, 0), (bottom, corner)):
                self.surface.blit(disc, (x + dx, y + dy), (cut_x, cut_y, corner, corner))
        self.surface.fill(color, (x + corner, y, width - corner * 2, height))
        self.surface.fill(color, (x, y + corner, corner, height - corner * 2))
        self.surface.fill(color, (x + right, y + corner, corner, height - corner * 2))

    def snap(self, value: float) -> float:
        """Encosta uma posição no pixel mais próximo, para reaproveitar o cache."""
        return self.px(value) / self.scale

    def rect(self, rect: pygame.FRect, color: tuple) -> None:
        """Retângulo reto, alinhado aos pixels."""
        x, y = self.px(rect.x), self.px(rect.y)
        self.surface.fill(color, (x, y, self.px(rect.right) - x, self.px(rect.bottom) - y))

    def circle(self, x: float, y: float, radius: float, color: tuple, alpha: float = 1) -> None:
        if alpha >= 1 and radius * self.scale > 160:
            center = x * self.scale, y * self.scale
            disc(self.surface, color, center, radius * self.scale)
            return
        box = pygame.FRect(x - radius, y - radius, radius * 2, radius * 2)
        self.rounded(box, radius, color, alpha)

    def ellipse(self, rect: pygame.FRect, color: tuple) -> None:
        self._blit(
            _ellipse(self.px(rect.width), self.px(rect.height), color),
            self.px(rect.x),
            self.px(rect.y),
        )

    def polygon(
        self, points: Sequence[tuple[float, float]], color: tuple, alpha: float = 1
    ) -> None:
        """Polígono com bordas suaves. Formas que só mudam de lugar ficam em cache."""
        left = math.floor(min(p[0] for p in points) * self.scale)
        top = math.floor(min(p[1] for p in points) * self.scale)
        shape = tuple(
            (round(x * self.scale - left, 2), round(y * self.scale - top, 2)) for x, y in points
        )
        detail = 3 if max(max(p) for p in shape) < 900 else 2
        self._blit(_polygon(shape, color, detail), left, top, alpha)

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

    def _background_size(self) -> tuple[float, float, tuple[int, int]]:
        zoom = max(self.width / WORLD_SIZE[0], self.height / WORLD_SIZE[1])
        width, height = WORLD_SIZE[0] * zoom, WORLD_SIZE[1] * zoom
        return width, height, (self.px(width) + 1, self.px(height) + 1)

    def prepare_backgrounds(self, names: Sequence[str]) -> None:
        """Deixa os cenários prontos antes de a adinha chegar a eles."""
        for name in names:
            background_image(name, *self._background_size()[2])
            time.sleep(0.2)  # deixa o jogo respirar entre um e outro

    def light(self, light: Light) -> None:
        """Halo sobre o que já foi desenhado, para quando o cenário anda."""
        layer = light_layer(*self.surface.get_size(), *self._light_place(light))
        if self.layers is not None:
            # A tela transparente está vazia: copiar é bem mais rápido que misturar.
            layer.set_alpha(None)
        self.surface.blit(layer, (0, 0))
        layer.set_alpha(255)

    def _light_place(self, light: Light) -> tuple:
        x, ground, height, glow = light
        return self.px(x), self.px(ground - height * 0.52), self.px(height * 1.2), glow

    def lit(
        self, name: str, light: Light, dim: tuple | None = None, percent: int = 0
    ) -> pygame.Surface:
        """Sala iluminada, já misturada: na tela ela é só copiada."""
        size, place = self.surface.get_size(), self._light_place(light)
        key = name, size, place, percent
        if key not in _lit_rooms:
            room = Canvas(pygame.Surface(size, depth=32))
            room.background(name, 0, dim, percent / 100)
            room.light(light)
            if len(_lit_rooms) >= 6:
                _lit_rooms.pop(next(iter(_lit_rooms)), None)
            _lit_rooms[key] = room.surface
        return _lit_rooms[key]

    def backdrop(self, name: str) -> pygame.Surface:
        return background_image(name, *self._background_size()[2])

    def background(
        self,
        name: str,
        offset_x: float = 0,
        dim: tuple | None = None,
        amount: float = 0,
        light: Light | None = None,
    ) -> None:
        """Cenário preenchendo a tela, sem distorcer, com o chão sempre visível.

        `dim` e `amount` (0 a 1) escurecem a sala com uma cor. `light` acende um halo.
        """
        width, height, size = self._background_size()
        percent = round(amount * 100)
        if dim and percent:
            picture = _dimmed(name, *size, dim, percent)
        else:
            picture = self.backdrop(name)
        crop_x = self.px((width - self.width) / 2)
        crop_y = self.px((height - self.height) * 0.85)
        area = pygame.Rect(crop_x, crop_y, self.surface.get_width() + 1, self.surface.get_height())
        if light and self.layers is None:
            self.surface.blit(self.lit(name, light, dim, percent), (0, 0))
        elif self.layers is None:
            self.surface.blit(picture, (self.px(offset_x), 0), area)
        else:
            self.layers.append((picture, area.clip(picture.get_rect()), offset_x * self.scale))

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

    def baseline(self, size: float, weight: str) -> float:
        """Distância do topo do texto até a linha onde as letras se apoiam."""
        return font(weight, self.px(size)).get_ascent() / self.scale

    def sign_text(
        self, text: str, x: float, y: float, size: float, color: tuple, ink: tuple, alpha: float = 1
    ) -> None:
        """Letreiro: letra com contorno grosso e volume embaixo, centralizado em x."""
        image, pad = _sign(text, self.px(size), color, ink)
        self._blit(image, round(x * self.scale - image.get_width() / 2), self.px(y) - pad, alpha)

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
        reveal: int | None = None,
        balanced: bool = True,
    ) -> float:
        """Escreve com quebra de linha e devolve a altura ocupada.

        `balanced` deixa as linhas com quase o mesmo comprimento.
        `reveal` limita quantas letras aparecem, sem mudar as quebras de linha.
        """
        lines = _wrap(text, width * self.scale, weight, self.px(size), balanced)
        if draw and alpha > 0:
            anchor = {"left": x, "center": x + width / 2, "right": x + width}[align]
            for index, line in enumerate(lines):
                if reveal is not None:
                    line, reveal = line[: max(0, reveal)], reveal - len(line)
                    if not line:
                        break
                self.text(
                    line, anchor, y + index * size * leading, size, color, weight, align, alpha
                )
        return len(lines) * size * leading
