"""Atalho para abrir o jogo: `python main.py`."""

import sys

SETUP = """
O jogo precisa do pygame-ce, e este Python ({python}) não tem o pacote.
Na pasta python/, rode:

    python3 -m venv .venv
    source .venv/bin/activate   # no Windows: .venv\\Scripts\\activate
    pip install -r requirements.txt
    python main.py

No VS Code, escolha o .venv em "Python: Select Interpreter".
"""


def has_pygame_ce() -> bool:
    """O pygame comum tem o mesmo nome, mas não tem tudo o que o jogo usa."""
    try:
        import pygame
    except ModuleNotFoundError:
        return False
    return getattr(pygame, "IS_CE", False)


if __name__ == "__main__":
    if not has_pygame_ce():
        sys.exit(SETUP.format(python=sys.executable))

    from worklife.app import main

    main()
