# Worklife Survival

Joguinho sobre as decisões do dia a dia no trabalho, estrelado pela Adinha. Nasceu no
*Challenge #1 – How to play: Innovation*, da Apple Developer Academy 26–27.

| Versão | Tecnologia | Pasta |
| --- | --- | --- |
| Computador | Python e pygame | [`python/`](python) |
| iPhone e iPad | Swift e SwiftUI | [`ios/`](ios) |

## Como rodar

**Python** (3.9 ou mais novo, como o que já vem no Mac)

```bash
cd python
python3 -m venv .venv
source .venv/bin/activate   # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

`Esc` abre o menu, `F11` alterna a tela cheia e as respostas também funcionam com `A` e `B`.

**iOS** (Xcode 16 ou mais novo, iOS 17 ou mais novo)

Abra `ios/WorklifeSurvival.xcodeproj`, escolha um simulador e aperte `Cmd + R`. Para rodar em um
aparelho, selecione o seu time em *Signing & Capabilities*.

## Estrutura

```
shared/    textos, imagens e sons usados pelas duas versões
python/    jogo em pygame
ios/       projeto do Xcode
design/    arte original, que não vai para dentro do jogo
tools/     script que gera os arquivos de shared/ a partir de design/
docs/      decisões do projeto
```

O motivo dessa divisão está em [docs/estrutura.md](docs/estrutura.md).

## Testes

```bash
cd python && pip install pytest && pytest
```

No Xcode, use `Cmd + U`. O teste de interface joga uma partida inteira e guarda uma imagem de cada
tela. No GitHub, cada versão só é testada quando ela ou a pasta `shared/` muda.
