"""Música e efeitos sonoros. Sem placa de som, o jogo segue mudo."""

from __future__ import annotations

import pygame

from worklife.paths import SHARED

EFFECTS = ("tap", "correct", "wrong", "fall", "land")
MUSIC_VOLUME = 0.32

# Amostras preparadas de cada vez, uns 46 ms de som. Quando um efeito termina, o
# pygame espera o Python ficar livre antes de seguir com a música. Com o padrão
# de 512 (12 ms), qualquer quadro mais demorado deixava um buraco, ouvido como chiado.
BUFFER = 2048


class Audio:
    def __init__(self) -> None:
        self.muted = False
        self.effects: dict[str, pygame.mixer.Sound] = {}
        try:
            pygame.mixer.init(buffer=BUFFER)
        except pygame.error:
            return
        folder = SHARED / "audio"
        self.effects = {name: pygame.mixer.Sound(folder / f"{name}.wav") for name in EFFECTS}
        pygame.mixer.music.load(folder / "theme.mp3")
        pygame.mixer.music.set_volume(MUSIC_VOLUME)

    def start_music(self) -> None:
        if self.effects and not pygame.mixer.music.get_busy():
            pygame.mixer.music.play(-1)

    def play(self, name: str) -> None:
        if self.effects and not self.muted:
            self.effects[name].play()

    def toggle_mute(self) -> None:
        self.muted = not self.muted
        if self.effects:
            pygame.mixer.music.set_volume(0 if self.muted else MUSIC_VOLUME)
