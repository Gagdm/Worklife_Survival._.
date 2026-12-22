import random
from collections import Counter

from worklife.flow import GameFlow, Step


def play_until(flow: GameFlow, step: Step) -> None:
    for _ in range(20):
        if flow.step is step:
            return
        flow.advance()
    raise AssertionError(f"não chegou em {step}")


def test_opening_order():
    flow = GameFlow(4)
    seen = [flow.step]
    while flow.step is not Step.QUESTION:
        flow.advance()
        seen.append(flow.step)
    assert seen == [
        Step.STUDIO,
        Step.ACADEMY,
        Step.TITLE,
        Step.FALL,
        Step.PREMISE,
        Step.BRIEFING,
        Step.QUESTION,
    ]


def test_question_waits_for_an_answer():
    flow = GameFlow(4)
    play_until(flow, Step.QUESTION)
    flow.advance()
    assert flow.step is Step.QUESTION
    flow.choose(1)
    assert (flow.step, flow.choice) == (Step.OUTCOME, 1)


def test_choice_is_ignored_outside_the_question():
    flow = GameFlow(4)
    flow.choose(0)
    assert (flow.step, flow.choice) == (Step.STUDIO, None)


def test_goes_through_every_chapter_and_ends():
    flow = GameFlow(4)
    for chapter in range(4):
        play_until(flow, Step.QUESTION)
        assert flow.chapter == chapter
        flow.choose(0)
        flow.advance()
        assert flow.step is (Step.LEAVE if chapter == 3 else Step.WALK)
    flow.advance()
    assert flow.step is Step.ENDING
    flow.advance()
    assert flow.step is Step.CREDITS


def test_replay_skips_the_splash_screens():
    flow = GameFlow(1)
    play_until(flow, Step.QUESTION)
    flow.choose(0)
    play_until(flow, Step.CREDITS)
    flow.advance()
    assert (flow.step, flow.chapter, flow.choice) == (Step.TITLE, 0, None)
    assert flow.choices == []


def test_remembers_every_choice():
    flow = GameFlow(4)
    for option in (1, 0, 0, 1):
        play_until(flow, Step.QUESTION)
        flow.choose(option)
    assert flow.choices == [1, 0, 0, 1]


def play(flow):
    """Joga uma partida e diz em quais meses a ordem do roteiro apareceu invertida."""
    swapped = []
    while flow.step is not Step.LEAVE:
        if flow.step is Step.QUESTION:
            assert sorted(flow.order) == [0, 1]
            swapped.append(flow.order == (1, 0))
            flow.choose(0)
        else:
            flow.advance()
    return tuple(swapped)


def test_every_option_order_can_happen():
    """São 16 sequências em quatro meses. Todas aparecem, com a mesma frequência."""
    random.seed(7)
    seen = Counter(play(GameFlow(4)) for _ in range(3200))
    assert len(seen) == 16
    assert min(seen.values()) > 140 and max(seen.values()) < 260


def test_next_game_never_repeats_the_order():
    flow = GameFlow(4)
    previous = play(flow)
    for _ in range(200):
        flow.restart()
        current = play(flow)
        assert current != previous
        previous = current
