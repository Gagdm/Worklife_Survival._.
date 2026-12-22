"""Janela, laço principal e troca de cenas."""

from __future__ import annotations

import os
import threading
import time

import pygame

from worklife import theme
from worklife.audio import Audio
from worklife.canvas import BASE_SIZE, Canvas, load_image
from worklife.flow import GameFlow, Step
from worklife.motion import ease_in_out, progress
from worklife.scenes import SCENES, Scene
from worklife.scenes.pause import PauseMenu
from worklife.story import Chapter, load_story
from worklife.ui import Button, ButtonGroup, scoreboard

FRAME_RATE = 60
MENU_Y = 48
SCORE_X = 26 + theme.BUTTON_HEIGHT + 20


class Game:
    def __init__(self, size: tuple[int, int] = BASE_SIZE) -> None:
        self.story = load_story()
        self.flow = GameFlow(len(self.story.chapters))
        self.fullscreen = False
        # Sem allow_high_dpi, o macOS desenha metade dos pixels e amplia a
        # imagem, o que deixa tudo serrilhado em telas Retina.
        self.window = pygame.Window(self.story.title, size, resizable=True, allow_high_dpi=True)
        self.canvas = Canvas(self.window.get_surface())
        self.window.set_icon(load_image("icon"))
        self.audio = Audio()
        self.running = True
        self.clock = 0.0  # tempo contínuo, para nuvens e outros detalhes de fundo
        self.has_seen_opening = False
        self._size = self._prepared = (0, 0)
        self._settled = 0.0

        self.menu: PauseMenu | None = None
        self.menu_button = ButtonGroup()
        self.menu_button.buttons = [
            Button(
                pygame.FRect(26, MENU_Y, theme.BUTTON_HEIGHT, theme.BUTTON_HEIGHT),
                self.toggle_pause,
                style="square",
                color=theme.AMBER,
                icon="pause",
            )
        ]
        self.scene: Scene
        self._previous: pygame.Surface | None = None
        self._fade = 1.0
        self._enter_step()

    @property
    def chapter(self) -> Chapter:
        return self.story.chapters[self.flow.chapter]

    @property
    def results(self) -> list[bool]:
        """Acertos e erros até agora, um por mês respondido."""
        return [
            chapter.options[choice].correct
            for chapter, choice in zip(self.story.chapters, self.flow.choices)
        ]

    # ------------------------------------------------------------------ ações

    def advance(self) -> None:
        self.flow.advance()
        self._enter_step()

    def choose(self, option: int) -> None:
        self.flow.choose(option)
        self._enter_step()

    def restart(self) -> None:
        self.menu = None
        self.flow.restart()
        self._enter_step()

    def toggle_pause(self) -> None:
        self.audio.play("tap")
        self.menu = None if self.menu else PauseMenu(self)

    def toggle_mute(self) -> None:
        self.audio.toggle_mute()
        self.audio.play("tap")

    def _enter_step(self) -> None:
        if self.flow.step is Step.TITLE:
            self.audio.start_music()
        scene_type = SCENES[self.flow.step]
        if not isinstance(getattr(self, "scene", None), scene_type):
            pointer = self.scene.controls.pointer if hasattr(self, "scene") else (-1, -1)
            self.scene = scene_type(self)
            self.scene.controls.pointer = pointer
            self._previous = self.canvas.surface.copy() if self.scene.fade_in else None
            self._fade = 0.0
        self.scene.enter(self.flow.step)

    # ------------------------------------------------------------------ janela

    def _handle_window(self, event: pygame.Event) -> bool:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            self.fullscreen = not self.fullscreen
            if self.fullscreen:
                self.window.set_fullscreen(True)
            else:
                self.window.set_windowed()
        else:
            return False
        return True

    def _refresh_canvas(self) -> None:
        """Acompanha a janela, que pode mudar de tamanho a qualquer momento."""
        surface = self.window.get_surface()
        if surface.get_size() != self.canvas.surface.get_size():
            self._previous = None
        if surface is not self.canvas.surface:
            self.canvas = Canvas(surface)

    def _prepare_backgrounds(self, delta: float) -> None:
        """Prepara todos os cenários em paralelo, quando a janela para de mudar de tamanho."""
        size = self.canvas.surface.get_size()
        self._settled = self._settled + delta if size == self._size else 0.0
        self._size = size
        if self._settled < 0.3 or self._prepared == size:
            return
        self._prepared = size
        names = [*(chapter.background for chapter in self.story.chapters), "doorway"]
        threading.Thread(target=self.canvas.prepare_backgrounds, args=(names,), daemon=True).start()

    def _pointer(self, position: tuple[int, int]) -> tuple[float, float]:
        """O mouse vem em pontos; em telas Retina cada ponto tem mais de um pixel."""
        ratio = self.canvas.surface.get_width() / self.window.size[0]
        return self.canvas.to_logical((position[0] * ratio, position[1] * ratio))

    # ------------------------------------------------------------------ quadro

    def handle(self, event: pygame.Event) -> None:
        if self._handle_window(event):
            return
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            event = pygame.Event(event.type, {**event.dict, "pos": self._pointer(event.pos)})
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.menu or self.flow.can_pause:
                self.toggle_pause()
            return
        if self.menu:
            self.menu.controls.handle(event)
            return
        uses_pointer = event.type != pygame.KEYDOWN
        if self.flow.can_pause and uses_pointer and self.menu_button.handle(event):
            return
        self.scene.handle(event)

    def update(self, delta: float) -> None:
        if self.menu:
            return
        self._fade += delta
        self.clock += delta
        self.scene.update(delta)

    def draw(self) -> None:
        self._refresh_canvas()
        self.scene.draw(self.canvas)
        if self._previous:
            t = ease_in_out(progress(self._fade, 0, self.scene.fade_in))
            if t < 1:
                self._previous.set_alpha(round((1 - t) * 255))
                self.canvas.surface.blit(self._previous, (0, 0))
            else:
                self._previous = None
        if self.flow.can_pause:
            self.menu_button.draw(self.canvas)
            answered = self.scene.time if self.flow.step is Step.OUTCOME else 9
            total = len(self.story.chapters)
            scoreboard(self.canvas, SCORE_X, MENU_Y, self.results, total, answered)
        if self.menu:
            self.menu.draw(self.canvas)

    def run(self) -> None:
        clock = pygame.time.Clock()
        before = time.perf_counter()
        while self.running:
            clock.tick(FRAME_RATE)
            now = time.perf_counter()
            delta = steady(now - before)
            before = now
            for event in pygame.event.get():
                self.handle(event)
            self.update(delta)
            self.draw()
            self._prepare_backgrounds(delta)
            self.window.flip()


def steady(elapsed: float) -> float:
    """Tempo do quadro, arredondado para quadros inteiros da tela.

    O relógio oscila 1 ou 2 ms a cada quadro, o que faria o cenário tremer ao
    andar. O limite evita um salto quando a janela é arrastada ou congelada.
    """
    whole = max(1, round(elapsed * FRAME_RATE)) / FRAME_RATE
    return min(whole if abs(elapsed - whole) < 0.004 else elapsed, 0.05)


def main() -> None:
    # Troca a imagem junto com a atualização da tela, para não aparecer cortada.
    os.environ.setdefault("SDL_RENDER_VSYNC", "1")
    pygame.init()
    Game().run()
    pygame.quit()
