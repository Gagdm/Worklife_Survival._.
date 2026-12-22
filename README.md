<p align="center">
  <img src="docs/poster.webp" width="420" alt="Pôster do jogo: a Adinha, uma maçã vermelha, cai de costas entre prédios altos, sob o título Worklife Survival">
</p>

# Worklife Survival

A Adinha conseguiu um novo emprego! Ajude essa maçã a sobreviver aos quatro primeiros meses:
em cada um, ela enfrenta uma situação do dia a dia e você escolhe o que fazer. Acertando ou
errando, a decisão termina em um caso real, como o do Windows 8 ou o da Nokia.

O jogo nasceu no *Challenge #1 – How to play: Innovation*, da Apple Developer Academy 26–27.

| A decisão | O acerto | O erro |
| --- | --- | --- |
| ![Pergunta com as opções A e B](docs/telas/decisao.webp) | ![Adinha comemora ao lado de um caso real](docs/telas/acerto.webp) | ![Adinha chora ao lado de um caso real](docs/telas/erro.webp) |

## Versões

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
design/    arte original e pôster, que não vão para dentro do jogo
tools/     script que gera os arquivos de shared/ a partir de design/
docs/      decisões do projeto e imagens deste README
```

O motivo dessa divisão está em [docs/estrutura.md](docs/estrutura.md).

## Testes

```bash
cd python && pip install pytest && pytest
```

No Xcode, use `Cmd + U`. O teste de interface joga uma partida inteira e guarda uma imagem de cada
tela. No GitHub, cada versão só é testada quando ela ou a pasta `shared/` muda.

## Créditos

Feito pela LGBTarde: Bianca Duarte De Moraes Guerra, Gabriel Alves Gadelha de Melo e Laryssa
Beatrys de Souza Barros.
