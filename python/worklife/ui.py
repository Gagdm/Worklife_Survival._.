"""Componentes de interface: botões, balões, placas e ícones.

Tudo parte da mesma receita, tirada da adinha: traço escuro como o dos óculos,
papel creme como o brilho da maçã e o talo com a folhinha. Os botões são teclas que
afundam ao toque, ideia que vem dos botões da primeira versão.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

import pygame

from worklife import theme
from worklife.canvas import Canvas
from worklife.fruit import apple, around, sprout, still_apple
from worklife.motion import ease_out, progress


def icon(canvas: Canvas, name: str, x: float, y: float, size: float, color: tuple) -> None:
    """Ícones cheios e arredondados, centralizados em (x, y)."""
    h = size / 2
    if name == "pause":
        for side in (-1, 1):
            bar = pygame.FRect(x + side * h * 0.48 - h * 0.24, y - h * 0.75, h * 0.48, h * 1.5)
            canvas.rounded(bar, h * 0.18, color)
    elif name == "play":
        canvas.polygon(around(x, y, [(-0.55, -0.8), (0.85, 0), (-0.55, 0.8)], h), color)
    elif name == "restart":
        # Três quartos de volta, com a ponta da seta no fim do arco.
        arc = [math.radians(-40 + step * 15) for step in range(19)]
        outer = [(math.cos(a) * 0.86, math.sin(a) * 0.86) for a in arc]
        inner = [(math.cos(a) * 0.48, math.sin(a) * 0.48) for a in reversed(arc)]
        canvas.polygon(around(x, y + h * 0.06, outer + inner, h), color)
        canvas.polygon(
            around(x, y + h * 0.06, [(0.1, -0.62), (0.94, -1.02), (0.98, -0.1)], h), color
        )
    elif name == "home":
        roof = [(0, -0.92), (1.02, 0.02), (0.82, 0.24), (0, -0.52), (-0.82, 0.24), (-1.02, 0.02)]
        canvas.polygon(around(x, y, roof, h), color)
        # A casa, com o vão da porta.
        house = [(0, -0.32), (0.66, 0.28), (0.66, 0.86), (0.2, 0.86), (0.2, 0.34)]
        mirrored = [(-across, down) for across, down in reversed(house[1:])]
        canvas.polygon(around(x, y, house + mirrored, h), color)
    elif name == "settings":
        # Engrenagem de oito dentes: um anel com barras em volta.
        tooth = [(0.5, -0.2), (0.98, -0.15), (0.98, 0.15), (0.5, 0.2)]
        for step in range(8):
            canvas.polygon(around(x, y, tooth, h, step * 45), color)
        turn = [math.tau * step / 40 for step in range(41)]
        outer = [(math.cos(a) * 0.76, math.sin(a) * 0.76) for a in turn]
        inner = [(math.cos(a) * 0.34, math.sin(a) * 0.34) for a in reversed(turn)]
        canvas.polygon(around(x, y, outer + inner, h), color)
    elif name == "people":
        for side, scale in ((-1, 0.8), (1, 0.8), (0, 1)):
            cx, top = x + side * h * 0.62, y - h * (0.42 if side else 0.5)
            line = 0 if side else h * 0.12
            for grow, tone in ((line, theme.AMBER), (0, color)):
                if line or not grow:
                    _person(canvas, cx, top, h * scale, tone, grow)
    elif name == "close":
        stroke = [(-0.85, -0.17), (0.85, -0.17), (0.85, 0.17), (-0.85, 0.17)]
        for turn in (45, -45):
            canvas.polygon(around(x, y, stroke, h, turn), color)
    elif name in {"sound", "muted"}:
        speaker = [(-0.95, -0.3), (-0.55, -0.3), (-0.05, -0.78), (-0.05, 0.78), (-0.55, 0.3)]
        canvas.polygon(around(x, y, [*speaker, (-0.95, 0.3)], h), color)
        if name == "sound":
            for reach, half in ((0.3, 0.3), (0.66, 0.6)):
                bar = pygame.FRect(x + reach * h - h * 0.1, y - half * h, h * 0.2, half * 2 * h)
                canvas.rounded(bar, h * 0.1, color)
        else:
            stroke = [(-0.4, -0.1), (0.4, -0.1), (0.4, 0.1), (-0.4, 0.1)]
            for turn in (45, -45):
                canvas.polygon(around(x + h * 0.55, y, stroke, h, turn), color)


def _person(canvas: Canvas, x: float, y: float, h: float, color: tuple, grow: float) -> None:
    """Cabeça e ombros. `grow` engorda a forma, para servir de contorno."""
    canvas.circle(x, y, h * 0.3 + grow, color)
    top, half = y + h * 0.38 - grow, h * 0.5 + grow
    body = [(x + half * math.cos(a), top + half - half * math.sin(a)) for a in _HALF_TURN]
    bottom = y + h * 1.12 + grow
    canvas.polygon([*body, (x - half, bottom), (x + half, bottom)], color)


_HALF_TURN = [math.pi * step / 20 for step in range(21)]


def plate(
    canvas: Canvas, rect: pygame.FRect, radius: float, color: tuple, lip: float, sink: float = 0
) -> pygame.FRect:
    """Peça com contorno e borda grossa embaixo. Devolve a área da frente."""
    line = theme.OUTLINE
    canvas.rounded(pygame.FRect(rect.x, rect.y + sink, rect.w, rect.h - sink), radius, theme.INK)
    inside = pygame.FRect(
        rect.x + line, rect.y + line + sink, rect.w - line * 2, rect.h - line * 2 - sink
    )
    canvas.rounded(inside, radius - line, theme.mix(color, theme.INK, 0.34))
    face = pygame.FRect(inside.x, inside.y, inside.w, inside.h - lip + sink)
    canvas.rounded(face, radius - line, color)
    return face


def _shine(canvas: Canvas, face: pygame.FRect, color: tuple) -> None:
    """O brilho da maçã, no mesmo canto em todos os botões."""
    light = theme.mix(color, theme.WHITE, 0.55)
    y = face.y + 6
    canvas.rounded(pygame.FRect(face.x + 24, y, 20, 5), 2.5, light)
    canvas.rounded(pygame.FRect(face.x + 13, y + 1, 7, 5), 2.5, light)


@dataclass
class Button:
    """Tecla com estados de foco, passagem do mouse e pressionado."""

    rect: pygame.FRect
    action: Callable[[], None]
    label: str = ""
    style: str = "filled"
    color: tuple = theme.GREEN
    badge: str = ""
    icon: str = ""
    size: float = theme.HEADLINE

    def width(self, canvas: Canvas) -> float:
        """Largura natural do botão com texto."""
        return canvas.text_size(self.label, self.size, "display")[0] + 68 + 34 * bool(self.icon)

    def draw(self, canvas: Canvas, hovered: bool, pressed: bool, focused: bool) -> None:
        rect = self.rect
        radius = min(24, rect.height * 0.34)
        if focused:
            canvas.rounded(rect.inflate(14, 14), radius + 7, theme.WHITE)
        active = hovered or focused
        color = theme.mix(self.color, theme.WHITE, 0.14 if active and not pressed else 0)
        sink = theme.LIP - 2 if pressed else 0
        size = min(30, rect.height * 0.5)
        sprout(canvas, rect.right - radius - size * 0.62, rect.y + sink + 3, size, -14 * active)
        face = plate(canvas, rect, radius, color, theme.LIP, sink)
        _shine(canvas, face, color)
        # Texto claro só onde o fundo é escuro o bastante para ler bem.
        ink = theme.WHITE if sum(self.color) < 420 else theme.INK
        getattr(self, f"_draw_{self.style}")(canvas, face, ink)

    def _title(self, canvas: Canvas, x: float, y: float, ink: tuple) -> None:
        height = canvas.text_size(self.label, self.size, "display")[1]
        canvas.text(self.label, x, y - height / 2, self.size, ink, "display", "center")

    def _draw_filled(self, canvas: Canvas, face: pygame.FRect, ink: tuple) -> None:
        shift = 17 if self.icon else 0
        self._title(canvas, face.centerx - shift, face.centery, ink)
        if self.icon:
            icon(canvas, self.icon, face.right - 34, face.centery, self.size * 0.86, ink)

    def _draw_option(self, canvas: Canvas, face: pygame.FRect, ink: tuple) -> None:
        x = face.x + 46
        canvas.circle(x, face.centery, 25, theme.INK)
        canvas.circle(x, face.centery, 25 - theme.OUTLINE, theme.RED)
        height = canvas.text_size(self.badge, 24, "display")[1]
        canvas.text(self.badge, x, face.centery - height / 2, 24, theme.WHITE, "display", "center")
        width = face.width - 104
        height = canvas.paragraph(self.label, 0, 0, width, theme.BODY, weight="bold", draw=False)
        canvas.paragraph(
            self.label,
            face.x + 84,
            face.centery - height / 2,
            width,
            theme.BODY,
            ink,
            "bold",
        )

    def _draw_square(self, canvas: Canvas, face: pygame.FRect, ink: tuple) -> None:
        icon(canvas, self.icon, face.centerx, face.centery + 1, face.height * 0.56, ink)

    def _draw_tile(self, canvas: Canvas, face: pygame.FRect, ink: tuple) -> None:
        icon(canvas, self.icon, face.centerx, face.y + face.height * 0.42, 56, ink)
        self._title(canvas, face.centerx, face.bottom - 32, ink)


class ButtonGroup:
    """Entrada de mouse, toque e teclado para os botões de uma tela."""

    def __init__(self) -> None:
        self.buttons: list[Button] = []
        self.pointer = (-1.0, -1.0)
        self.pressed: int | None = None
        self.focus: int | None = None

    def is_hovered(self, index: int) -> bool:
        return self.buttons[index].rect.collidepoint(self.pointer)

    def is_pressed(self, index: int) -> bool:
        return self.pressed == index and self.is_hovered(index)

    def draw(self, canvas: Canvas) -> None:
        for index, button in enumerate(self.buttons):
            button.draw(canvas, self.is_hovered(index), self.is_pressed(index), self.focus == index)

    def _hit(self) -> int | None:
        return next((i for i in range(len(self.buttons)) if self.is_hovered(i)), None)

    def handle(self, event: pygame.Event) -> bool:
        """Devolve True quando o evento foi usado por algum botão."""
        if event.type == pygame.MOUSEMOTION:
            self.pointer = event.pos
            self.focus = None
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.pointer = event.pos
            self.pressed = self._hit()
            return self.pressed is not None
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.pointer = event.pos
            pressed, self.pressed = self.pressed, None
            # Soltar fora do botão cancela a ação.
            if pressed is not None and pressed == self._hit():
                self.buttons[pressed].action()
                return True
        elif event.type == pygame.KEYDOWN and self.buttons:
            return self._handle_key(event.key)
        return False

    def _handle_key(self, key: int) -> bool:
        count = len(self.buttons)
        if key in (pygame.K_TAB, pygame.K_DOWN, pygame.K_RIGHT):
            self.focus = 0 if self.focus is None else (self.focus + 1) % count
        elif key in (pygame.K_UP, pygame.K_LEFT):
            self.focus = count - 1 if self.focus is None else (self.focus - 1) % count
        elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            if self.focus is None and count > 1:
                self.focus = 0
            else:
                self.buttons[self.focus or 0].action()
        else:
            for button in self.buttons:
                if button.badge and key == ord(button.badge.lower()):
                    button.action()
                    return True
            return False
        return True


# --------------------------------------------------------------------------- balão


def blob(rect: pygame.FRect, grow: float = 0) -> list:
    """Contorno recortado à mão: um retângulo macio, um pouco irregular."""
    points = []
    a, b = rect.width / 2 + grow, rect.height / 2 + grow
    corner = 2 / 6.5
    for step in range(96):
        angle = math.tau * step / 96
        cos, sin = math.cos(angle), math.sin(angle)
        wobble = 1 + 0.008 * math.sin(3 * angle + 1.1) + 0.006 * math.sin(5 * angle)
        x = math.copysign(abs(cos) ** corner, cos) * a
        y = math.copysign(abs(sin) ** (corner * 1.15), sin) * b
        points.append((rect.centerx + x * wobble, rect.centery + y * wobble))
    return points


def _tail(base: tuple, tip: tuple, half: float, side: str) -> list:
    """Rabicho curvo, como nos quadrinhos, da borda do balão até quem fala."""
    across = (0, half) if side == "left" else (half, 0)
    bend = (tip[0] - base[0]) * 0.35, (tip[1] - base[1]) * 0.75
    if side == "left":
        bend = (tip[0] - base[0]) * 0.6, (tip[1] - base[1]) * 0.15
    middle = base[0] + bend[0], base[1] + bend[1]
    start = base[0] - across[0], base[1] - across[1]
    end = base[0] + across[0], base[1] + across[1]

    def curve(a: tuple, b: tuple) -> list:
        return [
            tuple((1 - t) ** 2 * a[i] + 2 * t * (1 - t) * middle[i] + t * t * b[i] for i in (0, 1))
            for t in (step / 10 for step in range(11))
        ]

    return curve(start, tip) + curve(tip, end)


def balloon(canvas: Canvas, rect: pygame.FRect, tip: tuple, side: str = "left") -> None:
    """Balão de fala. `side` é a borda de onde sai o rabicho: left ou bottom."""
    line = theme.OUTLINE
    if side == "left":
        base = rect.x + 16, min(max(tip[1] + 8, rect.y + 40), rect.bottom - 40)
        reach = tip[0] - line * 2.2, tip[1]
    else:
        base = min(max(tip[0] + 26, rect.x + 60), rect.right - 60), rect.bottom - 14
        reach = tip[0], tip[1] + line * 2.2
    canvas.polygon(blob(rect, line), theme.INK)
    canvas.polygon(_tail(base, reach, 17 + line, side), theme.INK)
    canvas.polygon(blob(rect), theme.PAPER)
    canvas.polygon(_tail(base, tip, 17, side), theme.PAPER)


SLOT = 46  # espaço de cada maçã no placar


def scoreboard(
    canvas: Canvas, x: float, y: float, results: list[bool], total: int, time: float
) -> None:
    """Uma maçã por mês. `time` conta os segundos desde a última resposta."""
    rect = pygame.FRect(x, y, SLOT * total + 28, theme.BUTTON_HEIGHT)
    plate(canvas, rect, 20, theme.PAPER, 5)
    for index in range(total):
        center = rect.x + 14 + SLOT * (index + 0.5)
        result = results[index] if index < len(results) else None
        size, squash, middle = 31, 1.0, rect.y + 34
        if index == len(results) - 1 and time < 1.4:
            # A maçã pula, muda de cor no alto e cai de volta.
            jump = progress(time, 0.45, 0.45)
            if jump < 0.5:
                result = None
            middle -= 20 * math.sin(jump * math.pi)
            landing = progress(time, 0.9, 0.5)
            if 0 < landing < 1:
                squash = 1 - 0.3 * math.cos(landing * 9) * (1 - ease_out(landing))
            size *= 1 + 0.25 * math.sin(jump * math.pi)
            apple(canvas, center, middle, size, result, squash)
        else:
            still_apple(canvas, center, middle, size, result)


def calendar(
    canvas: Canvas, center: float, y: float, month: str, topic: str, accent: tuple
) -> None:
    """Folhinha de parede com o mês e o assunto do capítulo."""
    small, large = 16, 25
    width = max(
        canvas.text_size(month, small, "bold")[0], canvas.text_size(topic, large, "display")[0]
    )
    rect = pygame.FRect(canvas.snap(center - width / 2 - 24), y, width + 48, 84)
    plate(canvas, rect, 14, theme.PAPER, 5)
    line = theme.OUTLINE
    strip = pygame.FRect(rect.x + line, rect.y + line, rect.w - line * 2, 27)
    canvas.rounded(strip, 14 - line, accent)
    canvas.rect(pygame.FRect(strip.x, strip.y + 12, strip.w, 16), accent)
    canvas.text(month, rect.centerx, rect.y + 5.5, small, theme.WHITE, "bold", "center")
    canvas.text(topic, rect.centerx, rect.y + 37, large, theme.INK, "display", "center")
    for ring in (rect.x + 22, rect.right - 22):
        canvas.rounded(pygame.FRect(ring - 4, rect.y - 8, 8, 19), 4, theme.INK)
        canvas.rounded(pygame.FRect(ring - 1.5, rect.y - 5.5, 3, 11), 1.5, theme.PAPER)
