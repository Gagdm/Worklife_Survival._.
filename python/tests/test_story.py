from worklife.paths import SHARED
from worklife.story import load_story


def test_every_chapter_is_complete():
    story = load_story()
    assert [chapter.id for chapter in story.chapters] == [
        "project",
        "product",
        "marketing",
        "business",
    ]
    for chapter in story.chapters:
        assert len(chapter.options) == 2
        assert sum(option.correct for option in chapter.options) == 1
        assert chapter.case_facts
        assert (SHARED / "images" / "backgrounds" / f"{chapter.background}.webp").exists()


def test_chapters_do_not_repeat_text():
    """Na primeira versão, o mês de marketing mostrava os textos do primeiro mês."""
    chapters = load_story().chapters
    assert len({chapter.headline for chapter in chapters}) == len(chapters)
    assert len({option.text for chapter in chapters for option in chapter.options}) == 8


def test_outcome_follows_the_choice():
    chapter = load_story().chapters[0]
    assert chapter.outcome(0) is chapter.wrong
    assert chapter.outcome(1) is chapter.correct
