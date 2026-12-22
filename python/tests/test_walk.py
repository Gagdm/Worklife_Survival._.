import pytest

from worklife.adinha import CYCLE, STANCE, blink, foot_position
from worklife.motion import Gait, bounce
from worklife.screen import FRAME_RATE, FastWalk, Pace, Phase, Quality


@pytest.mark.parametrize("stride", [0.4, 1])
def test_planted_foot_does_not_slide(stride):
    """No apoio, o pé recua exatamente o que o corpo avança."""
    step = 0.01
    phase = 0.0
    while phase + step < STANCE:
        moved = foot_position(phase, stride)[0] - foot_position(phase + step, stride)[0]
        assert moved / 390 == pytest.approx(CYCLE * stride * step)
        phase += step


def test_foot_path_has_no_jumps():
    samples = [foot_position(index / 500, 1) for index in range(501)]
    for before, after in zip(samples, samples[1:]):
        assert abs(before[0] - after[0]) < 3
        assert abs(before[1] - after[1]) < 2


def test_gait_covers_the_distance_and_stops_smoothly():
    gait = Gait(distance=1280, duration=3.5, cycle=200, start=0.5)
    assert gait.at(0)[0] == 0
    assert gait.at(4)[0] == pytest.approx(1280)
    assert gait.at(10)[0] == pytest.approx(1280)
    first = gait.at(0.52)[0]
    middle = gait.at(2.02)[0] - gait.at(2.0)[0]
    assert first < middle / 4


def test_blink_is_gradual():
    """Nenhum quadro salta mais que um terço do caminho."""
    frames = [blink(index / 60) for index in range(660)]
    assert max(frames) == 1
    assert all(abs(after - before) < 0.34 for before, after in zip(frames, frames[1:]))


def test_walk_ends_with_the_feet_together():
    gait = Gait(distance=1280, duration=5.2, cycle=CYCLE * 250)
    phase, stride = gait.at(5.2)[1:]
    assert (phase * 2) % 1 == pytest.approx(0.5)  # para com um pé ao lado do outro
    assert stride < 0.5


def test_frame_time_is_steady():
    """O relógio oscila, o movimento não, e o total continua certo."""
    pace = Pace()
    elapsed = [0.0148 if index % 2 else 0.0186 for index in range(600)]
    steps = [pace.step(value) for value in elapsed]
    assert max(steps[60:]) - min(steps[60:]) < 0.001
    assert sum(steps) == pytest.approx(sum(elapsed), abs=0.02)
    assert pace.step(2) == 0.05


def test_letters_never_sink():
    """As letras da abertura param na linha do mar, sem passar dela."""
    heights = [bounce(step / 200) for step in range(201)]
    assert max(heights) == heights[-1] == 1


def test_resolution_drops_only_when_frames_are_late():
    quality = Quality()
    for _ in range(300):
        assert quality.step(0.012, 1) == 1
    current = 1
    for _ in range(quality.WINDOW * 6):
        current = quality.step(0.022 * current**2, current)
    assert 0.7 < current < 0.9


def test_resolution_returns_when_the_computer_gets_faster():
    """Ligado na tomada, o mesmo trecho custa a metade. Uma cena leve não conta."""

    def play(quality, scene, cost, current):
        for _ in range(quality.WINDOW):
            wanted = quality.step(cost * current**2, current, (scene,))
        return wanted

    quality = Quality()
    quality.learn_heaviest(0.026, 1)
    assert play(quality, "walk", 0.010, 0.7) == 0.7
    assert play(quality, "menu", 0.003, 0.7) == 0.7
    assert play(quality, "walk", 0.011, 0.7) == 0.7
    current = play(quality, "menu", 0.003, 0.7)
    assert play(quality, "walk", 0.005, current) > 0.95
    assert play(quality, "menu", 0.0015, 1) == 1


def test_resolution_change_is_not_a_faster_computer():
    """Parte do custo não depende dos pixels, então só vale comparar resoluções iguais."""
    quality = Quality()
    quality.learn_heaviest(0.013, 0.7)
    for current in (0.55, 0.7, 0.85, 0.7, 0.55):
        for _ in range(quality.WINDOW):
            assert quality.step(0.006 + 0.004 * current**2, current, ("walk",)) == current
        quality.step(0.001, current, ("menu",))


def test_delivery_moves_only_when_the_wait_keeps_alternating():
    """Um quadro lento muda a espera uma vez. Na virada da tela ela alterna sem parar."""
    phase = Phase()
    steady = [0.0001] * 30 + [0.008] + [0.0001] * 30
    assert not any(phase.is_uneven(wait) for wait in steady)
    assert any(phase.is_uneven(wait) for wait in [0.0012, 0.0012, 0.0001, 0.0001] * 5)


def test_walk_follows_a_fast_screen_only_while_it_keeps_up():
    """Se a tela informa 120 Hz e entrega 60, a caminhada volta ao ritmo normal."""
    fast = FastWalk(120)
    assert fast.rate(False, 0) == FRAME_RATE
    assert {fast.rate(True, index / 120) for index in range(200)} == {120}
    fast.rate(False, 2)
    rates = [fast.rate(True, 3 + index / 60) for index in range(200)]
    assert rates[0] == 120 and set(rates[40:]) == {FRAME_RATE}
    fast.rate(False, 9)
    assert fast.rate(True, 10) == 120
    assert FastWalk(0).rate(True, 0) == FRAME_RATE
