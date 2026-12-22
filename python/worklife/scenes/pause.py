"""Menu de pausa: Continuar, Reiniciar, Início e som."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from worklife import theme
from worklife.canvas import Canvas
from worklife.ui import Button, ButtonGroup, plate

if TYPE_CHECKING:
    from worklife.app import Game

TILE = 172
GAP = 22


class PauseMenu:
    def __init__(self, game: Game) -> None:
        self.game = game
        self.ui = game.story.ui
        blank = pygame.FRect(0, 0, 1, 1)
        self.controls = ButtonGroup()
        self.controls.buttons = [
            Button(blank.copy(), game.toggle_pause, self.ui["continue"], "tile", icon="play"),
            Button(
                blank.copy(), game.restart, self.ui["restart"], "tile", theme.AMBER, icon="restart"
            ),
            Button(blank.copy(), game.go_home, self.ui["home"], "tile", theme.AMBER, icon="home"),
            Button(blank.copy(), game.toggle_mute, "", "tile", theme.RED),
        ]

    def draw(self, canvas: Canvas) -> None:
        canvas.fill(theme.INK, 0.5)
        count = len(self.controls.buttons)
        width = TILE * count + GAP * (count - 1) + 80
        rect = pygame.FRect(0, 0, width, TILE + 172)
        rect.center = canvas.width / 2, canvas.height / 2
        plate(canvas, rect, 34, theme.PAPER, 10)
        canvas.text(
            self.ui["menu"], rect.centerx, rect.y + 28, 44, align="center", weight="display"
        )

        muted = self.game.audio.muted
        sound = self.controls.buttons[-1]
        sound.label = self.ui["unmute" if muted else "mute"]
        sound.icon = "sound" if muted else "muted"
        for index, button in enumerate(self.controls.buttons):
            button.rect = pygame.FRect(rect.x + 40 + index * (TILE + GAP), rect.y + 112, TILE, TILE)
        self.controls.draw(canvas)
