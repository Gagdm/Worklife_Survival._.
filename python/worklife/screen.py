"""Janela e apresentação dos quadros, em ritmo constante.

`Window.flip` não espera a tela, e a sincronia da placa de vídeo sozinha também não
basta: em tela cheia o macOS aceita um quadro a cada 8 ms e alterna quadros curtos e
longos. Aqui o jogo entrega um quadro a cada 1/60 s, e a tela o mostra em sincronia.
Se a entrega cai bem na virada da tela, `Phase` percebe e muda a hora dela.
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
        self.quality = 1.0
        self.upload = 0.003  # segundos para enviar um quadro à placa de vídeo
        self._due = time.perf_counter()
        self._phase = Phase()
        self._texture: video.Texture | None = None
        self.surface = pygame.Surface(size, depth=32)
        self.refresh()

    def refresh(self) -> pygame.Surface:
        """Superfície do tamanho da janela, em pixels. Muda quando a janela muda.

        Com `quality` menor que 1 ela tem menos pixels, e a placa de vídeo amplia.
        """
        size = tuple(round(side * self.quality) for side in self._renderer.get_viewport().size)
        if min(size) > 0 and (self._texture is None or size != self.surface.get_size()):
            self.surface = pygame.Surface(size, depth=32)
            self._texture = video.Texture(self._renderer, size, depth=32, streaming=True)
        return self.surface

    def present(self) -> None:
        before = time.perf_counter()
        self._texture.update(self.surface)
        self.upload += (time.perf_counter() - before - self.upload) * 0.2
        self._texture.draw()
        self._wait_turn()
        before = time.perf_counter()
        self._renderer.present()
        after = time.perf_counter()
        if self._phase.is_uneven(after - before):
            self._due = after + Phase.MARGIN

    def _wait_turn(self) -> None:
        """Espera a hora deste quadro. Quem se atrasa sai na hora e recomeça a contagem.

        `sleep` deixa o Python livre para a música, o que `present` não faz enquanto
        espera a tela. Ele pode passar um pouco do ponto, por isso o final é contado.
        """
        self._due = max(self._due + 1 / FRAME_RATE, time.perf_counter())
        left = self._due - time.perf_counter()
        if left > 0.002:
            time.sleep(left - 0.002)
        while time.perf_counter() < self._due:
            time.sleep(0)


class Phase:
    """Percebe quando os quadros são entregues bem na virada da tela.

    Ali uns pegam a virada e outros esperam a próxima: a tela mostra quadros curtos e
    longos, mesmo com a entrega regular. O sinal é a espera de `present`, que alterna.
    """

    MARGIN = 0.005  # leva a entrega para longe da virada
    CHANGE = 0.0004

    def __init__(self) -> None:
        self._last = 0.0
        self._changes = 0.0

    def is_uneven(self, wait: float) -> bool:
        """Um quadro lento muda a espera uma vez só. Aqui valem as mudanças repetidas."""
        changed = abs(wait - self._last) > self.CHANGE
        self._last = wait
        self._changes = max(0.0, self._changes + (1 if changed else -0.25))
        if self._changes < 3:
            return False
        self._changes = 0.0
        return True


class Quality:
    """Ajusta a resolução ao que o computador aguenta a 60 quadros por segundo.

    Em um notebook na bateria o processador cai quase pela metade. Um desenho um
    pouco menos nítido em movimento incomoda muito menos do que um jogo travado.
    """

    WINDOW = 90
    LOWEST = 0.55
    BUDGET = 0.95 / FRAME_RATE

    def __init__(self) -> None:
        self._costs: list[float] = []
        self._moment: tuple = ()
        self._part = 0
        self._known: dict[tuple, float] = {}  # custo de cada trecho em cada resolução
        self._heaviest = 0.0  # maior custo já visto, em resolução cheia

    def step(self, cost: float, current: float, moment: tuple = ()) -> float:
        """Resolução ideal. `cost` é o trabalho do quadro, sem a espera pela tela.

        `moment` diz qual cena está na tela. Só o mesmo trecho da mesma cena mostra se
        o computador ficou mais rápido, já que uma cena leve não prova nada.
        """
        if moment != self._moment:
            self._moment, self._part = moment, 0
            self._costs.clear()
        self._costs.append(cost)
        if len(self._costs) < self.WINDOW:
            return current
        late = sorted(self._costs)[int(self.WINDOW * 0.7)]
        self._costs.clear()
        self._part += 1
        faster = False
        if moment and self._part <= 3:
            faster = self._learn((*moment, self._part, current), late)
            self._heaviest = max(self._heaviest, late / current**2)
        if late > self.BUDGET:
            return self.fitting(late, current)
        if faster:
            return max(current, min(1.0, (self.BUDGET * 0.85 / self._heaviest) ** 0.5))
        return current

    def learn_heaviest(self, cost: float, current: float) -> None:
        """Guarda o custo da cena mais pesada, medido antes de o jogo começar."""
        self._heaviest = cost / current**2

    def _learn(self, part: tuple, cost: float) -> bool:
        """Compara com a última vez neste trecho. Diz se há bem mais folga do que antes.

        Só vale na mesma resolução: o custo não cai na mesma proporção dos pixels.
        """
        ratio = cost / self._known.setdefault(part, cost)
        if 0.75 < ratio < 1.33:
            return False
        self._known = {key: value * ratio for key, value in self._known.items()}
        self._heaviest *= ratio
        return ratio < 1

    def fitting(self, cost: float, current: float) -> float:
        if cost <= self.BUDGET:
            return current
        return max(self.LOWEST, current * max(0.7, (self.BUDGET * 0.85 / cost) ** 0.5))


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
