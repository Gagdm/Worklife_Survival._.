import pygame
from enum import Enum

# Enumeração dos estados do jogo 
#=======================================================================================================================

class States(Enum):
    INIT = 1
    MENU = 2
    INIT_TO_PROJECT = 3
    PROJECT = 4
    PROJECT_REACTION = 5
    PROJECT_TO_PRODUCT = 6
    PRODUCT = 7
    PRODUCT_REACTION = 8
    PRODUCT_TO_BUSINESS = 9
    BUSINESS = 10
    BUSINESS_REACTION = 11
    BUSINESS_TO_MARKETING = 12
    MARKETING = 13
    MARKETING_REACTION = 14
    MARKETING_TO_FINAL = 15
    FINAL = 16

#=======================================================================================================================

# Parâmetros gerais de logística
#=======================================================================================================================

#-----------------------------------------------------------------------------------------------------------------------
running = True
currentState = States.INIT

# Declara e inicializa o relógio, para limitar o uso de CPU
clock = pygame.time.Clock()
# Frame por segundo (velocidade que o looping principal irá rodar)
framePerSecond = 120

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
pauseclaro = pygame.image.load("assets/images/ui/buttons/pauseclaro.png") 
pauseescuro = pygame.image.load("assets/images/ui/buttons/pauseescuro.png")
pause2claro = pygame.image.load("assets/images/ui/buttons/pause2claro.png")
pause2escuro = pygame.image.load("assets/images/ui/buttons/pause2escuro.png")
startclaro = pygame.image.load("assets/images/ui/buttons/startclaro.png")
startescuro = pygame.image.load("assets/images/ui/buttons/startescuro.png")
start2claro = pygame.image.load("assets/images/ui/buttons/start2claro.png")
start2escuro = pygame.image.load("assets/images/ui/buttons/start2escuro.png")
stopclaro = pygame.image.load("assets/images/ui/buttons/stopclaro.png")
stopescuro = pygame.image.load("assets/images/ui/buttons/stopescuro.png")
stop2claro = pygame.image.load("assets/images/ui/buttons/stop2claro.png")
stop2escuro = pygame.image.load("assets/images/ui/buttons/stop2escuro.png")
#-----------------------------------------------------------------------------------------------------------------------

# Configurações de tela
#=======================================================================================================================

#-----------------------------------------------------------------------------------------------------------------------
WIDTH = 1280
HEIGHT = 720
#-----------------------------------------------------------------------------------------------------------------------
# Declara a tela do jogo com as dimensões atuais e em modo de tela cheia
display = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("Worklife Survival")

# Função para redimencionar as imagens
#-----------------------------------------------------------------------------------------------------------------------

def resizeScreen(image, size):
    return pygame.transform.scale(image, size)

#=======================================================================================================================

# Declaração das fontes e textos que serão utilizados
#=======================================================================================================================

#-----------------------------------------------------------------------------------------------------------------------

def loadFonts():

    global title, subtitle, text, shortText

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