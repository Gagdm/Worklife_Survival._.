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
from worklife.canvas import OPAQUE, WORLD_SIZE, Canvas, disc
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
    return pygame.transform.smoothscale(strip, (width, height)).convert(OPAQUE)


@lru_cache(maxsize=160)
def _oval(width: int, height: int, color: tuple) -> pygame.Surface:
    big = pygame.Surface((width * 2, height * 2), pygame.SRCALPHA)
    big.fill((*color, 0))
    pygame.draw.ellipse(big, color, big.get_rect())
    return pygame.transform.smoothscale(big, (width, height))


def _draw_shapes(
    surface: pygame.Surface, shapes: list, camera: Camera, cover: pygame.Rect | None = None
) -> None:
    scale = camera.canvas.scale
    # A origem é arredondada uma vez, para a camada inteira andar junta.
    left, top = (round(value * scale) for value in camera.point(0, 0))
    _draw_shapes_at(surface, shapes, left, top, camera.zoom * scale, cover)


def _draw_shapes_at(
    surface: pygame.Surface,
    shapes: list,
    left: int,
    top: int,
    zoom: float,
    cover: pygame.Rect | None = None,
) -> None:
    """`cover` é uma parede mais à frente: o que fica atrás dela não é pintado."""
    width, height = surface.get_size()
    a, b, c, d = (cover.x, cover.right, cover.y, cover.bottom) if cover else (0, 0, 0, 0)
    for kind, color, *values in shapes:
        if kind == "r":
            x, y, w, h = values
            x0, y0 = left + round(x * zoom), top + round(y * zoom)
            if x0 < width and y0 < height:
                x1, y1 = left + round((x + w) * zoom), top + round((y + h) * zoom)
                if x1 > 0 and y1 > 0:
                    if a < b and y0 >= c and min(y1, height) <= d:
                        if x0 >= a:
                            x0 = max(x0, b)
                        elif x1 <= b:
                            x1 = min(x1, a)
                        if x0 >= x1:
                            continue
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
                disc(surface, color, center, rx * zoom)
            elif min(size) > 0:
                surface.blit(_oval(*size, color), (round(x0), round(y0)))


def _walls(layer: dict, view: Camera) -> list[tuple[int, pygame.Rect]]:
    """Paredes grandes da camada na tela, em pixels, com a posição de cada uma na lista."""
    if "walls" not in layer:
        layer["walls"] = [
            (index, shape[2:])
            for index, shape in enumerate(layer["shapes"])
            if shape[0] == "r" and shape[4] > 300 and shape[5] > 200
        ]
    scale = view.canvas.scale
    left, top = (round(value * scale) for value in view.point(0, 0))
    zoom, screen = view.zoom * scale, view.canvas.surface.get_rect()
    result = []
    for index, (x, y, w, h) in layer["walls"]:
        x0, y0 = left + round(x * zoom), top + round(y * zoom)
        x1, y1 = left + round((x + w) * zoom), top + round((y + h) * zoom)
        result.append((index, pygame.Rect(x0, y0, x1 - x0, y1 - y0).clip(screen)))
    return result


def _area(rect: pygame.Rect) -> int:
    return rect.w * rect.h


class _Still:
    """Cidade pronta para a câmera parada: na tela inicial, só as nuvens mudam de lugar.

    São três imagens: o céu, a faixa de nuvens e os prédios.
    """

    def __init__(self) -> None:
        self.key: tuple = ()

    def prepare(self, home: Camera) -> None:
        size = home.canvas.surface.get_size()
        key = size, round(home.zoom, 6)
        if key == self.key:
            return
        self.key = key
        layers = _load()["layers"][:-1]
        split = next(index for index, layer in enumerate(layers) if "drift" in layer)
        self.sky = _sky(*size).copy()
        for layer in layers[:split]:
            _draw_shapes(self.sky, layer["shapes"], home)

        # As nuvens têm folga dos lados, para entrar e sair da tela.
        margin = size[0]
        sheet = pygame.Surface((margin * 3, size[1]), pygame.SRCALPHA)
        left, top = (round(value * home.canvas.scale) for value in home.point(0, 0))
        zoom = home.zoom * home.canvas.scale
        _draw_shapes_at(sheet, layers[split]["shapes"], left + margin, top, zoom)
        box = sheet.get_bounding_rect()
        self.clouds = sheet.subsurface(box).copy()
        self.drift = layers[split]["drift"]
        self.corner = box.x - margin, box.y

        self.buildings = pygame.Surface(size, pygame.SRCALPHA)
        for layer in layers[split + 1 :]:
            _draw_shapes(self.buildings, layer["shapes"], home)
        # Dali para baixo os prédios tomam a largura toda: o céu nem aparece.
        self.ground = _solid_from(self.buildings)
        below = self.buildings.subsurface((0, self.ground, size[0], size[1] - self.ground))
        self.base = below.convert(OPAQUE)
        self.buildings = self.buildings.subsurface((0, 0, size[0], self.ground)).copy()
        # Quase tudo é opaco ou vazio, e assim a cópia pula o que não precisa misturar.
        self.buildings.set_alpha(255, pygame.RLEACCEL)

    def draw(self, home: Camera, time: float) -> None:
        self.prepare(home)
        surface, zoom = home.canvas.surface, home.zoom * home.canvas.scale
        above = pygame.Rect(0, 0, surface.get_width(), self.ground)
        surface.set_clip(above)
        surface.blit(self.sky, (0, 0))
        shift = self.drift * time % CLOUD_LOOP
        for x in (shift, shift - CLOUD_LOOP):
            surface.blit(self.clouds, (self.corner[0] + round(x * zoom), self.corner[1]))
        surface.blit(self.buildings, (0, 0))
        surface.set_clip(None)
        surface.blit(self.base, (0, self.ground))


def _solid_from(image: pygame.Surface) -> int:
    """Primeira linha a partir da qual a imagem não tem nenhum ponto vazio."""
    holes = pygame.mask.from_surface(image, 254)
    holes.invert()
    boxes = holes.get_bounding_rects()
    return min(image.get_height() - 1, max((box.bottom for box in boxes), default=0))


_still = _Still()


def draw_city(canvas: Canvas, camera: Camera, home: Camera, time: float) -> None:
    """`home` é o enquadramento inicial. Com a câmera parada, só as nuvens se movem aqui."""
    if abs(camera.zoom / home.zoom - 1) < 1e-6:
        _still.draw(home, time)
        return
    views = []
    screen = canvas.surface.get_rect()
    cover = pygame.Rect(0, 0, 0, 0)
    for layer in reversed(_load()["layers"][:-1]):
        view = camera.at_depth(layer["depth"], home)
        walls = _walls(layer, view)
        # Uma parede que toma a tela inteira esconde tudo o que vem antes dela.
        first = max((index for index, wall in walls if wall == screen), default=-1)
        # Dentro da própria camada, uma parede também esconde as formas de antes dela.
        front, wall = max(walls, key=lambda item: _area(item[1]), default=(0, cover))
        if front > max(0, first) and _area(wall) > _area(cover):
            views.append((layer, view, front, None, cover))
            views.append((layer, view, max(0, first), front, wall))
        else:
            views.append((layer, view, max(0, first), None, cover))
        if first >= 0:
            break
        if "drift" in layer:
            # As nuvens dão a volta: a mesma faixa entra de novo pela esquerda.
            view.x -= layer["drift"] * time % CLOUD_LOOP
            again = Camera(view.x + CLOUD_LOOP, view.y, view.zoom, canvas)
            views.append((layer, again, 0, None, cover))
        cover = max((cover, *(wall for _, wall in walls)), key=_area)
    else:
        canvas.surface.blit(_sky(*canvas.surface.get_size()), (0, 0))
    for layer, view, first, last, cover in reversed(views):
        _draw_shapes(canvas.surface, layer["shapes"][first:last], view, cover)


def wind(x: float, y: float, time: float) -> float:
    """Quanto o vento empurra um ponto das copas: mais no alto, nada na base."""
    reach = 6 * max(0.0, min(1.0, (900 - y) / 110))
    gust = 0.65 + 0.35 * math.sin(time * 0.45)
    return reach * gust * (math.sin(time * 1.4 + x * 0.012) + 0.3 * math.sin(time * 3.1 + x * 0.05))


def _fill(canvas: Canvas, points: list[tuple[float, float]], color: tuple) -> None:
    points = [(x * canvas.scale, y * canvas.scale) for x, y in points]
    pygame.draw.polygon(canvas.surface, color, points)
    pygame.draw.aalines(canvas.surface, color, True, points)


def draw_garden(canvas: Canvas, camera: Camera, home: Camera, time: float) -> None:
    """As copas ficam sempre na base da tela, seja qual for a proporção da janela."""
    layer = _load()["layers"][-1]
    view = camera.at_depth(layer["depth"], home)
    view.y += WORLD_SIZE[1] - (home.y + canvas.height / 2 / home.zoom)
    width = canvas.width + 40

    for kind, color, x, y, w, h in layer["shapes"]:
        if kind == "r":
            canvas.rect(view.rect(pygame.FRect(x, y, w, h)), color)
            continue
        # O contorno é refeito a cada quadro, para andar menos de um pixel sem pular.
        cx, cy = view.point(x + wind(x, y, time), y)
        rx, ry = w * view.zoom, h * view.zoom
        if -rx - 40 < cx < width + rx:
            _fill(canvas, [(cx + rx * dx, cy + ry * dy) for dx, dy in _CIRCLE], color)


def draw_leaves(canvas: Canvas, home: Camera, time: float) -> None:
    """Folhas soltas, na frente de tudo, inclusive da adinha."""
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
                home.point(
                    x + px * math.cos(angle) - py * math.sin(angle),
                    y + px * math.sin(angle) + py * math.cos(angle),
                )
            )
        _fill(canvas, blade, theme.rgb("#86B838"))


def draw_room(canvas: Canvas, camera: Camera) -> None:
    _draw_shapes(canvas.surface, _load()["room"], camera)
