"""Componentes de interface: cartões, botões, balões e ícones."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import pygame

from worklife import theme
from worklife.canvas import Canvas


def icon(canvas: Canvas, name: str, x: float, y: float, size: float, color: tuple) -> None:
    """Ícones simples, centralizados em (x, y)."""
    h = size / 2
    if name == "pause":
        for side in (-1, 1):
            bar = pygame.FRect(x + side * h * 0.45 - h * 0.18, y - h * 0.7, h * 0.36, h * 1.4)
            canvas.rounded(bar, h * 0.12, color)
    elif name == "play":
        canvas.polygon(
            [(x - h * 0.5, y - h * 0.75), (x + h * 0.8, y), (x - h * 0.5, y + h * 0.75)], color
        )
    elif name == "restart":
        surface = pygame.Surface((400, 400), pygame.SRCALPHA)
        surface.fill((*color, 0))
        pygame.draw.circle(surface, color, (200, 210), 140, 44, True, True, True, False)
        pygame.draw.circle(surface, color, (200, 210), 140, 44, False, False, False, True)
        pygame.draw.polygon(surface, color, [(200, 0), (200, 184), (92, 92)])
        surface = pygame.transform.flip(surface, True, False)
        image = pygame.transform.smoothscale(surface, (canvas.px(size), canvas.px(size)))
        canvas.surface.blit(image, (canvas.px(x - h), canvas.px(y - h)))
    elif name in {"sound", "muted"}:
        points = [
            (-0.9, -0.28),
            (-0.5, -0.28),
            (-0.05, -0.7),
            (-0.05, 0.7),
            (-0.5, 0.28),
            (-0.9, 0.28),
        ]
        canvas.polygon([(x + px * h, y + py * h) for px, py in points], color)
        if name == "sound":
            for reach, half in ((0.3, 0.28), (0.62, 0.55)):
                bar = pygame.FRect(x + reach * h - h * 0.07, y - half * h, h * 0.15, half * 2 * h)
                canvas.rounded(bar, h * 0.07, color)
        else:
            w = 0.09
            for flip in (1, -1):
                cross = [
                    (0.2 - w, -0.32 + w),
                    (0.2 + w, -0.32 - w),
                    (0.84 + w, 0.32 - w),
                    (0.84 - w, 0.32 + w),
                ]
                canvas.polygon([(x + px * h, y + py * h * flip) for px, py in cross], color)


@dataclass
class Button:
    """Área clicável com estados de foco, passagem do mouse e pressionado."""

    rect: pygame.FRect
    action: Callable[[], None]
    label: str = ""
    style: str = "filled"
    accent: tuple = theme.INK
    badge: str = ""
    icon: str = ""

    def draw(
        self, canvas: Canvas, hovered: bool, pressed: bool, focused: bool, alpha: float = 1
    ) -> None:
        rect = self.rect.copy()
        if pressed:
            rect.inflate_ip(-rect.width * 0.02, -rect.height * 0.05)
        if focused:
            canvas.rounded(rect.inflate(8, 8), theme.RADIUS_CONTROL + 4, self.accent, 0.45 * alpha)
        getattr(self, f"_draw_{self.style}")(canvas, rect, hovered or focused, pressed, alpha)

    def _draw_filled(self, canvas, rect, hovered, pressed, alpha) -> None:
        shade = 0.22 if pressed else 0.12 if hovered else 0
        color = theme.mix(self.accent, theme.INK, shade)
        canvas.rounded(rect, rect.height / 2, color, alpha)
        top = rect.centery - theme.HEADLINE * 0.72
        canvas.text(
            self.label, rect.centerx, top, theme.HEADLINE, theme.WHITE, "bold", "center", alpha
        )

    def _draw_option(self, canvas, rect, hovered, pressed, alpha) -> None:
        strength = 0.24 if pressed else 0.16 if hovered else 0.08
        canvas.rounded(
            rect, theme.RADIUS_CONTROL, theme.mix(theme.WHITE, self.accent, strength), alpha
        )
        x = rect.x + 36
        canvas.circle(x, rect.centery, 17, self.accent, alpha)
        canvas.text(self.badge, x, rect.centery - 12, 17, theme.WHITE, "black", "center", alpha)
        width = rect.width - 92
        height = canvas.paragraph(self.label, 0, 0, width, theme.BODY, weight="bold", draw=False)
        canvas.paragraph(
            self.label,
            rect.x + 68,
            rect.centery - height / 2,
            width,
            theme.BODY,
            weight="bold",
            alpha=alpha,
        )

    def _draw_round(self, canvas, rect, hovered, pressed, alpha) -> None:
        canvas.shadow(rect, rect.height / 2, 8, 45)
        color = theme.mix(theme.WHITE, theme.INK, 0.12 if pressed or hovered else 0)
        canvas.rounded(rect, rect.height / 2, color, alpha)
        icon(canvas, self.icon, rect.centerx, rect.centery, 26, theme.INK)

    def _draw_tile(self, canvas, rect, hovered, pressed, alpha) -> None:
        strength = 0.14 if pressed else 0.09 if hovered else 0.05
        canvas.rounded(rect, 22, theme.mix(theme.WHITE, theme.INK, strength), alpha)
        icon(canvas, self.icon, rect.centerx, rect.y + rect.height * 0.4, 46, theme.INK)
        canvas.text(
            self.label,
            rect.centerx,
            rect.bottom - 48,
            theme.HEADLINE,
            theme.INK,
            "bold",
            "center",
            alpha,
        )

    def _draw_hidden(self, canvas, rect, hovered, pressed, alpha) -> None:
        """A cena desenha o botão por conta própria."""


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

    def draw(self, canvas: Canvas, alpha: float = 1) -> None:
        for index, button in enumerate(self.buttons):
            button.draw(
                canvas, self.is_hovered(index), self.is_pressed(index), self.focus == index, alpha
            )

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


def card(canvas: Canvas, rect: pygame.FRect) -> None:
    canvas.shadow(rect, theme.RADIUS_CARD)
    canvas.rounded(rect, theme.RADIUS_CARD, theme.WHITE)


def balloon(canvas: Canvas, rect: pygame.FRect, tip: tuple[float, float]) -> None:
    """Balão de fala: um cartão com a ponta virada para quem fala, à esquerda."""
    card(canvas, rect)
    base = rect.bottom - 58
    canvas.polygon([(rect.x + 3, base - 22), (rect.x + 3, base + 22), tip], theme.WHITE)
