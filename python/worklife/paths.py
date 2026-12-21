"""Localização dos arquivos usados pelo jogo."""

from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
RESOURCES = PACKAGE / "resources"
# Arte, áudio e textos são os mesmos da versão iOS.
SHARED = PACKAGE.parent.parent / "shared"
