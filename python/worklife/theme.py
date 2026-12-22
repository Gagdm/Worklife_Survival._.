"""Cores, tipografia e medidas da interface.

Títulos e botões usam a Titan One nas duas versões: letras gordinhas e de ponta
redonda, como a adinha. Os textos longos ficam em uma fonte mais neutra.

A versão iOS usa a SF Pro Rounded, fonte do sistema. A licença da SF não
permite distribuí-la com um jogo que roda fora das plataformas da Apple, por
isso aqui usamos a Nunito, que tem as mesmas terminações arredondadas e licença
aberta. Os tamanhos seguem a escala de texto da HIG.
"""

INK = (29, 33, 31)  # o preto dos óculos e do cabinho da adinha
SECONDARY = (84, 72, 62)
WHITE = (255, 255, 255)
RED = (218, 52, 23)
PAPER = (255, 246, 226)  # o creme do brilho da maçã
LEAF = (150, 222, 12)
STAR = (255, 211, 92)
GREEN = (62, 130, 32)  # avançar
AMBER = (255, 185, 78)  # pausar e recomeçar
TITLE_INK = (62, 27, 4)

LARGE_TITLE = 38
TITLE = 30
HEADLINE = 23
BODY = 20
CAPTION = 15

MARGIN = 28
OUTLINE = 3.5  # espessura do traço, a mesma em balões, botões e placas
LIP = 8  # altura da borda de baixo dos botões
BUTTON_HEIGHT = 64


def rgb(value: str) -> tuple[int, int, int]:
    """Converte '#RRGGBB' em uma cor do pygame."""
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def mix(a: tuple, b: tuple, t: float) -> tuple[int, int, int]:
    return tuple(round(x + (y - x) * t) for x, y in zip(a[:3], b[:3]))
