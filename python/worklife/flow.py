"""Ordem das telas do jogo.

Este módulo não conhece o pygame: ele só decide qual é o próximo passo. Assim
as regras podem ser testadas sem abrir janela. O equivalente no iOS é o
GameFlow.swift, e os dois devem continuar iguais.
"""

from __future__ import annotations

import random
from enum import Enum, auto


class Step(Enum):
    STUDIO = auto()
    ACADEMY = auto()
    TITLE = auto()
    FALL = auto()
    PREMISE = auto()
    BRIEFING = auto()
    QUESTION = auto()
    OUTCOME = auto()
    WALK = auto()
    LEAVE = auto()
    ENDING = auto()
    CREDITS = auto()


_NEXT = {
    Step.STUDIO: Step.ACADEMY,
    Step.ACADEMY: Step.TITLE,
    Step.TITLE: Step.FALL,
    Step.FALL: Step.PREMISE,
    Step.PREMISE: Step.BRIEFING,
    Step.BRIEFING: Step.QUESTION,
    Step.LEAVE: Step.ENDING,
    Step.ENDING: Step.CREDITS,
}


class GameFlow:
    def __init__(self, chapter_count: int) -> None:
        self.chapter_count = chapter_count
        self.step = Step.STUDIO
        self.chapter = 0
        self.choices: list[int] = []
        self._swapped: list[bool] = []
        self._shuffle()

    @property
    def choice(self) -> int | None:
        """Resposta do capítulo atual."""
        return self.choices[self.chapter] if len(self.choices) > self.chapter else None

    @property
    def order(self) -> tuple[int, int]:
        """Ordem das alternativas na tela: qual delas é a A e qual é a B."""
        return (1, 0) if self._swapped[self.chapter] else (0, 1)

    def _shuffle(self) -> None:
        """Cada mês tem o seu cara ou coroa, então um não dá pista do outro.

        Só não vale repetir a sequência da partida anterior.
        """
        previous = self._swapped
        while self._swapped == previous:
            self._swapped = [random.random() < 0.5 for _ in range(self.chapter_count)]

    @property
    def can_pause(self) -> bool:
        return self.step not in {Step.STUDIO, Step.ACADEMY, Step.TITLE, Step.FALL}

    def advance(self) -> None:
        """Vai para o próximo passo. Na pergunta, só `choose` avança."""
        if self.step is Step.OUTCOME:
            is_last = self.chapter == self.chapter_count - 1
            self.step = Step.LEAVE if is_last else Step.WALK
        elif self.step is Step.WALK:
            self.chapter += 1
            self.step = Step.BRIEFING
        elif self.step is Step.CREDITS:
            self.go_home()
        elif self.step in _NEXT:
            self.step = _NEXT[self.step]

    def choose(self, option: int) -> None:
        if self.step is Step.QUESTION:
            self.choices.append(option)
            self.step = Step.OUTCOME

    def go_home(self) -> None:
        """Volta à tela inicial, sem repetir as animações de abertura."""
        self.restart()
        self.step = Step.TITLE

    def restart(self) -> None:
        """Começa outra partida na hora, a partir da chegada ao escritório."""
        self.step = Step.PREMISE
        self.chapter = 0
        self.choices = []
        self._shuffle()
