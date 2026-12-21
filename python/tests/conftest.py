import os

# Permite testar sem tela e sem placa de som, inclusive no GitHub Actions.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
