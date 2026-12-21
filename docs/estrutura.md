# Por que o repositório é organizado assim

## A decisão

Um único repositório (*monorepo*), com uma pasta por plataforma e uma pasta com o que é comum.

```
Worklife_Survival/
├── shared/                 o que as duas versões leem
│   ├── content/story.json  roteiro: textos, opções, casos reais e cores
│   ├── images/
│   └── audio/
├── python/
│   ├── main.py
│   ├── worklife/
│   │   ├── flow.py         ordem das telas, sem pygame
│   │   ├── story.py        leitura do roteiro
│   │   ├── canvas.py, ui.py, adinha.py    desenho
│   │   └── scenes/         um arquivo por momento do jogo
│   └── tests/
├── ios/
│   ├── WorklifeSurvival.xcodeproj
│   ├── WorklifeSurvival/
│   │   ├── Model/          GameFlow e Story, iguais em ideia aos do Python
│   │   ├── Components/     personagem, botões e balão
│   │   ├── Scenes/         uma view por momento do jogo
│   │   └── Support/        tempo, sons e acesso à pasta shared
│   ├── WorklifeSurvivalTests/
│   └── WorklifeSurvivalUITests/
├── design/                 arte original
├── tools/                  gera shared/ a partir de design/
└── .github/workflows/      testes automáticos de cada plataforma
```

## As opções consideradas

| Opção | Vantagem | Problema neste projeto |
| --- | --- | --- |
| Dois repositórios | Cada um fica pequeno | Imagens e textos duplicados, que logo ficam diferentes |
| Uma branch por versão | Parece simples no começo | As branches nunca se juntam e cada correção é feita duas vezes |
| Submódulo com os recursos | Evita a duplicação | Mais passos para clonar e atualizar, pouco ganho para um time pequeno |
| **Monorepo** | Uma mudança vale para os dois jogos no mesmo commit | O clone traz as duas versões |

O monorepo passa a valer menos a pena se cada versão ganhar um time próprio, com calendário próprio.
Nesse caso, `python/` e `ios/` já são independentes e podem ser separadas.

## O que é compartilhado e o que não é

**Compartilhado:** conteúdo. Corrigir uma frase em `story.json` corrige os dois jogos.

**Separado:** código. Python e Swift desenham a tela de formas muito diferentes, e tentar unir as duas
criaria uma camada difícil de manter. Elas repetem apenas uma regra pequena, a ordem das telas
(`flow.py` e `GameFlow.swift`), e os dois lados têm testes para ela.

O Xcode copia `shared/` para dentro do app como referência de pasta (a pasta azul no navegador do
projeto), então não existe uma segunda cópia das imagens.

## Como as pastas ajudam no dia a dia

- **Regra separada do desenho.** Dá para testar a ordem das telas sem abrir janela nem simulador.
- **Uma cena por arquivo.** Mexer na tela inicial não encosta na tela de resultado.
- **Testes por pasta.** Uma mudança só no Python não gasta tempo compilando o app, e vice-versa.
- **Arte original fora do jogo.** Os arquivos grandes ficam em `design/`; o jogo carrega a versão leve.

## Trabalhando em equipe

- `main` sempre funciona. Cada mudança nasce em uma branch curta, como `feat/tela-final`.
- Commits pequenos, no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/):
  `feat(ios): ...`, `fix(python): ...`, `docs: ...`. O nome entre parênteses mostra a versão afetada.

## Decisões de design

- **Fontes.** O iOS usa a SF Pro Rounded, do sistema. A licença da San Francisco não permite
  distribuí-la em um jogo para outras plataformas, então o Python usa a Nunito, que tem o mesmo desenho
  arredondado e licença aberta.
- **Aberturas.** A tela de lançamento do iOS é só branca, como pede a HIG, e as animações vêm depois
  dela. Um toque pula cada uma.
- **Tamanho dos controles.** Os botões do iOS têm pelo menos 44 pt.
- **Acessibilidade.** No iOS, o jogo respeita Reduzir Movimento, o tamanho de texto do sistema, o
  VoiceOver e o modo silencioso.
