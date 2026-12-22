"""Leitura do roteiro em shared/content/story.json."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from worklife.paths import SHARED


@dataclass(frozen=True)
class Message:
    headline: str
    body: tuple[str, ...]
    eyebrow: str | None = None
    reaction: str = ""


@dataclass(frozen=True)
class Option:
    text: str
    correct: bool


@dataclass(frozen=True)
class Outcome:
    headline: str
    message: str
    contrast: str | None
    intro: str
    conclusion: str | None


@dataclass(frozen=True)
class Chapter:
    id: str
    month: str
    topic: str
    background: str
    accent: str
    tint: str
    headline: str
    body: tuple[str, ...]
    options: tuple[Option, ...]
    case_name: str
    case_facts: tuple[str, ...]
    correct: Outcome
    wrong: Outcome

    def outcome(self, choice: int) -> Outcome:
        return self.correct if self.options[choice].correct else self.wrong


@dataclass(frozen=True)
class Story:
    title: str
    studio: dict[str, str]
    academy: dict[str, str]
    premise: Message
    question: str
    lesson: str
    chapters: tuple[Chapter, ...]
    endings: tuple[Message, ...]  # um para cada quantidade de acertos
    credits: Message
    credits_with_mistakes: Message
    team: tuple[str, ...]  # quem fez o jogo, na tela de créditos
    challenge: str  # desafio da Academy em que o jogo nasceu
    ui: dict[str, str]


def _message(data: dict) -> Message:
    return Message(
        data["headline"], tuple(data["body"]), data.get("eyebrow"), data.get("reaction", "")
    )


def _chapter(data: dict) -> Chapter:
    return Chapter(
        id=data["id"],
        month=data["month"],
        topic=data["topic"],
        background=data["background"],
        accent=data["accent"],
        tint=data["tint"],
        headline=data["headline"],
        body=tuple(data["body"]),
        options=tuple(Option(**option) for option in data["options"]),
        case_name=data["case"]["name"],
        case_facts=tuple(data["case"]["facts"]),
        correct=Outcome(**data["correct"]),
        wrong=Outcome(**data["wrong"]),
    )


def load_story(path: Path = SHARED / "content" / "story.json") -> Story:
    data = json.loads(path.read_text(encoding="utf-8"))
    return Story(
        title=data["title"],
        studio=data["studio"],
        academy=data["academy"],
        premise=_message(data["premise"]),
        question=data["question"],
        lesson=data["lesson"],
        chapters=tuple(_chapter(chapter) for chapter in data["chapters"]),
        endings=tuple(_message(ending) for ending in data["endings"]),
        credits=_message(data["credits"]),
        credits_with_mistakes=_message(data["creditsWithMistakes"]),
        team=tuple(data["team"]),
        challenge=data["challenge"],
        ui=data["ui"],
    )
