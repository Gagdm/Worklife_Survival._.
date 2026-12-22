"""A cidade da tela inicial, desenhada em camadas.

As formas vêm de shared/content/scenery.json e são desenhadas direto na tela,
no tamanho final. Por isso continuam nítidas em qualquer zoom.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache

import pygame

from worklife import theme
from worklife.canvas import WORLD_SIZE, Canvas
from worklife.paths import SHARED

CLOUD_LOOP = 2500  # largura da faixa de nuvens
_CIRCLE = [(math.cos(i * math.tau / 48), math.sin(i * math.tau / 48)) for i in range(48)]


@dataclass
class Camera:
    """Converte posições do cenário em posições da tela."""

    x: float
    y: float
    zoom: float
    canvas: Canvas

    def point(self, x: float, y: float) -> tuple[float, float]:
        return (
            (x - self.x) * self.zoom + self.canvas.width / 2,
            (y - self.y) * self.zoom + self.canvas.height / 2,
        )

    def rect(self, rect: pygame.FRect) -> pygame.FRect:
        return pygame.FRect(*self.point(rect.x, rect.y), rect.w * self.zoom, rect.h * self.zoom)

    def at_depth(self, depth: float, home: Camera) -> Camera:
        """Câmera de uma camada: quanto mais longe, menos ela acompanha."""
        zoom = home.zoom * (self.zoom / home.zoom) ** (0.35 + 0.65 * depth)
        return Camera(
            home.x + (self.x - home.x) * depth,
            home.y + (self.y - home.y) * depth,
            zoom,
            self.canvas,
        )


@lru_cache(maxsize=1)
def _load() -> dict:
    data = json.loads((SHARED / "content" / "scenery.json").read_text(encoding="utf-8"))
    for shapes in [data["room"], *(layer["shapes"] for layer in data["layers"])]:
        for shape in shapes:
            shape[1] = theme.rgb(shape[1])
    data["sky"] = [theme.rgb(color) for color in data["sky"]]
    return data


@lru_cache(maxsize=2)
def _sky(width: int, height: int) -> pygame.Surface:
    strip = pygame.Surface((1, 64))
    top, bottom = _load()["sky"]
    for y in range(64):
        strip.set_at((0, y), theme.mix(top, bottom, y / 63))
    return pygame.transform.smoothscale(strip, (width, height)).convert()


@lru_cache(maxsize=160)
def _oval(width: int, height: int, color: tuple) -> pygame.Surface:
    big = pygame.Surface((width * 2, height * 2), pygame.SRCALPHA)
    big.fill((*color, 0))
    pygame.draw.ellipse(big, color, big.get_rect())
    return pygame.transform.smoothscale(big, (width, height))


def _draw_shapes(surface: pygame.Surface, shapes: list, camera: Camera) -> None:
    scale = camera.canvas.scale
    # A origem é arredondada uma vez, para a camada inteira andar junta.
    left, top = (round(value * scale) for value in camera.point(0, 0))
    _draw_shapes_at(surface, shapes, left, top, camera.zoom * scale)


def _draw_shapes_at(
    surface: pygame.Surface, shapes: list, left: int, top: int, zoom: float
) -> None:
    width, height = surface.get_size()
    for kind, color, *values in shapes:
        if kind == "r":
            x, y, w, h = values
            x0, y0 = left + round(x * zoom), top + round(y * zoom)
            if x0 < width and y0 < height:
                x1, y1 = left + round((x + w) * zoom), top + round((y + h) * zoom)
                if x1 > 0 and y1 > 0:
                    surface.fill(color, (x0, y0, max(1, x1 - x0), max(1, y1 - y0)))
        elif kind == "p":
            points = [
                (left + values[i] * zoom, top + values[i + 1] * zoom)
                for i in range(0, len(values), 2)
            ]
            if min(p[0] for p in points) < width and max(p[0] for p in points) > 0:
                pygame.draw.polygon(surface, color, points)
                pygame.draw.aalines(surface, color, True, points)
        else:
            x, y, rx, ry = values
            x0, y0 = left + (x - rx) * zoom, top + (y - ry) * zoom
            size = round(rx * 2 * zoom), round(ry * 2 * zoom)
            if x0 > width or y0 > height or x0 + size[0] < 0 or y0 + size[1] < 0:
                continue
            if size[0] > 700:
                center = left + x * zoom, top + y * zoom
                pygame.draw.circle(surface, color, center, rx * zoom)
                pygame.draw.aacircle(surface, color, center, rx * zoom, 2)
            elif min(size) > 0:
                surface.blit(_oval(*size, color), (round(x0), round(y0)))


def _first_visible(layer: dict, view: Camera) -> int:
    """Índice da última forma que cobre a tela inteira, ou -1.

    O que vem antes dela, nesta camada e nas de trás, não precisa ser desenhado.
    """
    x0, y0 = view.point(0, 0)
    shapes = layer["shapes"]
    for index in range(len(shapes) - 1, -1, -1):
        kind, _, *values = shapes[index]
        if kind != "r":
            continue
        x, y, w, h = (value * view.zoom for value in values)
        covers_x = x0 + x <= 0 and x0 + x + w >= view.canvas.width
        if covers_x and y0 + y <= 0 and y0 + y + h >= view.canvas.height:
            return index
    return -1


class _Still:
    """Camadas prontas para a câmera parada: na tela inicial, só as nuvens mudam de lugar."""

    def __init__(self) -> None:
        self.key: tuple = ()
        self.layers: dict[str, tuple[pygame.Surface, int, int]] = {}

    def fetch(self, layer: dict, view: Camera) -> tuple[pygame.Surface, tuple[int, int]]:
        surface, scale = view.canvas.surface, view.canvas.scale
        key = surface.get_size(), round(view.zoom * scale, 6)
        if key != self.key:
            self.key, self.layers = key, {}
        left, top = (round(value * scale) for value in view.point(0, 0))
        if layer["name"] not in self.layers:
            self.layers[layer["name"]] = self._paint(layer, view, left, top)
        image, x, y = self.layers[layer["name"]]
        return image, (left + x, top + y)

    @staticmethod
    def _paint(layer: dict, view: Camera, left: int, top: int) -> tuple[pygame.Surface, int, int]:
        """Pinta a camada e guarda só a parte usada. As nuvens têm folga dos lados."""
        width, height = view.canvas.surface.get_size()
        margin = width if layer.get("drift") else 0
        sheet = pygame.Surface((width + margin * 2, height), pygame.SRCALPHA)
        zoom = view.zoom * view.canvas.scale
        _draw_shapes_at(sheet, layer["shapes"], left + margin, top, zoom)
        box = sheet.get_bounding_rect()
        image = sheet.subsurface(box).copy()
        return image, box.x - margin - left, box.y - top


_still = _Still()


def prepare(home: Camera) -> None:
    """Pinta as camadas da tela inicial antes da hora, para o zoom não engasgar no fim."""
    for layer in _load()["layers"][:-1]:
        _still.fetch(layer, home.at_depth(layer["depth"], home))


def _draw_layer(layer: dict, view: Camera, still: bool, first: int = 0) -> None:
    if still:
        view.canvas.surface.blit(*_still.fetch(layer, view))
    else:
        _draw_shapes(view.canvas.surface, layer["shapes"][first:], view)


def draw_city(canvas: Canvas, camera: Camera, home: Camera, time: float) -> None:
    """`home` é o enquadramento inicial. Com a câmera parada, só as nuvens se movem aqui."""
    still = abs(camera.zoom / home.zoom - 1) < 1e-6
    views = []
    for layer in reversed(_load()["layers"][:-1]):
        view = camera.at_depth(layer["depth"], home)
        first = -1 if still else _first_visible(layer, view)
        views.append((layer, view, max(0, first)))
        if first >= 0:
            break
        if "drift" in layer:
            # As nuvens dão a volta: a mesma faixa entra de novo pela esquerda.
            view.x -= layer["drift"] * time % CLOUD_LOOP
            again = Camera(view.x + CLOUD_LOOP, view.y, view.zoom, canvas)
            views.append((layer, again, 0))
    else:
        canvas.surface.blit(_sky(*canvas.surface.get_size()), (0, 0))
    for layer, view, first in reversed(views):
        _draw_layer(layer, view, still, first)


def wind(x: float, y: float, time: float) -> float:
    """Quanto o vento empurra um ponto das copas: mais no alto, nada na base."""
    reach = 6 * max(0.0, min(1.0, (900 - y) / 110))
    gust = 0.65 + 0.35 * math.sin(time * 0.45)
    return reach * gust * (math.sin(time * 1.4 + x * 0.012) + 0.3 * math.sin(time * 3.1 + x * 0.05))


def draw_garden(canvas: Canvas, camera: Camera, home: Camera, time: float) -> None:
    """As copas ficam sempre na base da tela, seja qual for a proporção da janela."""
    layer = _load()["layers"][-1]
    view = camera.at_depth(layer["depth"], home)
    view.y += WORLD_SIZE[1] - (home.y + canvas.height / 2 / home.zoom)
    width = canvas.width + 40

    def fill(points: list[tuple[float, float]], color: tuple) -> None:
        points = [(x * canvas.scale, y * canvas.scale) for x, y in points]
        pygame.draw.polygon(canvas.surface, color, points)
        pygame.draw.aalines(canvas.surface, color, True, points)

    for kind, color, x, y, w, h in layer["shapes"]:
        if kind == "r":
            canvas.rect(view.rect(pygame.FRect(x, y, w, h)), color)
            continue
        # O contorno é refeito a cada quadro, para andar menos de um pixel sem pular.
        cx, cy = view.point(x + wind(x, y, time), y)
        rx, ry = w * view.zoom, h * view.zoom
        if -rx - 40 < cx < width + rx:
            fill([(cx + rx * dx, cy + ry * dy) for dx, dy in _CIRCLE], color)
    # Poucas folhas soltas atravessam a cena, cada uma no seu tempo.
    for index in range(3):
        run = (time / (17 + index * 4) + index * 0.37) % 1
        x, y = -200 + 1900 * run, 600 + index * 80 + 40 * math.sin(time * 0.7 + index * 2)
        angle = 0.4 + 0.8 * math.sin(time * 1.3 + index)
        thick = 2 + 3 * abs(math.cos(time * 0.9 + index))
        blade = []
        for dx, dy in _CIRCLE:
            # A elipse afina nas pontas e vira folha.
            px, py = dx * 11, dy * thick * (1 - dx * dx * 0.6)
            blade.append(
                view.point(
                    x + px * math.cos(angle) - py * math.sin(angle),
                    y + px * math.sin(angle) + py * math.cos(angle),
                )
            )
        fill(blade, theme.rgb("#86B838"))


def draw_room(canvas: Canvas, camera: Camera) -> None:
    _draw_shapes(canvas.surface, _load()["room"], camera)
