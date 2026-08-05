import pygame
import src.core.game as game
import sys

# inicializa todos os módulos principais do Pygame
pygame.init()

if __name__ == "__main__":
    game.run()

pygame.quit()
sys.exit()