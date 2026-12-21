"""Janela, laço principal e troca de cenas."""

from __future__ import annotations

import pygame

from worklife import theme
from worklife.audio import Audio
from worklife.canvas import BASE_SIZE, Canvas
from worklife.flow import GameFlow, Step
from worklife.motion import ease_in_out, progress
from worklife.scenes import SCENES, Scene
from worklife.scenes.pause import PauseMenu
from worklife.story import Chapter, load_story
from worklife.ui import Button, ButtonGroup

FRAME_RATE = 60


class Game:
    def __init__(self, size: tuple[int, int] = BASE_SIZE) -> None:
        self.story = load_story()
        self.flow = GameFlow(len(self.story.chapters))
        self.window_size = size
        self.fullscreen = False
        self._open_window()
        self.audio = Audio()
        self.running = True
        self.has_seen_opening = False

        self.menu: PauseMenu | None = None
        self.menu_button = ButtonGroup()
        self.menu_button.buttons = [
            Button(pygame.FRect(0, 0, 1, 1), self.toggle_pause, style="round", icon="pause")
        ]
        self.scene: Scene
        self._previous: pygame.Surface | None = None
        self._fade = 1.0
        self._enter_step()

    @property
    def chapter(self) -> Chapter:
        return self.story.chapters[self.flow.chapter]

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

    def _open_window(self) -> None:
        if self.fullscreen:
            surface = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            surface = pygame.display.set_mode(self.window_size, pygame.RESIZABLE)
        self._previous = None
        self.canvas = Canvas(surface)

    def _handle_window(self, event: pygame.Event) -> bool:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.VIDEORESIZE:
            if not self.fullscreen:
                self.window_size = event.size
            self._previous = None
            self.canvas = Canvas(pygame.display.get_surface())
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            self.fullscreen = not self.fullscreen
            self._open_window()
        else:
            return False
        return True

    # ------------------------------------------------------------------ quadro

    def handle(self, event: pygame.Event) -> None:
        if self._handle_window(event):
            return
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            event = pygame.Event(
                event.type, {**event.dict, "pos": self.canvas.to_logical(event.pos)}
            )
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
        self.scene.update(delta)

    def draw(self) -> None:
        self.scene.draw(self.canvas)
        if self._previous:
            t = ease_in_out(progress(self._fade, 0, self.scene.fade_in))
            if t < 1:
                self._previous.set_alpha(round((1 - t) * 255))
                self.canvas.surface.blit(self._previous, (0, 0))
            else:
                self._previous = None
        if self.flow.can_pause:
            button = self.menu_button.buttons[0]
            button.rect = pygame.FRect(24, 24, theme.MIN_TARGET, theme.MIN_TARGET)
            self.menu_button.draw(self.canvas)
        if self.menu:
            self.menu.draw(self.canvas)

    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            # Limita o salto de tempo quando a janela é arrastada ou congelada.
            delta = min(clock.tick(FRAME_RATE) / 1000, 0.05)
            for event in pygame.event.get():
                self.handle(event)
            self.update(delta)
            self.draw()
            pygame.display.flip()


def main() -> None:
    pygame.init()
    pygame.display.set_caption("Worklife Survival")
    Game().run()
    pygame.quit()
