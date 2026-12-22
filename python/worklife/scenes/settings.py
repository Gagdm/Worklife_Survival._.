"""Configurações da tela inicial: começar, som e créditos."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from worklife import theme
from worklife.canvas import Canvas
from worklife.scenes.pause import GAP, TILE
from worklife.ui import Button, ButtonGroup, plate

if TYPE_CHECKING:
    from worklife.app import Game

NAME = 27
ROW = 41


class SettingsMenu:
    def __init__(self, game: Game) -> None:
        self.game = game
        self.ui = game.story.ui
        self.controls = ButtonGroup()
        self._show(credits=False)

    def _show(self, credits: bool) -> None:
        """Troca entre as opções e os créditos, que ocupam a mesma placa."""
        self.credits = credits

        def button(*options, **details) -> Button:
            return Button(pygame.FRect(0, 0, 1, 1), *options, **details)

        close = button(self.game.toggle_pause, style="square", color=theme.AMBER, icon="close")
        if credits:
            back = button(self._leave_credits, self.ui["back"])
            self.controls.buttons = [back, close]
            return
        self.controls.buttons = [
            button(self.game.start_from_menu, self.ui["start"], "tile", icon="play"),
            button(self.game.toggle_mute, "", "tile", theme.RED),
            button(self._open_credits, self.ui["credits"], "tile", theme.AMBER, icon="people"),
            close,
        ]

    def _open_credits(self) -> None:
        self.game.audio.play("tap")
        self._show(credits=True)

    def _leave_credits(self) -> None:
        self.game.audio.play("tap")
        self._show(credits=False)

    def draw(self, canvas: Canvas) -> None:
        canvas.fill(theme.INK, 0.5)
        rect = pygame.FRect(0, 0, TILE * 3 + GAP * 2 + 80, TILE + 172)
        rect.center = canvas.width / 2, canvas.height / 2
        plate(canvas, rect, 34, theme.PAPER, 10)
        title = self.ui["credits" if self.credits else "settings"]
        canvas.text(title, rect.centerx, rect.y + 28, 44, align="center", weight="display")
        if self.credits:
            self._draw_credits(canvas, rect)
        else:
            self._draw_options(rect)
        side = theme.BUTTON_HEIGHT
        self.controls.buttons[-1].rect = pygame.FRect(rect.right - 44, rect.y - 22, side, side)
        self.controls.draw(canvas)

    def _draw_options(self, rect: pygame.FRect) -> None:
        muted = self.game.audio.muted
        sound = self.controls.buttons[1]
        sound.label = self.ui["unmute" if muted else "mute"]
        sound.icon = "sound" if muted else "muted"
        for index, button in enumerate(self.controls.buttons[:3]):
            button.rect = pygame.FRect(rect.x + 40 + index * (TILE + GAP), rect.y + 112, TILE, TILE)

    def _draw_credits(self, canvas: Canvas, rect: pygame.FRect) -> None:
        for index, name in enumerate(self.game.story.team):
            canvas.text(
                name, rect.centerx, rect.y + 92 + index * ROW, NAME, theme.INK, "bold", "center"
            )
        story = self.game.story
        origin = f"{story.studio['name']} · {story.academy['name']} {story.academy['years']}"
        y = rect.y + 98 + len(story.team) * ROW
        for index, line in enumerate((story.challenge, origin)):
            canvas.text(line, rect.centerx, y + index * 28, 21, theme.SECONDARY, "bold", "center")
        back = self.controls.buttons[0]
        width = back.width(canvas)
        back.rect = pygame.FRect(
            rect.centerx - width / 2, rect.bottom - 36, width, theme.BUTTON_HEIGHT
        )
