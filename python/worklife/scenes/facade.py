"""Fachada do prédio: a caminhada na janela, a tela inicial e a queda.

As três partes acontecem no mesmo cenário, com uma câmera que se move. Por isso
a tela "abre" da janela para o título sem nenhum corte.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from worklife import adinha, theme
from worklife.canvas import WORLD_SIZE, Canvas, load_image, scaled_image
from worklife.flow import Step
from worklife.motion import ease_in, ease_in_out, ease_out, lerp, progress, spring
from worklife.paths import RESOURCES
from worklife.scenes.base import Scene
from worklife.ui import Button

WALL = (126, 63, 17)
GLASS = (255, 185, 78)
WINDOWS = [
    pygame.FRect(x, y, w, h)
    for y, h in ((520.5, 160), (756.5, 160))
    for x, w in ((494.5, 144), (684.5, 144), (874.5, 144))
]
WINDOW = WINDOWS[0]
LEDGE = (580, 430)  # onde a adinha fica, na base do letreiro
START = pygame.FRect(690, 278, 318, 121)
ADINHA_HEIGHT = 142

# Abertura, em segundos.
WALK_START, WALK_END = 0.3, 2.7
OPEN_START, OPEN_END = 3.7, 5.3
JUMP_START, JUMP_END = 4.35, 5.2
TITLE_AT = 5.1
READY_AT = 5.7

# Queda.
SLIP, FALL_END, IRIS_START, FALL_DONE = 0.95, 2.05, 2.5, 3.15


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


class FacadeScene(Scene):
    fade_in = 0.4

    def __init__(self, game) -> None:
        super().__init__(game)
        self.falling = False
        self.opening = True

    def enter(self, step: Step) -> None:
        super().enter(step)
        self.falling = step is Step.FALL
        self.controls.buttons = []
        if step is Step.TITLE and self.game.has_seen_opening:
            self.skip()

    def skip(self) -> None:
        if not self.falling and self.time < READY_AT:
            self.time = READY_AT

    def update(self, delta: float) -> None:
        super().update(delta)
        if self.falling:
            self.sound_at(SLIP, "fall")
            if self.time >= FALL_DONE:
                self.game.advance()
        elif self.time >= READY_AT:
            self.game.has_seen_opening = True

    # ------------------------------------------------------------------ câmera

    def _title_camera(self, canvas: Canvas) -> Camera:
        zoom = max(canvas.width / WORLD_SIZE[0], canvas.height / WORLD_SIZE[1])
        return Camera(WORLD_SIZE[0] / 2, canvas.height / zoom / 2, zoom, canvas)

    def _travel(self, start: Camera, end: Camera, t: float) -> Camera:
        """Zoom em velocidade constante para o olho, seguindo em linha reta."""
        zoom = start.zoom * (end.zoom / start.zoom) ** t
        path = (1 / zoom - 1 / start.zoom) / (1 / end.zoom - 1 / start.zoom)
        return Camera(lerp(start.x, end.x, path), lerp(start.y, end.y, path), zoom, start.canvas)

    def _camera(self, canvas: Canvas) -> Camera:
        title = self._title_camera(canvas)
        if self.falling:
            close = Camera(LEDGE[0], self._fall_y() - 62, title.zoom * 3.1, canvas)
            t = ease_in_out(progress(self.time, SLIP + 0.1, FALL_END - SLIP - 0.1))
            return self._travel(title, close, t)
        window = Camera(WINDOW.centerx, WINDOW.centery, canvas.height * 0.74 / WINDOW.h, canvas)
        return self._travel(
            window, title, ease_in_out(progress(self.time, OPEN_START, OPEN_END - OPEN_START))
        )

    # ------------------------------------------------------------------ cenário

    def _draw_building(self, canvas: Canvas, camera: Camera) -> None:
        name = "backgrounds/buildingFacade"
        left, top = camera.point(0, 0)
        if camera.zoom < 1.05 * max(canvas.width / WORLD_SIZE[0], canvas.height / WORLD_SIZE[1]):
            size = (
                canvas.px(WORLD_SIZE[0] * camera.zoom) + 1,
                canvas.px(WORLD_SIZE[1] * camera.zoom) + 1,
            )
            canvas.surface.blit(scaled_image(name, *size), (canvas.px(left), canvas.px(top)))
        else:
            # De perto, amplia só o trecho visível.
            pixels = camera.zoom * canvas.scale
            first_x, first_y = max(0, int(-left / camera.zoom)), max(0, int(-top / camera.zoom))
            last_x = min(WORLD_SIZE[0], int((canvas.width - left) / camera.zoom) + 2)
            last_y = min(WORLD_SIZE[1], int((canvas.height - top) / camera.zoom) + 2)
            area = pygame.Rect(first_x, first_y, last_x - first_x, last_y - first_y)
            part = load_image(name).subsurface(area)
            scaled = pygame.transform.smoothscale(
                part, (round(area.w * pixels), round(area.h * pixels))
            )
            x, y = camera.point(first_x, first_y)
            canvas.surface.blit(scaled, (canvas.px(x), canvas.px(y)))
        # Parede e janelas em formas nítidas, para não borrar no zoom.
        wall = camera.rect(pygame.FRect(414, 446, 606, 536))
        self._plain(canvas, wall, WALL)
        for window in WINDOWS:
            self._plain(canvas, camera.rect(window), GLASS)

    @staticmethod
    def _plain(canvas: Canvas, rect: pygame.FRect, color: tuple) -> pygame.Rect:
        x, y = canvas.px(rect.x), canvas.px(rect.y)
        area = pygame.Rect(x, y, canvas.px(rect.right) - x, canvas.px(rect.bottom) - y)
        pygame.draw.rect(canvas.surface, color, area)
        return area

    def _draw_window_scene(self, canvas: Canvas, camera: Camera) -> None:
        """A adinha passando atrás do vidro, sem aparecer por inteiro."""
        area = self._plain(canvas, camera.rect(WINDOW), GLASS)
        canvas.surface.set_clip(area)
        detail = 1 - ease_in_out(progress(self.time, OPEN_START + 0.7, 0.6))
        light = theme.mix(GLASS, theme.WHITE, 0.4 * detail)
        dark = theme.mix(GLASS, WALL, 0.55 * detail)
        lamp_x, lamp_y = camera.point(WINDOW.x + 108, WINDOW.y + 34)
        z = camera.zoom
        canvas.polygon(
            [
                (lamp_x - 9 * z, lamp_y),
                (lamp_x + 9 * z, lamp_y),
                (lamp_x + 27 * z, lamp_y + 62 * z),
                (lamp_x - 27 * z, lamp_y + 62 * z),
            ],
            light,
        )
        self._plain(canvas, pygame.FRect(lamp_x - 0.8 * z, lamp_y - 40 * z, 1.6 * z, 34 * z), dark)
        canvas.polygon(
            [
                (lamp_x - 4 * z, lamp_y - 9 * z),
                (lamp_x + 4 * z, lamp_y - 9 * z),
                (lamp_x + 12 * z, lamp_y),
                (lamp_x - 12 * z, lamp_y),
            ],
            dark,
        )

        ground = WINDOW.bottom + 42
        height = ADINHA_HEIGHT * z
        walk = progress(self.time, WALK_START, WALK_END - WALK_START)
        # Velocidade constante e uma freada curta no fim.
        eased = walk if walk < 0.8 else 0.8 + 0.2 * (1 - (1 - (walk - 0.8) / 0.2) ** 2) * 0.5
        eased /= 0.9
        x = lerp(WINDOW.x - 78, WINDOW.centerx, eased)
        px, py = camera.point(x, ground)
        if walk < 1:
            adinha.draw_walking(canvas, px, py, height, eased * 2.5 + 0.25)
        elif self.time < JUMP_START:
            crouch = ease_in_out(progress(self.time, JUMP_START - 0.3, 0.3))
            settle = 0.05 * math.sin(progress(self.time, WALK_END, 0.45) * math.pi)
            blink = 3.15 < self.time < 3.5
            adinha.draw(
                canvas, "okays" if blink else "normal", px, py, height, 1 - settle - 0.12 * crouch
            )
        canvas.surface.set_clip(None)

    # ------------------------------------------------------------------ desenho

    def _fall_y(self) -> float:
        return LEDGE[1] + ease_in(progress(self.time, SLIP, FALL_END - SLIP)) * 380

    def draw(self, canvas: Canvas) -> None:
        camera = self._camera(canvas)
        self._draw_building(canvas, camera)
        if self.falling:
            self._draw_title(canvas, camera, 1 - progress(self.time, SLIP, 0.35))
            self._draw_fall(canvas, camera)
            return
        if self.time < OPEN_END:
            self._draw_window_scene(canvas, camera)
        self._draw_title(canvas, camera, 1)

        height = ADINHA_HEIGHT * camera.zoom
        if JUMP_START <= self.time < JUMP_END:
            t = progress(self.time, JUMP_START, JUMP_END - JUMP_START)
            x = lerp(WINDOW.centerx, LEDGE[0], t)
            y = lerp(WINDOW.bottom + 42, LEDGE[1], t) - 4 * 190 * t * (1 - t)
            adinha.draw(canvas, "happy", *camera.point(x, y), height, 1.08)
        elif self.time >= JUMP_END:
            landing = progress(self.time, JUMP_END, 0.35)
            squash = 1 - 0.14 * math.sin(landing * math.pi)
            point = camera.point(*LEDGE)
            happy = self.time < READY_AT or (self.controls.buttons and self.controls.is_hovered(0))
            if landing < 1:
                adinha.draw(canvas, "happy", *point, height, squash)
            else:
                hop = 7 * abs(math.sin(self.time * 7)) if happy else 0
                adinha.draw_idle(
                    canvas,
                    point[0],
                    point[1] - hop,
                    height,
                    self.time,
                    "happy" if happy else "normal",
                )

    def _draw_title(self, canvas: Canvas, camera: Camera, alpha: float) -> None:
        time = READY_AT if self.falling else self.time
        show = progress(time, TITLE_AT, 0.5)
        if show <= 0 or alpha <= 0:
            return
        size = 104 * camera.zoom
        top = camera.point(0, 22)[1] - (1 - spring(show)) * 60
        canvas.text(
            self.story.title,
            canvas.width / 2,
            top,
            size,
            (62, 27, 4),
            "black",
            "center",
            min(1, show * 2) * alpha,
        )

        pop = spring(progress(time, TITLE_AT + 0.15, 0.45))
        if pop > 0:
            rect = camera.rect(START)
            ready = not self.falling and self.time >= READY_AT
            if ready:
                if not self.controls.buttons:
                    self.controls.buttons = [Button(rect, self._press_start, style="hidden")]
                self.controls.buttons[0].rect = rect
            down = self.falling or (ready and self.controls.is_pressed(0))
            focused = ready and (self.controls.is_hovered(0) or self.controls.focus == 0)
            grow = 1.04 if focused and not down else 0.97 if down else 1
            shape = rect.scale_by(max(0.01, pop * grow))
            canvas.image("buttons/startPressed" if down else "buttons/start", shape, alpha)

        logo = _pygame_logo(canvas.px(118))
        logo.set_alpha(round(255 * alpha * show))
        x = canvas.surface.get_width() - logo.get_width() - canvas.px(20)
        canvas.surface.blit(
            logo, (x, canvas.surface.get_height() - logo.get_height() - canvas.px(16))
        )

    def _press_start(self) -> None:
        self.game.audio.play("tap")
        self.game.advance()

    def _draw_fall(self, canvas: Canvas, camera: Camera) -> None:
        """Vira de costas, balança a bundinha, escorrega e cai até o close."""
        height = ADINHA_HEIGHT * camera.zoom
        x, y = camera.point(LEDGE[0], self._fall_y())
        if self.time < SLIP:
            wiggle = math.sin((self.time - 0.2) * 22) * progress(self.time, 0.2, 0.1)
            adinha.draw(canvas, "fallFrame1", x + wiggle * 5, y, height, 0.97, wiggle * 7)
        else:
            self._draw_speed_lines(canvas)
            flap = "fallFrame2" if int(self.time * 9) % 2 == 0 else "fallFrame1"
            shake = math.sin(self.time * 26)
            adinha.draw(canvas, flap, x + shake * 3, y, height, 1.05, shake * 3)
            closing = progress(self.time, IRIS_START, FALL_DONE - 0.1 - IRIS_START)
            if closing > 0:
                iris(canvas, x, y - height * 0.2, 1 - ease_out(closing))

    def _draw_speed_lines(self, canvas: Canvas) -> None:
        for index in range(9):
            x = (index * 0.618 % 1) * canvas.width
            speed = 1500 + index * 130
            y = canvas.height - (self.time * speed + index * 211) % (canvas.height + 260)
            canvas.rounded(pygame.FRect(x, y, 5, 150), 2.5, theme.WHITE, 0.45)


def iris(canvas: Canvas, x: float, y: float, opening: float) -> None:
    """Fecha (0) ou abre (1) a cena em um círculo, como nos desenhos animados."""
    if opening >= 1:
        return
    size = canvas.surface.get_size()
    radius = opening * math.hypot(*size)
    if radius < 1:
        canvas.fill(theme.INK)
        return
    key = (255, 0, 255)
    center = x * canvas.scale, y * canvas.scale
    mask = pygame.Surface(size)
    mask.fill(theme.INK)
    pygame.draw.circle(mask, key, center, radius)
    mask.set_colorkey(key)
    canvas.surface.blit(mask, (0, 0))
    # Um anel suavizado cobre o serrilhado da borda.
    pygame.draw.aacircle(canvas.surface, theme.INK, center, radius + 1, 4)


_logo_cache: dict[int, pygame.Surface] = {}


def _pygame_logo(width: int) -> pygame.Surface:
    if width not in _logo_cache:
        logo = pygame.image.load(RESOURCES / "pygamePowered.png").convert_alpha()
        size = width, round(width * logo.get_height() / logo.get_width())
        _logo_cache.clear()
        _logo_cache[width] = pygame.transform.smoothscale(logo, size)
    return _logo_cache[width]
