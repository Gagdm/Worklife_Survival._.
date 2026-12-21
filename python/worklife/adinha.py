"""Desenho da personagem.

Os sprites ficam em uma moldura de 510 × 450. A posição é sempre dada pelo
ponto onde os pés tocam o chão, o que facilita andar, pular e cair.
"""

from __future__ import annotations

import math

import pygame

from worklife import theme
from worklife.canvas import Canvas, load_image, scaled_image

FRAME = (510, 450)
BODY_HEIGHT = 390
FEET = (259, 424)
FAR_SIDE = theme.mix(theme.RED, (0, 0, 0), 0.18)


def draw(
    canvas: Canvas,
    pose: str,
    x: float,
    ground: float,
    height: float,
    squash: float = 1,
    angle: float = 0,
) -> None:
    """`squash` menor que 1 achata a personagem; maior que 1 estica."""
    unit = height / BODY_HEIGHT * canvas.scale
    size = round(FRAME[0] * unit / squash), round(FRAME[1] * unit * squash)
    image = scaled_image(f"adinha/{pose}", *size)
    left = x * canvas.scale - FEET[0] * unit / squash
    top = ground * canvas.scale - FEET[1] * unit * squash
    if angle:
        rotated = pygame.transform.rotozoom(image, -angle, 1)
        center = left + size[0] / 2, top + size[1] / 2
        canvas.surface.blit(rotated, rotated.get_rect(center=center))
    else:
        canvas.surface.blit(image, (round(left), round(top)))


def draw_idle(
    canvas: Canvas, x: float, ground: float, height: float, time: float, pose: str = "normal"
) -> None:
    """Parada, respirando de leve e piscando de vez em quando."""
    if pose == "normal" and time % 5 > 4.7:
        pose = "okays"
    draw(canvas, pose, x, ground, height, squash=1 + 0.012 * math.sin(time * 2.6))


def _part(name: str, unit: float, tinted: bool = False) -> pygame.Surface:
    width, height = load_image(f"adinha/{name}").get_size()
    image = scaled_image(f"adinha/{name}", round(width * unit), round(height * unit))
    if tinted:
        image = image.copy()
        image.fill((210, 210, 210, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return image


def draw_walking(canvas: Canvas, x: float, ground: float, height: float, stride: float) -> None:
    """Caminhada para a direita. Cada unidade de `stride` é um ciclo de dois passos."""
    unit = height / BODY_HEIGHT * canvas.scale
    phase = stride * 2 * math.pi
    bob = -9 * abs(math.sin(phase))
    lean = 2.2 * math.sin(phase) + 2
    origin = x * canvas.scale - 262 * unit, ground * canvas.scale - 414 * unit

    def place(image: pygame.Surface, pivot: tuple, at: tuple, angle: float) -> None:
        """Gira a peça em torno do pivô, em unidades da moldura do sprite."""
        offset = pygame.Vector2(
            image.get_width() / 2 - pivot[0] * unit, image.get_height() / 2 - pivot[1] * unit
        ).rotate(angle)
        rotated = pygame.transform.rotozoom(image, -angle, 1)
        center = origin[0] + at[0] * unit + offset.x, origin[1] + at[1] * unit + offset.y
        canvas.surface.blit(rotated, rotated.get_rect(center=center))

    def foot(step: float, hip: float, tinted: bool) -> None:
        lift = max(0.0, -math.sin(step))  # o pé sobe quando vai para a frente
        at = hip + 42 * math.cos(step), 384 - 26 * lift
        tilt = 24 * lift * math.cos(step + 0.9) - 8 * math.cos(step) * lift
        place(_part("walkFoot", unit, tinted), (40, 20), at, tilt)

    swing = math.cos(phase)
    place(_part("walkArm", unit, True), (30, 20), (418, 262 + bob), -28 * swing)
    foot(phase + math.pi, 280, True)
    place(_part("walkBody", unit), (255, 400), (255, 400 + bob), lean)
    foot(phase, 242, False)
    place(_part("walkArm", unit), (30, 20), (100, 260 + bob), 28 * swing + 12)
