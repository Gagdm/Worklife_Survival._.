import pytest

from worklife.adinha import CYCLE, STANCE, blink, foot_position
from worklife.app import steady
from worklife.motion import Gait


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
    assert steady(0.0155) == steady(0.0178) == pytest.approx(1 / 60)
    assert steady(0.0333) == pytest.approx(1 / 30)
    assert steady(2) == 0.05
