"""Menu de pausa: Voltar, Reiniciar e Mudo."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from worklife import theme
from worklife.canvas import Canvas
from worklife.ui import Button, ButtonGroup, card

if TYPE_CHECKING:
    from worklife.app import Game

TILE = 168
GAP = 20


class PauseMenu:
    def __init__(self, game: Game) -> None:
        self.game = game
        self.ui = game.story.ui
        blank = pygame.FRect(0, 0, 1, 1)
        self.controls = ButtonGroup()
        self.controls.buttons = [
            Button(blank.copy(), game.toggle_pause, self.ui["back"], "tile", icon="play"),
            Button(blank.copy(), game.restart, self.ui["restart"], "tile", icon="restart"),
            Button(blank.copy(), game.toggle_mute, "", "tile"),
        ]

    def draw(self, canvas: Canvas) -> None:
        canvas.fill((0, 0, 0), 0.45)
        width = TILE * 3 + GAP * 2 + 72
        rect = pygame.FRect(0, 0, width, TILE + 148)
        rect.center = canvas.width / 2, canvas.height / 2
        card(canvas, rect)
        canvas.text(self.ui["menu"], rect.centerx, rect.y + 28, 32, theme.INK, "black", "center")

        muted = self.game.audio.muted
        sound = self.controls.buttons[2]
        sound.label = self.ui["unmute" if muted else "mute"]
        sound.icon = "sound" if muted else "muted"
        for index, button in enumerate(self.controls.buttons):
            button.rect = pygame.FRect(rect.x + 36 + index * (TILE + GAP), rect.y + 98, TILE, TILE)
        self.controls.draw(canvas)
