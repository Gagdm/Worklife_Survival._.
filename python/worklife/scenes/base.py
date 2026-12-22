"""Comportamento comum a todas as cenas."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from worklife.canvas import Canvas
from worklife.flow import Step
from worklife.ui import ButtonGroup

if TYPE_CHECKING:
    from worklife.app import Game


class Scene:
    # Duração da passagem suave ao entrar na cena. Zero é corte seco, usado
    # quando a cena anterior termina exatamente na mesma imagem.
    fade_in = 0.35
    # O cenário anda. Quem o move é a placa de vídeo, que não arredonda a posição.
    scrolls = False

    def __init__(self, game: Game) -> None:
        self.game = game
        self.story = game.story
        self.time = 0.0
        self.controls = ButtonGroup()
        self._played: set[str] = set()

    def enter(self, step: Step) -> None:
        """Chamado a cada passo do roteiro que pertence a esta cena."""
        self.time = 0.0
        self._played.clear()

    def update(self, delta: float) -> None:
        self.time += delta

    def draw(self, canvas: Canvas) -> None:
        raise NotImplementedError

    def handle(self, event: pygame.Event) -> None:
        if not self.controls.handle(event) and is_tap(event):
            self.skip()

    def skip(self) -> None:
        """Toque fora dos botões: adianta a animação em andamento."""

    def sound_at(self, moment: float, name: str, key: str = "") -> None:
        """Toca um efeito uma única vez quando a cena chega ao momento."""
        key = key or f"{name}{moment}"
        if self.time >= moment and key not in self._played:
            self._played.add(key)
            self.game.audio.play(name)


def is_tap(event: pygame.Event) -> bool:
    if event.type == pygame.MOUSEBUTTONUP:
        return event.button == 1
    return event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE)
