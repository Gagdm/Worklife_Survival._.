"""Fachada do prédio: a caminhada na janela, a tela inicial e a queda.

As três partes acontecem no mesmo cenário, com uma câmera que se move. Por isso
a tela "abre" da janela para o título sem nenhum corte. Título, adinha e botão
ficam no eixo do prédio, e a cidade atrás dele se move em camadas.
"""

from __future__ import annotations

import math

import pygame

from worklife import adinha, theme
from worklife.canvas import WORLD_SIZE, Canvas
from worklife.flow import Step
from worklife.motion import Gait, ease_in, ease_in_out, ease_out, lerp, progress, spring
from worklife.paths import RESOURCES
from worklife.scenery import Camera, draw_city, draw_garden, draw_room, prepare
from worklife.scenes.base import Scene
from worklife.ui import Button

CENTER = 756
WINDOW = pygame.FRect(684.5, 520.5, 144, 160)
LEDGE = (CENTER, 433)  # onde a adinha fica, no palco do letreiro
START = pygame.FRect(CENTER - 158, 468, 316, 112)
ADINHA_HEIGHT = 154
WALK_FROM = WINDOW.x - 92

# Abertura, em segundos.
WALK_START, WALK_END = 0.3, 3.0
OPEN_START, OPEN_END = 3.9, 5.6
JUMP_START, JUMP_END = 4.55, 5.4
WINK_AT = 3.3
TITLE_AT = 5.35
READY_AT = 6.0

# Queda.
SLIP, FALL_END, IRIS_START, FALL_DONE = 0.95, 2.05, 2.5, 3.15


class FacadeScene(Scene):
    fade_in = 0.4

    def __init__(self, game) -> None:
        super().__init__(game)
        self.falling = False
        self.gait = Gait(
            WINDOW.centerx - WALK_FROM,
            WALK_END - WALK_START,
            adinha.CYCLE * ADINHA_HEIGHT,
            WALK_START,
        )

    def enter(self, step: Step) -> None:
        super().enter(step)
        self.falling = step is Step.FALL
        self.controls.buttons = []
        self._lean = 0.0
        if not self.falling:
            self._last_sway = 0.0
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

    def _sway(self, canvas: Canvas) -> float:
        """Vaivém lento da cidade, somado à posição do mouse (paralaxe)."""
        if self.falling:
            return self._last_sway
        calm = ease_in_out(progress(self.time, OPEN_START, OPEN_END - OPEN_START))
        pointer = self.controls.pointer[0]
        aim = (pointer / canvas.width - 0.5) * 60 if pointer >= 0 else 0
        self._lean += (aim - self._lean) * 0.06
        self._last_sway = calm * (26 * math.sin(self.time * 0.35) + self._lean)
        return self._last_sway

    # ------------------------------------------------------------------ janela

    def _draw_window_scene(self, canvas: Canvas, camera: Camera) -> None:
        """A adinha passando atrás do vidro, sem aparecer por inteiro."""
        pane = camera.rect(WINDOW)
        x, y = canvas.px(pane.x), canvas.px(pane.y)
        area = pygame.Rect(x, y, canvas.px(pane.right) - x, canvas.px(pane.bottom) - y)
        canvas.surface.set_clip(area)
        draw_room(canvas, camera)

        height = ADINHA_HEIGHT * camera.zoom
        travelled, phase, stride = self.gait.at(self.time)
        px, py = camera.point(WALK_FROM + travelled, WINDOW.bottom + 46)
        if self.time < WALK_END:
            adinha.draw_walking(canvas, px, py, height, phase, stride)
        elif self.time < JUMP_START:
            crouch = ease_in_out(progress(self.time, JUMP_START - 0.3, 0.3))
            settle = progress(self.time, WALK_END, 0.45)
            bounce = 0.06 * math.cos(settle * 7) * (1 - settle)
            squash = 1 - bounce - 0.12 * crouch
            wink = self.time - WINK_AT
            if adinha.CLOSE <= wink < adinha.CLOSE + 0.38:
                adinha.draw_wink(canvas, px, py, height, wink, squash)
            else:
                # De braço abaixado o olho é o mesmo, então a troca não aparece.
                adinha.draw_wink(canvas, px, py, height, wink, squash, "normal")
        canvas.surface.set_clip(None)

    # ------------------------------------------------------------------ desenho

    def _fall_y(self) -> float:
        return LEDGE[1] + ease_in(progress(self.time, SLIP, FALL_END - SLIP)) * 380

    def draw(self, canvas: Canvas) -> None:
        camera, home = self._camera(canvas), self._title_camera(canvas)
        sway = self._sway(canvas)
        prepare(canvas, home)
        draw_city(canvas, camera, home, self.game.clock, sway)
        if self.falling:
            self._draw_title(canvas, camera, 1 - progress(self.time, SLIP, 0.35))
            draw_garden(canvas, camera, home, sway)
            self._draw_fall(canvas, camera)
            return
        if self.time < OPEN_END:
            self._draw_window_scene(canvas, camera)
        draw_garden(canvas, camera, home, sway)
        self._draw_title(canvas, camera, 1)

        height = ADINHA_HEIGHT * camera.zoom
        if JUMP_START <= self.time < JUMP_END:
            t = progress(self.time, JUMP_START, JUMP_END - JUMP_START)
            y = lerp(WINDOW.bottom + 46, LEDGE[1], t) - 4 * 150 * t * (1 - t)
            stretch = 1.1 - 0.16 * math.sin(t * math.pi)
            adinha.draw(canvas, "happy", *camera.point(CENTER, y), height, stretch)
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
        show = progress(time, TITLE_AT, 0.55)
        if show <= 0 or alpha <= 0:
            return
        middle = camera.point(CENTER, 0)[0]
        # Tamanho fixo: redesenhar as letras a cada quadro do zoom custa caro.
        size = 118 * self._title_camera(canvas).zoom
        top = camera.point(0, 26)[1] - (1 - spring(show)) * 90
        canvas.sign_text(
            self.story.title,
            middle,
            top,
            size,
            theme.PAPER,
            theme.TITLE_INK,
            min(1, show * 2) * alpha,
        )

        drop = spring(progress(time, TITLE_AT + 0.15, 0.6))
        if drop > 0 and alpha > 0.5:
            self._draw_start(canvas, camera, drop)

        logo = _pygame_logo(canvas.px(104))
        logo.set_alpha(round(255 * alpha * show))
        x = canvas.surface.get_width() - logo.get_width() - canvas.px(20)
        canvas.surface.blit(
            logo, (x, canvas.surface.get_height() - logo.get_height() - canvas.px(16))
        )

    def _draw_start(self, canvas: Canvas, camera: Camera, drop: float) -> None:
        """O Start é uma placa pendurada no palco, que desce por duas cordas."""
        rect = camera.rect(START)
        rect.y -= (1 - drop) * rect.height * 0.9
        hook = camera.point(0, 445)[1]
        for side in (-1, 1):
            x = rect.centerx + side * rect.width * 0.24
            canvas.rect(pygame.FRect(x - 2, hook, 4, max(1, rect.y + 6 - hook)), theme.INK)
        if self.falling or self.time < READY_AT:
            still = Button(rect, self._press_start, self.story.ui["start"], size=rect.height * 0.46)
            still.draw(canvas, False, self.falling and self.time < 0.15, False)
            return
        if not self.controls.buttons:
            self.controls.buttons = [Button(rect, self._press_start, self.story.ui["start"])]
        self.controls.buttons[0].rect = rect
        self.controls.buttons[0].size = rect.height * 0.46
        self.controls.draw(canvas)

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
