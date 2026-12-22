"""Janela e apresentação dos quadros, no ritmo da tela.

`Window.flip` não espera a tela: o laço marcava o tempo sozinho e alguns quadros
ficavam um ciclo a mais, o que aparecia como tremor na caminhada. Aqui o jogo
desenha em uma superfície comum e a placa de vídeo a mostra em sincronia.
"""

from __future__ import annotations

import time

import pygame
from pygame._sdl2 import video

FRAME_RATE = 60


class Screen:
    def __init__(self, title: str, size: tuple[int, int]) -> None:
        # Sem allow_high_dpi, o macOS desenha metade dos pixels e amplia a
        # imagem, o que deixa tudo serrilhado em telas Retina.
        self.window = pygame.Window(title, size, resizable=True, allow_high_dpi=True)
        self._renderer = video.Renderer(self.window, vsync=True)
        self._clock = pygame.time.Clock()
        self.measure()
        self._texture: video.Texture | None = None
        self.surface = pygame.Surface(size, depth=32)
        self.refresh()

    def refresh(self) -> pygame.Surface:
        """Superfície do tamanho da janela, em pixels. Muda quando a janela muda."""
        size = self._renderer.get_viewport().size
        if min(size) > 0 and (self._texture is None or size != self.surface.get_size()):
            self.surface = pygame.Surface(size, depth=32)
            self._texture = video.Texture(self._renderer, size, depth=32, streaming=True)
        return self.surface

    def measure(self) -> None:
        """Quantas atualizações da tela cada quadro ocupa: duas em 120 Hz, uma em 60 Hz.

        Vale de novo quando a janela vai para outra tela.
        """
        rates = pygame.display.get_desktop_refresh_rates()
        self._cycles = max(1, round(max(rates, default=FRAME_RATE) / FRAME_RATE))
        self._wait = 0.0

    def present(self) -> None:
        self._texture.update(self.surface)
        for _ in range(self._cycles):
            before = time.perf_counter()
            self._texture.draw()
            self._renderer.present()
        self._wait += (time.perf_counter() - before - self._wait) * 0.1
        if self._cycles > 1 and self._wait > 0.7 / FRAME_RATE:
            self._cycles = 1  # esta tela é mais lenta que a outra ligada ao computador
        # Com a janela escondida a tela não segura o laço; o relógio segura.
        self._clock.tick(FRAME_RATE * 1.3)


class Pace:
    """Tempo de cada quadro, sem a oscilação de 1 ou 2 ms do relógio.

    Segue a média dos últimos quadros e devolve aos poucos o que sobrou, então o
    movimento é regular e não atrasa em relação ao som.
    """

    def __init__(self) -> None:
        self._average = 1 / FRAME_RATE
        self._behind = 0.0

    def step(self, elapsed: float) -> float:
        if elapsed > 0.1:  # janela arrastada ou congelada
            self._behind = 0.0
            return 0.05
        self._average += (elapsed - self._average) * 0.1
        delta = max(0.0, self._average + self._behind * 0.1)
        self._behind += elapsed - delta
        return delta
