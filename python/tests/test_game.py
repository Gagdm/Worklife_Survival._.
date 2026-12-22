import pygame
import pytest

from worklife.app import Game
from worklife.canvas import Canvas, _wrap
from worklife.flow import Step
from worklife.scenes.facade import SETTINGS, FacadeScene

FRAME = 1 / 20


@pytest.fixture(params=[(1280, 800), (800, 500), (1920, 1080), (900, 900)], ids=str)
def game(request):
    pygame.init()
    return Game(request.param)


def run(game: Game, seconds: float) -> None:
    for _ in range(round(seconds / FRAME)):
        game.update(FRAME)
        game.draw()


def click(game: Game, index: int) -> None:
    """Clica de verdade no centro do botão, em pixels da janela."""
    rect = game.scene.controls.buttons[index].rect
    scale = game.canvas.scale
    position = round(rect.centerx * scale), round(rect.centery * scale)
    assert game.canvas.surface.get_rect().collidepoint(position), "botão fora da tela"
    for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        game.handle(pygame.Event(kind, pos=position, button=1))


@pytest.mark.parametrize("choice", [0, 1])
def test_full_playthrough(game, choice):
    run(game, 11)
    assert game.flow.step is Step.TITLE
    run(game, 7)
    click(game, 0)
    run(game, 3.5)
    assert game.flow.step is Step.PREMISE
    run(game, 2.5)
    click(game, 0)
    for chapter in range(4):
        assert (game.flow.step, game.flow.chapter) == (Step.BRIEFING, chapter)
        run(game, 1)
        click(game, 0)
        run(game, 0.5)
        click(game, choice)
        assert game.flow.step is Step.OUTCOME
        run(game, 1)
        click(game, 0)
        while game.flow.step in {Step.WALK, Step.LEAVE}:
            run(game, FRAME)
    assert game.flow.step is Step.ENDING
    run(game, 1)
    click(game, 0)
    run(game, 0.5)
    click(game, 0)
    assert game.flow.step is Step.TITLE


def test_pause_menu_freezes_restarts_and_goes_home(game):
    while game.flow.step is not Step.PREMISE:
        game.advance()
    run(game, 0.5)
    game.handle(pygame.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    frozen = game.scene.time
    run(game, 0.5)
    assert game.menu and game.scene.time == frozen

    game.menu.controls.buttons[3].action()
    assert game.audio.muted
    game.menu.controls.buttons[1].action()
    assert game.menu is None and game.flow.step is Step.PREMISE and game.scene.time == 0

    game.toggle_pause()
    game.draw()
    game.menu.controls.buttons[2].action()
    assert game.menu is None and game.flow.step is Step.TITLE
    run(game, 7)
    game.scene.controls.buttons[0].action()
    run(game, 4)
    assert game.flow.step is Step.PREMISE


def test_tap_skips_the_splash(game):
    tap = pygame.Event(pygame.MOUSEBUTTONUP, pos=(10, 10), button=1)
    game.handle(tap)
    assert game.flow.step is Step.ACADEMY
    game.handle(tap)
    assert game.flow.step is Step.TITLE


def test_keyboard_answers_the_question(game):
    while game.flow.step is not Step.QUESTION:
        game.advance()
    run(game, 0.2)
    game.handle(pygame.Event(pygame.KEYDOWN, key=pygame.K_b))
    assert (game.flow.step, game.flow.choice) == (Step.OUTCOME, game.flow.order[1])


@pytest.mark.parametrize("score", range(5))
def test_ending_follows_the_score(score):
    pygame.init()
    game = Game((1280, 800))
    for chapter in game.story.chapters:
        while game.flow.step is not Step.QUESTION:
            game.advance()
        right = next(i for i, option in enumerate(chapter.options) if option.correct)
        game.choose(right if game.flow.chapter < score else 1 - right)
        run(game, 1)
    while game.flow.step is not Step.ENDING:
        game.advance()
    assert sum(game.results) == score
    assert game.scene.message is game.story.endings[score]
    run(game, 4)
    game.advance()
    perfect = game.scene.message is game.story.credits
    assert perfect == (score == 4)


def test_lines_are_balanced_without_loose_words() -> None:
    canvas = Canvas(pygame.Surface((1280, 800)))
    text = "A mensagem chegou às pessoas certas e o público amou."
    lines = _wrap(text, 260, "bold", canvas.px(21), True)
    assert " ".join(lines) == text
    assert lines[-1].endswith("o público amou.")
    assert not any(line.endswith(" e") for line in lines)


def test_settings_show_the_credits():
    pygame.init()
    game = Game((1280, 800))
    while game.flow.step is not Step.TITLE:
        game.advance()
    game.open_settings()
    game.draw()
    game.menu.controls.buttons[2].action()
    game.draw()
    assert game.menu.credits
    game.menu.controls.buttons[0].action()
    game.draw()
    assert not game.menu.credits
    game.menu.controls.buttons[0].action()
    assert (game.menu, game.flow.step) == (None, Step.FALL)


@pytest.mark.parametrize("size", [(1280, 800), (1000, 700), (1400, 600), (900, 900), (2400, 900)])
def test_title_stays_clear_of_the_settings_button(size):
    pygame.init()
    game = Game(size)
    canvas = game.canvas
    letters = FacadeScene(game).title_size(canvas)
    width = canvas.text_size(game.story.title, letters, "display")[0] + letters * 0.13
    assert (canvas.width - width) / 2 > SETTINGS.right + 15


def test_graphics_card_moves_the_rooms_during_the_walk():
    """O cenário anda sem arredondar. Com o menu aberto, a imagem volta a ser uma só."""
    pygame.init()
    game = Game()
    game.flow.step = Step.WALK
    game.flow.choices = [0]
    game._enter_step()
    game._previous = None
    game.scene.time = 1.7
    game.draw()
    rooms = game._layers
    assert len(rooms) == 2
    assert rooms[1][2] - rooms[0][2] == pytest.approx(game.canvas.surface.get_width())
    game.screen.present(rooms)
    game.toggle_pause()
    game.draw()
    assert game._layers is None
