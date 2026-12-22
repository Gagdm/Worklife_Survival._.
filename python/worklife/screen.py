"""Janela e apresentação dos quadros, no ritmo da tela.

`Window.flip` não espera a tela: o laço marcava o tempo sozinho e alguns quadros
ficavam um ciclo a mais, o que aparecia como tremor na caminhada. Aqui o jogo
desenha em uma superfície comum e a placa de vídeo a mostra em sincronia.
"""

from __future__ import annotations

import os
import time

import pygame
from pygame._sdl2 import video

FRAME_RATE = 60


class Screen:
    def __init__(self, title: str, size: tuple[int, int]) -> None:
        # Sem allow_high_dpi, o macOS desenha metade dos pixels e amplia a
        # imagem, o que deixa tudo serrilhado em telas Retina.
        self.window = pygame.Window(title, size, resizable=True, allow_high_dpi=True)
        os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "1")  # amplia com suavidade
        self._renderer = video.Renderer(self.window, vsync=True)
        self._clock = pygame.time.Clock()
        self.quality = 1.0
        self.upload = 0.003  # segundos para enviar um quadro à placa de vídeo
        self._wait = self._frame = self._shown = 0.0
        self._texture: video.Texture | None = None
        self.surface = pygame.Surface(size, depth=32)
        self.refresh()
        self.measure()
        self._frame, self._shown = self._pace, time.perf_counter()

    def refresh(self) -> pygame.Surface:
        """Superfície do tamanho da janela, em pixels. Muda quando a janela muda.

        Com `quality` menor que 1 ela tem menos pixels, e a placa de vídeo amplia.
        """
        size = tuple(round(side * self.quality) for side in self._renderer.get_viewport().size)
        if min(size) > 0 and (self._texture is None or size != self.surface.get_size()):
            self.surface = pygame.Surface(size, depth=32)
            self._texture = video.Texture(self._renderer, size, depth=32, streaming=True)
        return self.surface

    def measure(self) -> None:
        """Mede a tela e decide quantas atualizações dela cada quadro ocupa.

        São duas em 120 Hz e uma em 60 Hz. A taxa que o sistema informa não serve:
        com o Modo Pouca Energia o Mac cai para 60 Hz e continua informando 120.
        """
        waits = []
        for _ in range(9):
            before = time.perf_counter()
            if self._texture:
                self._texture.draw()
            self._renderer.present()
            waits.append(time.perf_counter() - before)
        # As primeiras não esperam: só enchem a fila. O limite cobre o driver sem sincronia.
        self._beat = max(1 / 250, sorted(waits[4:])[2])
        self._cycles = max(1, round(1 / self._beat / FRAME_RATE)) if self._beat > 1 / 240 else 1
        self._pace = self._cycles * self._beat

    def present(self) -> None:
        before = time.perf_counter()
        self._texture.update(self.surface)
        self.upload += (time.perf_counter() - before - self.upload) * 0.2
        for _ in range(self._cycles):
            before = time.perf_counter()
            self._texture.draw()
            self._renderer.present()
        now = time.perf_counter()
        # A última espera é um ciclo da tela. Se ela mudou de ritmo, mede de novo.
        self._wait += (now - before - self._wait) * 0.2
        self._frame += (now - self._shown - self._frame) * 0.1
        self._shown = now
        slower = self._cycles > 1 and self._wait > self._beat * 1.5
        faster = self._beat > 1 / 240 and self._frame < self._pace * 0.75
        if slower or faster:
            self.measure()
            self._wait, self._frame = 0.0, self._pace
        # Com a janela escondida a tela não segura o laço; o relógio segura.
        self._clock.tick(FRAME_RATE * 1.6)


class Quality:
    """Diminui a resolução quando o computador não dá conta de 60 quadros por segundo.

    Em um notebook na bateria o processador cai quase pela metade. Um desenho um
    pouco menos nítido em movimento incomoda muito menos do que um jogo travado.
    """

    WINDOW = 90
    LOWEST = 0.55

    def __init__(self) -> None:
        self._costs: list[float] = []

    def step(self, cost: float, current: float) -> float:
        """`cost` é o tempo de trabalho do quadro, sem contar a espera pela tela."""
        self._costs.append(cost)
        if len(self._costs) < self.WINDOW:
            return current
        late = sorted(self._costs)[int(self.WINDOW * 0.7)]
        self._costs.clear()
        return self.fitting(late, current)

    def fitting(self, cost: float, current: float) -> float:
        budget = 0.95 / FRAME_RATE
        if cost <= budget:
            return current
        return max(self.LOWEST, current * max(0.7, (budget * 0.85 / cost) ** 0.5))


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
