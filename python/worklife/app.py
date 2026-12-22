"""Janela, laço principal e troca de cenas."""

from __future__ import annotations

import threading
import time

import pygame

from worklife import theme
from worklife.audio import Audio
from worklife.canvas import BASE_SIZE, Canvas, Layer, load_image
from worklife.flow import GameFlow, Step
from worklife.motion import ease_in_out, progress
from worklife.scenes import SCENES, Scene
from worklife.scenes.facade import FacadeScene
from worklife.scenes.office import room_light
from worklife.scenes.outcome import OutcomeScene
from worklife.scenes.pause import PauseMenu
from worklife.scenes.settings import SettingsMenu
from worklife.screen import Pace, Quality, Screen
from worklife.story import Chapter, load_story
from worklife.ui import Button, ButtonGroup, scoreboard

MENU_Y = 48
SCORE_X = 26 + theme.BUTTON_HEIGHT + 20


class Game:
    def __init__(self, size: tuple[int, int] = BASE_SIZE) -> None:
        self.story = load_story()
        self.flow = GameFlow(len(self.story.chapters))
        self.fullscreen = False
        self.screen = Screen(self.story.title, size)
        self.window = self.screen.window
        self.canvas = Canvas(self.screen.surface)
        self.quality = Quality()
        self._best_quality = self.screen.quality
        self.window.set_icon(load_image("icon"))
        self.audio = Audio()
        self.running = True
        self.clock = 0.0  # tempo contínuo, para nuvens e outros detalhes de fundo
        self.has_seen_opening = False
        self._prepared = (0, 0)
        self._ready: tuple = ()
        self._painter: threading.Thread | None = None

        self.menu: PauseMenu | SettingsMenu | None = None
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
        self._layers: list[Layer] | None = None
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
        self.audio.play("tap")
        self.menu = None
        self.flow.restart()
        self._enter_step()

    def go_home(self) -> None:
        self.audio.play("tap")
        self.menu = None
        self.flow.go_home()
        self._enter_step()

    def toggle_pause(self) -> None:
        self.audio.play("tap")
        self.menu = None if self.menu else PauseMenu(self)

    def open_settings(self) -> None:
        self.audio.play("tap")
        self.menu = SettingsMenu(self)

    def start_from_menu(self) -> None:
        self.audio.play("tap")
        self.menu = None
        self.advance()

    def toggle_mute(self) -> None:
        self.audio.toggle_mute()
        self.audio.play("tap")

    def _enter_step(self) -> None:
        if self.flow.step is Step.TITLE:
            self.audio.start_music()
        scene_type = SCENES[self.flow.step]
        if not isinstance(getattr(self, "scene", None), scene_type):
            if hasattr(self, "scene") and self.scene.scrolls:
                self.scene.draw(self.canvas)  # a passagem suave parte da imagem completa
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
        surface = self.screen.refresh()
        if surface is not self.canvas.surface:
            if self._previous:
                self._previous = pygame.transform.smoothscale(self._previous, surface.get_size())
            self.canvas = Canvas(surface)

    def _prepare_backgrounds(self) -> None:
        """Prepara os cenários em paralelo, só depois da abertura, para não disputar com ela."""
        size = self.canvas.surface.get_size()
        if not self.has_seen_opening or self._prepared == size:
            return
        self._prepared = size
        names = [*(chapter.background for chapter in self.story.chapters), "doorway"]
        canvas = self.canvas

        def paint() -> None:
            canvas.prepare_backgrounds(names)
            canvas.lit(names[0], room_light(canvas))

        self._painter = threading.Thread(target=paint, daemon=True)
        self._painter.start()

    def _prepare_outcomes(self) -> None:
        """Com a pergunta parada na tela, deixa prontos os dois resultados possíveis."""
        size, chapter = self.canvas.surface.get_size(), self.flow.chapter
        if self.flow.step is not Step.QUESTION or self.scene.time < 0.8:
            return
        if self._ready == (size, chapter):
            return
        self._ready = size, chapter
        threading.Thread(target=OutcomeScene.prepare, args=(self, size), daemon=True).start()

    def _prepare_walk(self) -> None:
        """Também na pergunta, envia à placa de vídeo as salas da próxima caminhada."""
        if self.flow.step is not Step.QUESTION or self.scene.time < 0.8:
            return
        if self._painter is None or self._painter.is_alive():
            return
        for chapter in self.story.chapters[self.flow.chapter : self.flow.chapter + 2]:
            if self.screen.keep(self.canvas.backdrop(chapter.background)):
                return  # uma por quadro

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
        # Com o menu aberto nada anda, e o véu escuro precisa da imagem completa.
        scrolls = self.scene.scrolls and not self.menu
        canvas = self._front_canvas() if scrolls else self.canvas
        self._layers = canvas.layers
        self.scene.draw(canvas)
        if self._previous:
            t = ease_in_out(progress(self._fade, 0, self.scene.fade_in))
            if t < 1:
                self._previous.set_alpha(round((1 - t) * 255))
                self.canvas.surface.blit(self._previous, (0, 0))
            else:
                self._previous = None
        if self.flow.can_pause:
            self.menu_button.draw(canvas)
            answered = self.scene.time if self.flow.step is Step.OUTCOME else 9
            total = len(self.story.chapters)
            scoreboard(canvas, SCORE_X, MENU_Y, self.results, total, answered)
        if self.menu:
            self.menu.draw(canvas)

    def _front_canvas(self) -> Canvas:
        """Tela transparente: o cenário vai separado e a placa de vídeo o move."""
        canvas = Canvas(self.screen.overlay())
        canvas.layers = []
        return canvas

    def _warm_up(self) -> None:
        """Prepara a tela inicial e escolhe a resolução que este computador aguenta."""
        for _ in range(3):
            cost = FacadeScene(self).warm_up(self.canvas) + self.screen.upload
            self.quality.learn_heaviest(cost, self.screen.quality)
            # Com o jogo rodando, o mesmo desenho custa um pouco mais do que aqui.
            quality = self.quality.fitting(cost * 1.15, self.screen.quality)
            if quality == self.screen.quality:
                break
            self.screen.quality = quality
            self._refresh_canvas()
        self._best_quality = self.screen.quality

    def _adjust_quality(self, cost: float) -> None:
        """Troca a resolução com a pergunta parada na tela, onde a troca não aparece.

        Só um atraso grande não espera: aí o jogo já está travando.
        """
        current = self.screen.quality
        # Quem já viu a abertura vai direto para o título, que é bem mais leve.
        best = self.quality.step(cost, current, (self.flow.step, self.has_seen_opening))
        if best != current:
            self._best_quality = best
        is_still = self.flow.step is Step.QUESTION and self.scene.time > 0.8
        if is_still or self._best_quality < current * 0.8:
            self.screen.quality = self._best_quality

    def run(self) -> None:
        self._warm_up()
        pace, before = Pace(), time.perf_counter()
        while self.running:
            now = time.perf_counter()
            delta = pace.step(now - before)
            before = now
            for event in pygame.event.get():
                self.handle(event)
            self.update(delta)
            self.draw()
            self._prepare_backgrounds()
            self._prepare_outcomes()
            self._prepare_walk()
            self._adjust_quality(time.perf_counter() - now + self.screen.upload)
            self.screen.present(self._layers)


def main() -> None:
    pygame.init()
    Game().run()
    pygame.quit()
