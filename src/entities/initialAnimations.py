import pygame

#=======================================================================================================================

#-----------------------------------------------------------------------------------------------------------------------

# Parâmetros das animações iniciais do jogo
WIDTH_FRAME = 160
HEIGHT_FRAME = 160
COLUMNS = 12
TOTAL_FRAMES_APPLE_ANIMATION = 132
TOTAL_FRAMES_HEART_ANIMATION = 222

#-----------------------------------------------------------------------------------------------------------------------
# Declaração dos sprites das animações iniciais
spriteSheetApple = pygame.image.load("assets/images/animations/apple/appleAnimation.png")
spriteSheetHeart = pygame.image.load("assets/images/animations/heart/heartAnimation.png")

# Função para tratar as imagens .png que contém diversas imagens dentro de uma única imagem (spritesheet)
#=======================================================================================================================

def splitSpriteSheetGrid(sheetImage, widthFrame, heightFrame, columns, totalSprites):

    # Vetor que guarda os frames extraídos da spritesheet
    #-------------------------------------------------------------------------------------------------------------------
    extractedFrames = []

    # Um for loop que percorre todos os quadros da spritesheet e os recorta
    #-------------------------------------------------------------------------------------------------------------------
 
    for i in range(totalSprites):

        # Número do quadrado atual % colunas = colunaAtual
        currentColumn = i % columns
        # Número do quadrado atual // colunas = linhaAtual (int)
        currentRow = i // columns

        #>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>

        # Calcula a posição do pixel do canto superior esquerdo do quadro atual em relação à altura
        xPixel = currentColumn * widthFrame
        # Calcula a posição do pixel do canto superior esquerdo do quadro atual em relação à largura
        yPixel = currentRow * heightFrame

        #>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>

        # Cria a área de recorte do quadro atual 
        clippingArea = pygame.Rect(xPixel, yPixel, widthFrame, heightFrame)
        # Extrai o quadro atual da spritesheet usando a área de recorte
        frame = sheetImage.subsurface(clippingArea)
        # Adiciona o quadro extraído ao vetor de quadros já extraídos
        extractedFrames.append(frame)

    return extractedFrames

    #-------------------------------------------------------------------------------------------------------------------

# Extração dos frames de cada animação
#=======================================================================================================================

appleFrames = splitSpriteSheetGrid(spriteSheetApple, WIDTH_FRAME, HEIGHT_FRAME, COLUMNS, TOTAL_FRAMES_APPLE_ANIMATION)
heartFrames = splitSpriteSheetGrid(spriteSheetHeart, WIDTH_FRAME, HEIGHT_FRAME, COLUMNS, TOTAL_FRAMES_HEART_ANIMATION)

# Declaração da função para animar os frames extraídos
#=======================================================================================================================

