"""Gera shared/content/fruit.json: o talo com a folha e as maçãs do placar.

O talo e a folha são uma peça só, usada nos botões e nas maçãs das duas
versões. Mudar o desenho aqui muda em todos os lugares.

Uso: python tools/build_fruit.py
"""

from __future__ import annotations

import json
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent.parent / "shared" / "content" / "fruit.json"


def curve(start: tuple, bend: tuple, end: tuple, steps: int = 14) -> list:
    """Curva de Bézier com um ponto de controle, sem repetir o último ponto."""
    return [
        tuple(
            (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip(start, bend, end)
        )
        for t in (step / steps for step in range(steps))
    ]


def loop(points: list, steps: int = 8) -> list:
    """Contorno fechado e macio que passa por todos os pontos (Catmull-Rom)."""
    result = []
    count = len(points)
    for index in range(count):
        a, b, c, d = (points[(index + offset) % count] for offset in (-1, 0, 1, 2))
        for step in range(steps):
            t = step / steps
            result.append(
                tuple(
                    0.5
                    * (
                        2 * q
                        + (r - p) * t
                        + (2 * p - 5 * q + 4 * r - s) * t * t
                        + (3 * q - p - 3 * r + s) * t**3
                    )
                    for p, q, r, s in zip(a, b, c, d)
                )
            )
    return result


def tidy(points: list) -> list:
    """Arredonda e deixa todos os contornos no mesmo sentido, o horário."""
    pairs = zip(points, points[1:] + points[:1])
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in pairs)
    ordered = points if area > 0 else points[::-1]
    return [[round(x, 4), round(y, 4)] for x, y in ordered]


# O pé do talo fica em (0, 0). A folha nasce na borda dele, como na adinha: o
# contorno dos dois se junta e nenhum passa por cima do outro.
STEM = [
    *curve((-0.12, 0.16), (-0.13, -0.26), (-0.38, -0.54)),
    *curve((-0.38, -0.54), (-0.4, -0.68), (-0.24, -0.72)),
    *curve((-0.24, -0.72), (-0.1, -0.74), (-0.07, -0.62)),
    *curve((-0.07, -0.62), (0.08, -0.34), (0.1, 0.16)),
]
JOINT = (0.12, -0.24)
TIP = (1.0, -0.8)
LEAF = [*curve(JOINT, (0.22, -0.98), TIP), *curve(TIP, (0.94, -0.12), JOINT)]

# Maçãs do placar, em torno de (0, 0), com 1 de largura.
WHOLE = loop([
    (0, -0.33), (0.2, -0.44), (0.42, -0.36), (0.52, -0.1), (0.44, 0.22), (0.22, 0.46), (0, 0.41),
    (-0.22, 0.46), (-0.44, 0.22), (-0.52, -0.1), (-0.42, -0.36), (-0.2, -0.44),
])  # fmt: skip
# Amassada: afundou de um lado, murchou do outro e perdeu altura.
BRUISED = loop([
    (0, -0.2), (0.15, -0.31), (0.31, -0.24), (0.34, -0.06), (0.45, 0.08), (0.48, 0.28),
    (0.22, 0.46), (0, 0.42), (-0.24, 0.47), (-0.5, 0.3), (-0.56, 0.04), (-0.4, -0.22), (-0.2, -0.3),
])  # fmt: skip
SHINE = loop([(0.24, -0.32), (0.36, -0.24), (0.41, -0.08), (0.33, -0.06), (0.27, -0.18)])
MARKS = [
    loop([(-0.36, 0.02), (-0.2, -0.06), (-0.1, 0.06), (-0.2, 0.18), (-0.36, 0.16)]),
    loop([(0.06, 0.24), (0.2, 0.2), (0.26, 0.3), (0.12, 0.36)]),
]


def main() -> None:
    data = {
        "sprout": {"stem": tidy(STEM), "leaf": tidy(LEAF)},
        "apple": {
            "whole": tidy(WHOLE),
            "bruised": tidy(BRUISED),
            "shine": tidy(SHINE),
            "marks": [tidy(mark) for mark in MARKS],
        },
    }
    OUTPUT.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
