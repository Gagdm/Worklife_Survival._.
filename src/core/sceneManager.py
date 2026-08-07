import pygame
import src.core.settings as settings

# Funções para gerenciar as algumas cenas do jogo
#=======================================================================================================================

# Função para criar uma superfície branca
#-----------------------------------------------------------------------------------------------------------------------

def getWhiteSurfice():
    surface = pygame.Surface((settings.WIDTH, settings.HEIGHT))
    surface.fill((255, 255, 255))
    return surface

#-----------------------------------------------------------------------------------------------------------------------

# Função para criar uma superfície branca
#-----------------------------------------------------------------------------------------------------------------------

def getBlackSurfice():
    surface = pygame.Surface((settings.WIDTH, settings.HEIGHT))
    surface.fill((0, 0, 0))
    return surface

#-----------------------------------------------------------------------------------------------------------------------

# Redimenciona a imagem de fundo para se ajustar à tela atual
#-----------------------------------------------------------------------------------------------------------------------

def getBackgroundImage(background):
    return settings.resizeScreen(background, (settings.WIDTH, settings.HEIGHT))

#-----------------------------------------------------------------------------------------------------------------------

# Declarando as cenas de cada fase do jogo
#=======================================================================================================================

#-----------------------------------------------------------------------------------------------------------------------
def showInitScene():

    # Preenche a tela com uma superfície branca
    settings.display.blit(getWhiteSurfice(), (0, 0))