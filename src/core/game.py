import pygame
import src.core.settings as settings
import src.gameplay.phaseManager as phaseManager

# Loop principal do jogo
#=======================================================================================================================

def run():

    # Inicializa as fontes do jogo
    settings.loadFonts()

    # enquanto o jogo estiver rodando, o loop principal será executado
    while settings.running:

    # Informações da tela atual + atualização das variáveis de largura e altura
    #-------------------------------------------------------------------------------------------------------------------

        # Pega as informações da tela atual e atualiza as variáveis de largura e altura
        screenInfo = pygame.display.Info()
        # Atualiza as variáveis de largura e altura do jogo caso a tela atual seja diferente da tela inicial
        if screenInfo.current_h != settings.HEIGHT or screenInfo.current_w != settings.WIDTH:
            settings.HEIGHT = screenInfo.current_h
            settings.WIDTH = screenInfo.current_w
            settings.display = pygame.display.set_mode((settings.WIDTH, settings.HEIGHT), pygame.FULLSCREEN)

    # Trata os eventos do jogo, como cliques do mouse e teclas pressionadas
    #-------------------------------------------------------------------------------------------------------------------

        # Pega todos os eventos do Pygame
        events = pygame.event.get()

        # Intera sobre o array de eventos
        for event in events:

            # Caso o jogador clique para fechar a janela do jogo
            if event.type == pygame.QUIT:
                settings.running = False
                return

            # Caso o jogador clique em alguma tecla do teclado
            if event.type == pygame.KEYDOWN:
                # Fechar apertando a tecla ESC
                if event.key == pygame.K_ESCAPE:
                    settings.running = False
                    return

    # Atualiza a tela do jogo de acordo com o estado atual   
    #-----------------------------------------------------------------------------------------------------------------------
        # Decidirá o que aparecerá na tela de acordo com a fase atual do jogo
        phaseManager.decide(events)

        # Atualiza a tela do jogo no final de cada looping
        pygame.display.flip()

        # Limita o uso da cpu para rodar o looping pelo FPS declarado
        settings.clock.tick(settings.framePerSecond)

#=======================================================================================================================
