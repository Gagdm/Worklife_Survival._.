"""Cores, tipografia e medidas da interface.

A versão iOS usa a SF Pro Rounded, fonte do sistema. A licença da SF não
permite distribuí-la com um jogo que roda fora das plataformas da Apple, por
isso aqui usamos a Nunito, que tem as mesmas terminações arredondadas e licença
aberta. Os tamanhos seguem a escala de texto da HIG.
"""

INK = (29, 29, 31)
SECONDARY = (88, 88, 94)
WHITE = (255, 255, 255)
RED = (218, 52, 23)
SEPARATOR = (225, 225, 230)
SUCCESS = (36, 118, 52)

LARGE_TITLE = 38
TITLE = 28
HEADLINE = 20
BODY = 19
CAPTION = 15

MARGIN = 28
RADIUS_CARD = 28
RADIUS_CONTROL = 18
MIN_TARGET = 48


def rgb(value: str) -> tuple[int, int, int]:
    """Converte '#RRGGBB' em uma cor do pygame."""
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def mix(a: tuple, b: tuple, t: float) -> tuple[int, int, int]:
    return tuple(round(x + (y - x) * t) for x, y in zip(a[:3], b[:3], strict=True))
