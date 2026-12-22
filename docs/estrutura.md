# Por que o repositório é organizado assim

## A decisão

Um único repositório (*monorepo*), com uma pasta por plataforma e uma pasta com o que é comum.

```
Worklife_Survival/
├── shared/                 o que as duas versões leem
│   ├── content/story.json  roteiro: textos, opções, casos reais e cores
│   ├── content/scenery.json  a cidade da tela inicial, em camadas de formas
│   ├── content/fruit.json  o talo com a folha e as maçãs do placar
│   ├── images/
│   ├── fonts/              Titan One, a fonte dos títulos
│   └── audio/
├── python/
│   ├── main.py
│   ├── worklife/
│   │   ├── flow.py         ordem das telas, sem pygame
│   │   ├── story.py        leitura do roteiro
│   │   ├── canvas.py, ui.py, fruit.py, adinha.py, scenery.py    desenho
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

- **Uma receita só.** Botões, balões e placas usam o traço escuro dos óculos da adinha, o creme do
  brilho da maçã e o talo com a folhinha. Os botões são teclas que afundam ao toque, como os da primeira versão.
  A cor diz a função: verde avança, amarelo pausa ou recomeça, vermelho silencia.
- **Talo e folha.** São uma peça só, desenhada em `fruit.json` e usada nos botões e nas maçãs do placar
  das duas versões. A folha nasce na borda do talo, como na adinha. `tools/build_fruit.py` gera o arquivo.
- **Toque no iOS.** No iOS 26, a face dos botões é o Liquid Glass nativo (`glassEffect` interativo), que se
  estica e se ilumina sob o dedo. Do iOS 17 ao 18, que não têm esse material, o botão cede como uma gota e
  um reflexo atravessa a peça.
- **Placar.** As quatro maçãs no topo começam escuras, ganham cor no acerto e ficam amassadas no erro. A
  forma também muda, para não depender só da cor. O final e a reação da adinha seguem o número de acertos
  e ficam em `endings`, no `story.json`.
- **Título e trilha.** `tools/build_title.py` desenha o letreiro de aço da tela inicial, e `tools/build_music.py`
  toca a trilha com gravações livres de instrumentos reais. O cabeçalho dele diz o que baixar.
- **Fontes.** Títulos e botões usam a Titan One nas duas versões. Nos textos, o iOS usa a SF Pro Rounded,
  do sistema. A licença da San Francisco não permite distribuí-la em um jogo para outras plataformas,
  então o Python usa a Nunito, que tem o mesmo desenho arredondado e licença aberta.
- **Cenário em primeiro lugar.** A fala fica baixa, ao lado da adinha, e as respostas ficam no chão da
  sala. O caso real aparece em uma página de jornal sobre a sala do mês.
- **Tela inicial.** A cidade tem oito camadas, que dão profundidade ao zoom da abertura. Com a câmera
  parada, só as nuvens andam, e as copas balançam de leve com o vento. `tools/build_scenery.py` gera `scenery.json` e a
  entrada do mesmo prédio, que aparece na tela final.
- **Resolução.** As imagens saem dos desenhos originais em alta resolução. No Mac, a janela do Python
  usa os pixels reais da tela Retina, em vez de deixar o sistema esticar o jogo.
- **Caminhada.** A fase do passo nasce da distância percorrida, então o pé apoiado não escorrega.
- **Piscada.** As pálpebras são desenhadas pelo jogo e fecham aos poucos, em intervalos desiguais.
- **Aberturas.** A tela de lançamento do iOS é só branca, como pede a HIG, e as animações vêm depois
  dela. Um toque pula cada uma.
- **Ícone.** A adinha piscando (`design/adinha/okays.png`) sobre um fundo laranja liso, em
  1024 × 1024. O sistema gera os tamanhos menores. A janela do Python usa o mesmo desenho.
- **Tamanho dos controles.** Os botões do iOS têm pelo menos 44 pt.
- **Acessibilidade.** No iOS, o jogo respeita Reduzir Movimento, o tamanho de texto do sistema, o
  VoiceOver e o modo silencioso.
