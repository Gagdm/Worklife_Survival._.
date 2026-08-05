import pygame
from enum import Enum

# Enumeração dos estados do jogo
#=======================================================================================================================

class States(Enum):
    INIT = 1
    INIT_TO_PROJECT = 2
    PROJECT = 3
    PROJECT_REACTION = 4
    PROJECT_TO_PRODUCT = 5
    PRODUCT = 6
    PRODUCT_REACTION = 7
    PRODUCT_TO_BUSINESS = 8
    BUSINESS = 9
    BUSINESS_REACTION = 10
    BUSINESS_TO_MARKETING = 11
    MARKETING = 12
    MARKETING_REACTION = 13
    MARKETING_TO_FINAL = 14
    FINAL = 15

#=======================================================================================================================

# Parâmetros gerais de logística
#=======================================================================================================================

#-----------------------------------------------------------------------------------------------------------------------
state = "init"
running = True
clock = pygame.time.Clock()
option = 0
anim_ticks = 0
transition_ticks = 0
current_divY = 4.4
phase = 1
frame = 1
offset = 0

# Loads das imagens que serão utilizadas
#=======================================================================================================================

#-----------------------------------------------------------------------------------------------------------------------
# Declaraçâo dos backgrounds
buildingFacade = pygame.image.load("assets/images/background/buildingFacade.png")
doorway = pygame.image.load("assets/images/background/doorway.png")
orangeOffice = pygame.image.load("assets/images/background/orangeOffice.png")
purpleOffice = pygame.image.load("assets/images/background/purpleOffice.png")
blueOffice = pygame.image.load("assets/images/background/blueOffice.png")
greenOffice = pygame.image.load("assets/images/background/greenOffice.png")
#-----------------------------------------------------------------------------------------------------------------------
# Declaração da logo do pygame
pygame_logo = pygame.image.load("assets/images/pygameLogo/pygamePowered.png")
#-----------------------------------------------------------------------------------------------------------------------
# Declaração dos sprites da Adinha
despairAdinha = pygame.image.load("assets/images/characters/adinha/despair.png")
fallFrame1 = pygame.image.load("assets/images/characters/adinha/fallFrame1.png")
fallFrame2 = pygame.image.load("assets/images/characters/adinha/fallFrame2.png")
happyAdinha = pygame.image.load("assets/images/characters/adinha/happy.png")
normalAdinha = pygame.image.load("assets/images/characters/adinha/normal.png")
okaysAdinha = pygame.image.load("assets/images/characters/adinha/okays.png")
runFrame1 = pygame.image.load("assets/images/characters/adinha/runFrame1.png")
runFrame2 = pygame.image.load("assets/images/characters/adinha/runFrame2.png")
#-----------------------------------------------------------------------------------------------------------------------
# Declaração dos sprites dos botões
pauseclaro = pygame.image.load("assets/bottom/pauseclaro.png") 
pauseescuro = pygame.image.load("assets/bottom/pauseescuro.png")
pause2claro = pygame.image.load("assets/bottom/pause2claro.png")
pause2escuro = pygame.image.load("assets/bottom/pause2escuro.png")
startclaro = pygame.image.load("assets/bottom/startclaro.png")
startescuro = pygame.image.load("assets/bottom/startescuro.png")
start2claro = pygame.image.load("assets/bottom/start2claro.png")
start2escuro = pygame.image.load("assets/bottom/start2escuro.png")
stopclaro = pygame.image.load("assets/bottom/stopclaro.png")
stopescuro = pygame.image.load("assets/bottom/stopescuro.png")
stop2claro = pygame.image.load("assets/bottom/stop2claro.png")
stop2escuro = pygame.image.load("assets/bottom/stop2escuro.png")
#-----------------------------------------------------------------------------------------------------------------------

# Configurações de tela
#=======================================================================================================================

#-----------------------------------------------------------------------------------------------------------------------
WIDTH = 800
HEIGHT = 600
fullscreen = False
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
display = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("Worklife Survival")
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
RESIZED_WIDTH, RESIZED_HEIGHT = display.get_size()
current_background = initial
#-----------------------------------------------------------------------------------------------------------------------
fade_surface = pygame.Surface((RESIZED_WIDTH, RESIZED_HEIGHT))
fade_surface.fill((255, 255, 255))
alpha = 0

# Função para redimencionar as imagens
#=======================================================================================================================

#-----------------------------------------------------------------------------------------------------------------------
def resize_screen(image, size):
    return pygame.transform.scale(image, size)
#-----------------------------------------------------------------------------------------------------------------------

# Declaração das fontes e textos que serão utilizados
#=======================================================================================================================

#-----------------------------------------------------------------------------------------------------------------------
title = pygame.font.Font("assets/fonts/PixelifySans-VariableFont_wght.ttf", 144)
subtitle = pygame.font.Font("assets/fonts/PixelifySans-VariableFont_wght.ttf", 80)
text = pygame.font.Font("assets/fonts/PixelifySans-VariableFont_wght.ttf", 55)
shortText = pygame.font.Font("assets/fonts/PixelifySans-VariableFont_wght.ttf", 30)
#-----------------------------------------------------------------------------------------------------------------------

# Textos nas telas de início e fim do jogo
#-----------------------------------------------------------------------------------------------------------------------

#-----------------------------------------------------------------------------------------------------------------------

# Fase 1
#-----------------------------------------------------------------------------------------------------------------------

#-----------------------------------------------------------------------------------------------------------------------

# Fase 2
#-----------------------------------------------------------------------------------------------------------------------

#-----------------------------------------------------------------------------------------------------------------------

# Fase 3
#-----------------------------------------------------------------------------------------------------------------------

#-----------------------------------------------------------------------------------------------------------------------

# Fase 4
#-----------------------------------------------------------------------------------------------------------------------

#-----------------------------------------------------------------------------------------------------------------------