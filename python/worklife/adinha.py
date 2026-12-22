"""Desenho da personagem.

Os sprites ficam em uma moldura de 510 × 450. A posição é sempre dada pelo
ponto onde os pés tocam o chão, o que facilita andar, pular e cair.
"""

from __future__ import annotations

import math
from functools import cache, lru_cache

import pygame

from worklife import theme
from worklife.canvas import Canvas, load_image, scaled_image
from worklife.fruit import star
from worklife.motion import ease_in, ease_in_out, ease_out, lerp, progress

FRAME = (510, 450)
BODY_HEIGHT = 390
FEET = (259, 424)
FAR_SIDE = theme.mix(theme.RED, (0, 0, 0), 0.18)
PART_SIZE = {"walkArm": (60, 90)}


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


# ------------------------------------------------------------------ olhos

# Centro e raio das lentes, na moldura. A pose "happy" fica um pouco à esquerda.
LENSES = ((175.6, 225), (341.8, 225))
LENS_SHIFT = {"happy": -10}
LENS_RADIUS = 67
EYELID = (236, 152, 137)
CREASE = (120, 104, 100)
CLOSE, HOLD, OPEN = 0.15, 0.07, 0.25  # uma piscada, em segundos


def eyelid(time: float, hold: float = HOLD) -> float:
    """Quanto a pálpebra está fechada (0 a 1), desde o começo da piscada."""
    if time < CLOSE:
        return ease_in_out(progress(time, 0, CLOSE))
    return 1 - ease_in_out(progress(time, CLOSE + hold, OPEN))


def blink(time: float) -> float:
    """Piscadas em intervalos desiguais; uma delas é dupla, como a de gente."""
    moment = time % 11
    return max(eyelid(moment - start) if moment >= start else 0 for start in (2.4, 6.3, 6.85))


def draw_eyelids(
    canvas: Canvas,
    x: float,
    ground: float,
    height: float,
    left: float,
    right: float,
    squash: float = 1,
    pose: str = "normal",
) -> None:
    """Desenha as pálpebras sobre os olhos. Elas descem e sobem até se encontrar."""
    unit = height / BODY_HEIGHT

    def at(px: float, py: float) -> tuple[float, float]:
        return x + (px - FEET[0]) * unit / squash, ground + (py - FEET[1]) * unit * squash

    for (cx, cy), amount in zip(LENSES, (left, right)):
        cx += LENS_SHIFT.get(pose, 0)
        if amount <= 0.01:
            continue
        ring = [math.pi * step / 20 for step in range(21)]
        for side in (-1, 1):  # pálpebra de cima e de baixo
            edge = lerp(side, 0.3, amount)
            points = [at(cx + math.cos(a) * LENS_RADIUS, cy + side * math.sin(a) * LENS_RADIUS)
                      for a in ring]  # fmt: skip
            points += [at(cx + math.cos(a) * LENS_RADIUS, cy + edge * math.sin(a) * LENS_RADIUS)
                       for a in reversed(ring)]  # fmt: skip
            canvas.polygon(points, EYELID)
        crease = [
            (cx + math.cos(a) * LENS_RADIUS * 0.74, cy + lerp(-1, 0.3, amount) * math.sin(a) * 62)
            for a in (math.pi * (0.06 + 0.88 * step / 16) for step in range(17))
        ]
        # O traço engrossa no meio e some nas pontas.
        thick = [math.sin(math.pi * (0.08 + 0.84 * i / 16)) * 5.5 * amount for i in range(17)]
        outline = [at(px, py - t) for (px, py), t in zip(crease, thick)]
        outline += [at(px, py + t) for (px, py), t in reversed(list(zip(crease, thick)))]
        canvas.polygon(outline, CREASE)


def draw_idle(
    canvas: Canvas, x: float, ground: float, height: float, time: float, pose: str = "normal"
) -> None:
    """Parada, respirando de leve e piscando de vez em quando."""
    squash = 1 + 0.012 * math.sin(time * 2.6)
    draw(canvas, pose, x, ground, height, squash)
    if pose in {"normal", "happy", "shrug", "awkward"}:
        closed = blink(time)
        draw_eyelids(canvas, x, ground, height, closed, closed, squash, pose)


WINK = CLOSE + 0.38 + OPEN


def draw_wink(
    canvas: Canvas,
    x: float,
    ground: float,
    height: float,
    time: float,
    squash: float = 1,
    pose: str = "cheer",
) -> None:
    """Uma piscadinha de um olho só, com o braço levantado e um brilho."""
    closed = eyelid(time, 0.38) if 0 <= time < WINK else 0
    draw(canvas, pose, x, ground, height, squash + 0.02 * closed)
    draw_eyelids(canvas, x, ground, height, 0, closed, squash + 0.02 * closed)
    shine = math.sin(math.pi * progress(time, CLOSE * 0.7, 0.55))
    if shine > 0:
        unit = height / BODY_HEIGHT
        star(canvas, x + 152 * unit, ground - 222 * unit * squash, 30 * unit * shine, time * 160)


# ------------------------------------------------------------------ reações do final


def _draw_dizzy(canvas: Canvas, x: float, ground: float, height: float, time: float) -> None:
    """Cambaleia, tomba para o lado e fica vendo estrelas."""
    unit = height / BODY_HEIGHT
    fall = ease_in(progress(time, 0.7, 0.45))
    bounce = progress(time, 1.15, 0.6)
    angle = 7 * math.sin(time * 9) * (1 - fall) - 80 * fall
    angle += 9 * abs(math.sin(bounce * 7)) * (1 - bounce) if bounce < 1 else 0
    turn = math.radians(angle)
    cx = x + 199 * unit * math.sin(turn) + 150 * unit * fall
    cy = ground - (199 * math.cos(turn) + 192 * abs(math.sin(turn))) * unit
    draw_shadow(canvas, cx if fall else x, ground, height * (1 + 0.12 * fall))
    draw(canvas, "dizzy", cx + 4 * unit, cy + 199 * unit, height, 1, angle)
    if time < 1.25:
        return
    show = ease_out(progress(time, 1.25, 0.4))
    for index in range(4):
        orbit = time * 2.6 + index * math.pi / 2
        depth = 1 + 0.3 * math.sin(orbit)
        star(
            canvas,
            cx - 40 * unit + math.cos(orbit) * 170 * unit,
            cy - 215 * unit + math.sin(orbit) * 34 * unit,
            26 * unit * depth * show,
            time * 90 + index * 30,
            2.5,
        )


def draw_reaction(
    canvas: Canvas, name: str, x: float, ground: float, height: float, time: float
) -> None:
    """Como ela recebe o resultado final."""
    if name == "dizzy":
        _draw_dizzy(canvas, x, ground, height, time)
        return
    if name == "party":
        hop = height * 0.13 * abs(math.sin(time * 5)) if time % 3.77 < 1.885 else 0
        draw_shadow(canvas, x, ground, height, hop)
        draw_idle(canvas, x, ground - hop, height, time, "happy")
        return
    draw_shadow(canvas, x, ground, height)
    if name == "proud":
        beat = (time - 0.7) % 2.8 if time > 0.7 else -1
        draw_wink(canvas, x, ground, height, beat, 1.02 + 0.012 * math.sin(time * 2.6))
    elif name == "shrug":
        # Ombros sobem com uma mola e descem devagar.
        beat = time % 2.8 - 0.4
        if 0 <= beat < 1.5:
            settle = progress(beat, 0, 0.5)
            draw(
                canvas,
                "shrug",
                x,
                ground,
                height,
                1.04 - 0.09 * math.cos(settle * 9) * (1 - settle),
            )
        else:
            draw_idle(canvas, x, ground, height, time)
    else:
        shiver = 1.6 * math.sin(time * 34) * (time % 2.2 < 0.5)
        draw_idle(canvas, x + shiver, ground, height, time, "awkward")


# ------------------------------------------------------------------ caminhada

STANCE = 0.46  # parte do ciclo em que o pé fica apoiado
STRIDE = 118  # alcance do pé, para a frente e para trás, em unidades da moldura
CYCLE = STRIDE / STANCE / BODY_HEIGHT  # distância por ciclo, para uma adinha de altura 1


def foot_position(phase: float, stride: float) -> tuple[float, float, float]:
    """Posição do pé em relação ao quadril: (avanço, altura, inclinação).

    No apoio, o pé recua na mesma velocidade em que o corpo avança. No ar, ele
    sai pela ponta, passa por baixo do corpo e chega pelo calcanhar.
    """
    phase %= 1
    reach = STRIDE * stride / 2
    if phase < STANCE:
        t = phase / STANCE
        heel = max(0.0, 1 - t / 0.18) * -12
        toe = max(0.0, (t - 0.72) / 0.28) ** 2 * 20
        return reach * (1 - 2 * t), toe * 0.35 * stride, (heel + toe) * stride
    t = (phase - STANCE) / (1 - STANCE)
    # Curva de Hermite: entra e sai do ar na velocidade do chão, sem tranco.
    slope = -2 * reach * (1 - STANCE) / STANCE
    a, b = t * t * (3 - 2 * t), t * (1 - t) * (1 - 2 * t)
    lift = 19 * math.sin(math.pi * t**0.85) + 7 * (1 - t) ** 3
    return -reach + 2 * reach * a + slope * b, lift * stride, (20 - 32 * a) * stride


def _limb(points: list, width: float) -> list:
    """Contorno de um membro: uma linha curva grossa, com a ponta redonda."""
    (x0, y0), (x1, y1), (x2, y2) = points
    left, right = [], []
    for step in range(9):
        t = step / 8
        x = (1 - t) ** 2 * x0 + 2 * t * (1 - t) * x1 + t * t * x2
        y = (1 - t) ** 2 * y0 + 2 * t * (1 - t) * y1 + t * t * y2
        dx = (1 - t) * (x1 - x0) + t * (x2 - x1)
        dy = (1 - t) * (y1 - y0) + t * (y2 - y1)
        size = math.hypot(dx, dy) or 1
        nx, ny = -dy / size * width / 2, dx / size * width / 2
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    # Meia-volta no fim, para o tornozelo se juntar ao pé sem quina.
    start = math.atan2(ny, nx)
    cap = [
        (
            x2 + math.cos(start - math.pi * i / 6) * width / 2,
            y2 + math.sin(start - math.pi * i / 6) * width / 2,
        )
        for i in range(1, 6)
    ]
    return left + cap + right[::-1]


@cache
def _trimmed(name: str) -> tuple[pygame.Surface, pygame.Rect]:
    """Só a parte desenhada da peça: girar o vazio em volta custa caro."""
    image = load_image(f"adinha/{name}")
    box = image.get_bounding_rect()
    return image.subsurface(box), box


@lru_cache(maxsize=24)
def _part(name: str, width: int, height: int, tint: int) -> pygame.Surface:
    image = pygame.transform.smoothscale(_trimmed(name)[0], (max(1, width), max(1, height)))
    if tint < 255:
        image.fill((tint, tint, tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return image


def draw_shadow(canvas: Canvas, x: float, ground: float, height: float, lift: float = 0) -> None:
    """Sombra no chão, que encolhe quando ela sai do chão."""
    width = height * 0.78 * max(0.4, 1 - lift / height)
    rect = pygame.FRect(x - width / 2, ground - height * 0.045, width, height * 0.09)
    canvas.ellipse(rect, (0, 0, 0, 46))


def draw_walking(
    canvas: Canvas, x: float, ground: float, height: float, phase: float, stride: float = 1
) -> None:
    """Caminhada para a direita. Cada unidade de `phase` é um ciclo de dois passos."""
    unit = height / BODY_HEIGHT
    # Passinho saltitante: 1 com o peso sobre um pé, -1 no ar, entre um pé e outro.
    beat = math.cos(4 * math.pi * (phase - STANCE / 2 - 0.02))
    drop = 5 * beat * stride - 7 * min(1, stride * 2)
    squash = 1 - 0.03 * beat * stride
    roll = 3.4 * math.sin(2 * math.pi * phase) * stride + 2.6 * stride
    left, top = x - 262 * unit, ground - 424 * unit

    def at(px: float, py: float) -> tuple[float, float]:
        return left + px * unit, top + py * unit

    def leg(step: float, hip: float, color: tuple) -> None:
        reach, lift, tilt = foot_position(step, stride)
        foot = hip + reach, 407 - lift
        knee = hip + reach * 0.5 + lift * 0.4, 392 - lift * 0.6
        canvas.polygon(_limb([at(hip, 370 + drop), at(*knee), at(*foot)], 46 * unit), color)
        sole = []
        for index in range(25):
            a = math.tau * index / 24
            # Pé arredondado: mais alto no calcanhar, mais fino na ponta.
            px, py = math.cos(a) * 29 + 5, math.sin(a) * (18 - 2 * math.cos(a))
            r = math.radians(tilt)
            sole.append(
                at(
                    foot[0] + px * math.cos(r) - py * math.sin(r),
                    foot[1] + px * math.sin(r) + py * math.cos(r),
                )
            )
        canvas.polygon(sole, color)

    def part(name: str, pivot: tuple, spot: tuple, angle: float, tint: int = 255) -> None:
        """Peça em imagem, girada em torno do pivô (em unidades da moldura)."""
        whole, box = load_image(f"adinha/{name}"), _trimmed(name)[1]
        frame = PART_SIZE.get(name, FRAME)
        soft = squash if frame is FRAME else 1
        # Pixels da tela para cada pixel do arquivo, nos dois sentidos.
        wide = frame[0] / whole.get_width() * unit * canvas.scale / soft
        tall = frame[1] / whole.get_height() * unit * canvas.scale * soft
        image = _part(name, round(box.w * wide), round(box.h * tall), tint)
        offset = pygame.Vector2(
            box.centerx * wide - pivot[0] * unit * canvas.scale / soft,
            box.centery * tall - pivot[1] * unit * canvas.scale * soft,
        ).rotate(angle)
        rotated = pygame.transform.rotozoom(image, -angle, 1)
        px, py = at(*spot)
        center = px * canvas.scale + offset.x, py * canvas.scale + offset.y
        canvas.surface.blit(rotated, rotated.get_rect(center=center))

    def on_body(px: float, py: float) -> tuple[float, float]:
        """Leva um ponto do corpo para onde ele está depois de girar e achatar."""
        point = pygame.Vector2((px - 262) / squash, (py - 396) * squash).rotate(roll)
        return 262 + point.x, 396 + drop + point.y

    swing = math.cos(2 * math.pi * (phase - 0.05)) * stride
    part("walkArm", (30, 20), on_body(424, 262), 30 * swing + roll, 210)
    leg(phase + 0.5, 284, FAR_SIDE)
    leg(phase, 238, theme.RED)
    part("walkBody", (262, 396), (262, 396 + drop), roll)
    # A folha chega um pouco depois do corpo, como uma antena.
    late = 7 * math.sin(4 * math.pi * (phase - 0.13)) * stride
    part("walkCrown", (280, 96), on_body(280, 96), roll + late)
    part("walkArm", (30, 20), on_body(100, 258), -34 * swing + roll + 8, 236)
