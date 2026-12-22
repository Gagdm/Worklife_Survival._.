"""Resultado da escolha.

A primeira versão colocava doze linhas centralizadas com o mesmo peso. Aqui a
leitura tem ordem: à esquerda, a adinha conta no balão o que aconteceu; à
direita, o caso real vem em uma página de jornal, com título, fatos em lista e
o aprendizado em destaque. A sala do mês continua ao fundo.
"""

from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

import pygame

from worklife import adinha, theme
from worklife.canvas import Canvas
from worklife.flow import Step
from worklife.motion import ease_out, progress, spring
from worklife.scenes.base import Scene
from worklife.scenes.office import ADINHA_HEIGHT, GROUND, room_light
from worklife.ui import Button, balloon

if TYPE_CHECKING:
    from worklife.app import Game

CONFETTI = [(255, 185, 78), (150, 222, 12), (218, 52, 23), (64, 156, 255), (175, 110, 220)]
NEWSPRINT = (253, 248, 236)
DUSK = (40, 34, 60)


class OutcomeScene(Scene):
    def enter(self, step: Step) -> None:
        super().enter(step)
        self._open(self.game.flow.choice)

    @classmethod
    def prepare(cls, game: Game, size: tuple[int, int]) -> None:
        """Desenha os dois resultados fora da tela, para o escolhido entrar sem espera."""
        for choice in range(2):
            scene = cls(game)
            scene._open(choice)
            scene.draw(Canvas(pygame.Surface(size, depth=32)))
        # E a sala seguinte, que aparece logo depois da caminhada.
        canvas = Canvas(pygame.Surface(size, depth=32))
        for chapter in game.story.chapters[game.flow.chapter + 1 :][:1]:
            canvas.lit(chapter.background, room_light(canvas))

    def _open(self, choice: int) -> None:
        self.chapter = self.game.chapter
        self.outcome = self.chapter.outcome(choice)
        self.correct = self.chapter.options[choice].correct
        self.accent = theme.rgb(self.chapter.accent)
        self.tint = theme.rgb(self.chapter.tint)
        self._blocks = 0
        chance = random.Random(7)
        self.pieces = [
            (
                chance.random(),
                chance.random(),
                chance.uniform(0.6, 1.2),
                chance.choice(CONFETTI),
                chance.random(),
            )
            for _ in range(46)
        ]

    def update(self, delta: float) -> None:
        super().update(delta)
        self.sound_at(0.15, "correct" if self.correct else "wrong")

    def skip(self) -> None:
        self.time = max(self.time, 3.5)

    def draw(self, canvas: Canvas) -> None:
        # A sala perde a luz quando a escolha não ajuda.
        split = canvas.width * 0.41
        glow = 0.62 if self.correct else 0.3
        canvas.background(
            self.chapter.background,
            dim=DUSK,
            amount=0 if self.correct else 0.34,
            light=(split / 2, canvas.height * GROUND, ADINHA_HEIGHT, glow),
        )
        self._draw_reaction(canvas, split)
        enter = 1 - spring(progress(self.time, 0.2, 0.7))
        page = pygame.FRect(split, 34, canvas.width - split - 40, canvas.height - 82)
        page.x = canvas.snap(page.x + enter * 90)
        self._draw_page(canvas, page)

    # ------------------------------------------------------------------ reação

    def _draw_reaction(self, canvas: Canvas, width: float) -> None:
        x, ground = width * 0.5, canvas.height * GROUND
        if self.correct:
            hop = 26 * abs(math.sin(self.time * 5.2)) if self.time < 2.42 else 0
            adinha.draw_shadow(canvas, x, ground, ADINHA_HEIGHT, hop)
            adinha.draw_idle(canvas, x, ground - hop, ADINHA_HEIGHT, self.time, "happy")
            self._draw_confetti(canvas, width)
        else:
            shiver = math.sin(self.time * 30) * 3 if self.time < 0.8 else 0
            adinha.draw_shadow(canvas, x, ground, ADINHA_HEIGHT)
            adinha.draw_idle(canvas, x + shiver, ground, ADINHA_HEIGHT, self.time, "despair")

        show = ease_out(progress(self.time, 0.1, 0.3))
        if show <= 0:
            return
        size = 46 if self.correct else theme.TITLE
        inner = width - 150

        def write(px: float, y: float, draw: bool) -> float:
            top = y
            y += canvas.paragraph(
                self.outcome.headline, px, y, inner, size, theme.INK, "display", "center",
                leading=1.16, draw=draw,
            ) + 8  # fmt: skip
            y += canvas.paragraph(
                self.outcome.message, px, y, inner, theme.BODY + 1, theme.SECONDARY, "bold",
                "center", draw=draw,
            )  # fmt: skip
            return y - top

        height = write(0, 0, draw=False) + 56
        mouth = x + 6, ground - ADINHA_HEIGHT - 6
        rect = pygame.FRect(0, 0, inner + 76, height)
        rect.centerx = width / 2
        rect.bottom = mouth[1] - 34 + (1 - show) * 20
        rect.y = canvas.snap(rect.y)
        balloon(canvas, rect, mouth, side="bottom")
        write(rect.x + 38, rect.y + 28, draw=True)

    def _draw_confetti(self, canvas: Canvas, width: float) -> None:
        for x, delay, speed, color, phase in self.pieces:
            time = self.time - delay * 0.9
            if time <= 0:
                continue
            y = -20 + time * speed * 300
            if y > canvas.height * 0.86:
                continue
            fade = 1 - progress(y, canvas.height * 0.62, canvas.height * 0.24)
            sway = math.sin(time * 3 + phase * 6) * 16
            flip = abs(math.cos(time * 5 + phase * 6))
            size = pygame.FRect(x * width + sway, y, 5 + round(flip * 3) * 3, 9)
            canvas.rounded(size, 3, color, fade)

    # ------------------------------------------------------------------ jornal

    def _draw_page(self, canvas: Canvas, area: pygame.FRect) -> None:
        """Folha de jornal com o caso real, do tamanho do conteúdo."""
        inner = area.inflate(-76, -64)
        room = inner.height - 20
        size = theme.BODY + 2.0
        while size > 14 and self._case_text(canvas, inner, size, draw=False) > room:
            size -= 0.5
        used = self._case_text(canvas, inner, size, draw=False)
        paper = pygame.FRect(area.x, area.y, area.w, min(area.h, used + 104))
        paper.centery = area.centery
        inner.y, inner.height = paper.y + 32, used

        line = theme.OUTLINE
        # Uma segunda folha torta atrás dá volume sem precisar de sombra.
        back = [
            (paper.x + 10, paper.y - 9), (paper.right + 9, paper.y + 8),
            (paper.right - 4, paper.bottom + 10), (paper.x - 8, paper.bottom - 6),
        ]  # fmt: skip
        canvas.polygon(back, theme.INK)
        center = paper.center
        canvas.polygon(
            [
                (x + math.copysign(line, center[0] - x), y + math.copysign(line, center[1] - y))
                for x, y in back
            ],
            theme.mix(NEWSPRINT, theme.INK, 0.14),
        )
        canvas.rect(paper.inflate(line * 2, line * 2), theme.INK)
        canvas.rect(paper, NEWSPRINT)
        self._case_text(canvas, inner, size, draw=True)

        if not self.controls.buttons:
            label = self.story.ui["continue"]
            self.controls.buttons = [Button(paper, self._continue, label, icon="play")]
        button = self.controls.buttons[0]
        width = button.width(canvas)
        button.rect = pygame.FRect(
            paper.right - width - 30, paper.bottom - 40, width, theme.BUTTON_HEIGHT
        )
        self.controls.draw(canvas)

    def _show(self, draw: bool) -> tuple[float, float]:
        """Cada bloco entra um pouco depois do anterior."""
        if not draw:
            return 0, 0
        show = ease_out(progress(self.time, 0.35 + self._blocks * 0.16, 0.4))
        self._blocks += 1
        return show, (1 - show) * 14

    def _case_text(self, canvas: Canvas, box: pygame.FRect, size: float, draw: bool) -> float:
        self._blocks = 0
        outcome, chapter = self.outcome, self.chapter
        x, y, width = box.x, box.y, box.width

        # Cabeçalho: tarja do assunto entre dois fios, como em um jornal.
        if draw:
            canvas.rect(pygame.FRect(x, y, width, 3), theme.INK)
            canvas.rect(pygame.FRect(x, y + 38, width, 1.5), theme.INK)
            canvas.text(self.story.ui["case"].upper(), x, y + 8, 18, self.accent, "display")
            canvas.text(chapter.topic, x + width, y + 9, 17, theme.INK, "bold", "right")
        y += 50
        show, shift = self._show(draw)
        y += (
            canvas.paragraph(
                chapter.case_name, x, y + shift, width, size * 1.9, theme.INK, "display",
                alpha=show, draw=draw, balanced=False, leading=1.16,
            )
            + 6
        )  # fmt: skip
        if outcome.contrast:
            show, shift = self._show(draw)
            y += (
                canvas.paragraph(
                    outcome.contrast,
                    x,
                    y + shift,
                    width,
                    size + 1,
                    theme.INK,
                    "bold",
                    alpha=show,
                    draw=draw,
                    balanced=False,
                )
                + 8
            )
        show, shift = self._show(draw)
        y += (
            canvas.paragraph(
                outcome.intro,
                x,
                y + shift,
                width,
                size,
                theme.SECONDARY,
                alpha=show,
                draw=draw,
                balanced=False,
            )
            + 14
        )

        for fact in chapter.case_facts:
            show, shift = self._show(draw)
            if draw:
                mark = pygame.FRect(x, y + shift + size * 0.48, 14, 5)
                canvas.rounded(mark, 2.5, self.accent, show)
            y += (
                canvas.paragraph(
                    fact,
                    x + 28,
                    y + shift,
                    width - 28,
                    size,
                    theme.INK,
                    alpha=show,
                    draw=draw,
                    balanced=False,
                )
                + 9
            )

        if outcome.conclusion:
            show, shift = self._show(draw)
            y += (
                canvas.paragraph(
                    outcome.conclusion,
                    x,
                    y + 4 + shift,
                    width,
                    size,
                    theme.INK,
                    "bold",
                    alpha=show,
                    draw=draw,
                    balanced=False,
                )
                + 14
            )
        if not self.correct:
            show, shift = self._show(draw)
            padding = 18
            text = width - padding * 2
            title = canvas.paragraph(
                self.story.ui["learned"], 0, 0, text, theme.CAPTION, weight="bold", draw=False
            )
            height = (
                title
                + canvas.paragraph(
                    self.story.lesson, 0, 0, text, size, weight="bold", draw=False, balanced=False
                )
                + padding * 1.6
            )
            if draw:
                panel = pygame.FRect(x, y + shift, width, height)
                canvas.rounded(panel, 8, self.tint, show)
                top = panel.y + padding * 0.8
                canvas.paragraph(
                    self.story.ui["learned"],
                    x + padding,
                    top,
                    text,
                    theme.CAPTION,
                    self.accent,
                    "bold",
                    alpha=show,
                )
                canvas.paragraph(
                    self.story.lesson,
                    x + padding,
                    top + title,
                    text,
                    size,
                    theme.INK,
                    "bold",
                    alpha=show,
                    balanced=False,
                )
            y += height + 6
        return y - box.y

    def _continue(self) -> None:
        self.game.audio.play("tap")
        self.game.advance()
