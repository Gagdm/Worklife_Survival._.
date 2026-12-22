import SwiftUI

/// Resultado da escolha.
///
/// À esquerda, a adinha conta no balão o que aconteceu. À direita, o caso real
/// vem em uma página de jornal, com título, fatos em lista e o aprendizado em
/// destaque. A sala do mês continua ao fundo.
struct OutcomeView: View {
    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.interfaceScale) private var scale
    @State private var clock = SceneClock()
    @State private var isVisible = false
    // Guardados na entrada, porque a escolha é apagada durante a saída da tela.
    @State private var chapter: Story.Chapter?
    @State private var choice = 0
    let stage: Stage

    private var split: CGFloat { max(stage.size.width * 0.41, stage.insets.leading + 250) }

    /// O centro desconta a área da câmera do iPhone, que fica à esquerda.
    private var leading: CGFloat { stage.insets.leading * 0.6 }
    private var feet: CGPoint { CGPoint(x: (split + leading) / 2, y: stage.ground) }

    var body: some View {
        ZStack {
            if let chapter {
                let isCorrect = chapter.options[choice].correct
                let outcome = chapter.outcome(for: choice)
                // A próxima sala espera escondida atrás desta, já na placa de vídeo.
                if let next = game.nextChapter { Backdrop(name: next.background, stage: stage) }
                Backdrop(name: chapter.background, stage: stage)
                // A sala perde a luz quando a escolha não ajuda.
                Theme.dusk.opacity(isCorrect || !isVisible ? 0 : 0.34)
                    .animation(.easeOut(duration: 0.5), value: isVisible)
                    .accessibilityHidden(true)
                LightView(feet: feet, stage: stage, glow: isCorrect ? 0.62 : 0.3).equatable()
                HStack(spacing: 0) {
                    reaction(outcome, isCorrect: isCorrect)
                        .frame(width: split)
                    page(chapter, outcome, isCorrect: isCorrect)
                        .padding(.top, max(26 * scale, stage.insets.top))
                        .padding(.bottom, max(44 * scale, stage.insets.bottom))
                        .padding(.trailing, max(40 * scale, stage.insets.trailing))
                        .offset(x: isVisible || reduceMotion ? 0 : 90)
                        .animation(.spring(duration: 0.6, bounce: 0.25).delay(0.1), value: isVisible)
                }
                .sensoryFeedback(isCorrect ? .success : .error, trigger: isVisible)
            }
        }
        .onAppear {
            chapter = game.chapter
            choice = game.flow.choice ?? 0
            game.audio.play(game.chapter.options[choice].correct ? .correct : .wrong)
            isVisible = true
        }
    }

    // MARK: - Reação

    private func reaction(_ outcome: Story.Outcome, isCorrect: Bool) -> some View {
        let height = stage.adinhaHeight
        let mouth = CGPoint(x: feet.x + 6 * scale, y: feet.y - height - 4 * scale)
        let width = split - leading - 60 * scale
        let bottom = mouth.y - 32 * scale
        // O balão começa abaixo do botão de pausa e do placar.
        let top = stage.controlInset.height + (Theme.buttonHeight + 6) * scale
        return ZStack {
            SceneTimeline(clock: clock) { time in
                let moving = reduceMotion ? 0 : time
                let hop = isCorrect && moving < 2.42 ? 0.1 * height * abs(sin(moving * 5.2)) : 0
                let shiver = !isCorrect && moving < 0.8 ? sin(moving * 30) * 3 : 0
                ZStack {
                    AdinhaShadow(feet: feet, height: height, lift: hop)
                    AdinhaView.idle(
                        isCorrect ? .happy : .despair,
                        feet: CGPoint(x: feet.x + shiver, y: feet.y - hop), height: height, time: moving
                    )
                    if isCorrect, !reduceMotion { Confetti(time: time) }
                }
            }
            VStack(spacing: 6 * scale) {
                BalancedLines { Text(outcome.headline.typeset) }
                    .gameFont(.display, isCorrect ? 44 : 29)
                    .foregroundStyle(Theme.ink)
                    .accessibilityAddTraits(.isHeader)
                BalancedLines { Text(outcome.message.typeset) }
                    .gameFont(.bold, 21)
                    .foregroundStyle(Theme.secondary)
            }
            .multilineTextAlignment(.center)
            .minimumScaleFactor(0.6)
            .padding(.horizontal, 34 * scale)
            .padding(.vertical, 24 * scale)
            .frame(maxWidth: width)
            .background { BalloonBackground(tip: mouth, side: .bottom) }
            .frame(width: width, height: max(60, bottom - top), alignment: .bottom)
            .position(x: feet.x, y: (top + bottom) / 2)
            .modifier(Appearing(order: -2, isVisible: isVisible))
        }
    }

    // MARK: - Jornal

    /// Folha de jornal com o caso real, do tamanho do conteúdo.
    private func page(_ chapter: Story.Chapter, _ outcome: Story.Outcome, isCorrect: Bool) -> some View {
        // A letra diminui um pouco, até uns 12 pt, antes de precisar de rolagem.
        let sizes = [22.0, 20.5, 19, 18, 16.5, 15].filter { $0 * scale >= 11.8 }
        return ViewThatFits(in: .vertical) {
            ForEach(sizes, id: \.self) { size in
                details(chapter, outcome, isCorrect: isCorrect, size: size)
            }
            ScrollView { details(chapter, outcome, isCorrect: isCorrect, size: 20) }
                .contentMargins(.bottom, 40 * scale, for: .scrollContent)
                .mask { softEdges }
                .padding(.bottom, 22 * scale)
                .scrollIndicatorsFlash(onAppear: true)
        }
        .padding(.bottom, 46 * scale) // espaço para o botão e a folhinha dele
        .background { paper }
        .overlay(alignment: .bottomTrailing) {
            ActionButton(title: game.story.ui.continue) {
                game.audio.play(.tap)
                game.advance()
            }
            .offset(x: -30 * scale, y: 24 * scale)
        }
        .frame(maxHeight: .infinity)
    }

    /// Ao rolar, o texto some aos poucos nas bordas, sem linhas cortadas ao meio.
    private var softEdges: some View {
        VStack(spacing: 0) {
            LinearGradient(colors: [.clear, .black], startPoint: .top, endPoint: .bottom)
                .frame(height: 26 * scale)
            Color.black
            LinearGradient(colors: [.black, .clear], startPoint: .top, endPoint: .bottom)
                .frame(height: 54 * scale)
        }
    }

    /// Uma segunda folha torta atrás dá volume sem precisar de sombra.
    private var paper: some View {
        let line = Theme.outline * scale
        return ZStack {
            Rectangle()
                .fill(Theme.newsprint)
                .overlay(Theme.ink.opacity(0.14))
                .border(Theme.ink, width: line)
                .padding(-7 * scale)
                .rotationEffect(.degrees(1.2))
            Rectangle().fill(Theme.newsprint)
            Rectangle().strokeBorder(Theme.ink, lineWidth: line).padding(-line)
        }
        .accessibilityHidden(true)
    }

    private func details(
        _ chapter: Story.Chapter, _ outcome: Story.Outcome, isCorrect: Bool, size: CGFloat
    ) -> some View {
        let accent = Color(hex: chapter.accent)
        return VStack(alignment: .leading, spacing: 10 * scale) {
            header(chapter.topic, accent: accent)
            Text(chapter.case.name)
                .gameFont(.display, size * 1.8)
                .accessibilityAddTraits(.isHeader)
                .modifier(Appearing(order: 0, isVisible: isVisible))
            if let contrast = outcome.contrast {
                Text(contrast.typeset)
                    .gameFont(.bold, size + 1)
                    .modifier(Appearing(order: 1, isVisible: isVisible))
            }
            Text(outcome.intro.typeset)
                .foregroundStyle(Theme.secondary)
                .modifier(Appearing(order: 2, isVisible: isVisible))
            ForEach(Array(chapter.case.facts.enumerated()), id: \.offset) { index, fact in
                HStack(alignment: .firstTextBaseline, spacing: 14 * scale) {
                    Capsule()
                        .fill(accent)
                        .frame(width: 14 * scale, height: 5 * scale)
                        .offset(y: -size * 0.3 * scale)
                    Text(fact.typeset)
                }
                .accessibilityElement(children: .combine)
                .modifier(Appearing(order: 3 + index, isVisible: isVisible))
            }
            if let conclusion = outcome.conclusion {
                Text(conclusion.typeset)
                    .gameFont(.bold, size)
                    .modifier(Appearing(order: 7, isVisible: isVisible))
            }
            if !isCorrect {
                VStack(alignment: .leading, spacing: 3 * scale) {
                    Text(game.story.ui.learned)
                        .gameFont(.bold, 17)
                        .foregroundStyle(accent)
                    Text(game.story.lesson.typeset).gameFont(.bold, size)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(16 * scale)
                .background(Color(hex: chapter.tint), in: .rect(cornerRadius: 8 * scale))
                .modifier(Appearing(order: 8, isVisible: isVisible))
            }
        }
        .gameFont(.medium, size)
        .foregroundStyle(Theme.ink)
        .fixedSize(horizontal: false, vertical: true)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 34 * scale)
        .padding(.top, 26 * scale)
        .padding(.bottom, 14 * scale)
    }

    /// Tarja do assunto entre dois fios, como em um jornal.
    private func header(_ topic: String, accent: Color) -> some View {
        VStack(spacing: 6 * scale) {
            Theme.ink.frame(height: 3 * scale)
            HStack {
                Text(game.story.ui.case.uppercased())
                    .gameFont(.display, 18)
                    .foregroundStyle(accent)
                Spacer()
                Text(topic).gameFont(.bold, 17)
            }
            .lineLimit(1)
            Theme.ink.frame(height: 1.5 * scale)
        }
    }
}

/// Cada bloco de texto entra um pouco depois do anterior.
private struct Appearing: ViewModifier {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    let order: Int
    let isVisible: Bool

    func body(content: Content) -> some View {
        content
            .opacity(isVisible ? 1 : 0)
            .offset(y: isVisible || reduceMotion ? 0 : 14)
            .animation(.easeOut(duration: 0.4).delay(0.35 + Double(order) * 0.12), value: isVisible)
    }
}

private struct Confetti: View {
    private struct Piece {
        let x, delay, speed, phase: Double
        let color: Color
    }

    private static let colors: [Color] = [
        Theme.amber, Theme.leaf, Theme.red, Color(64, 156, 255), Color(175, 110, 220),
    ]
    // Distribuição fixa pela razão áurea: parece aleatória e nunca se agrupa.
    private static let pieces = (0..<44).map { index in
        func spread(_ factor: Double) -> Double {
            (Double(index + 1) * factor).truncatingRemainder(dividingBy: 1)
        }
        return Piece(
            x: spread(0.618), delay: spread(0.755), speed: 0.6 + spread(0.569) * 0.6,
            phase: spread(0.414), color: colors[index % colors.count]
        )
    }

    let time: Double

    var body: some View {
        Canvas { context, size in
            for piece in Self.pieces {
                let elapsed = time - piece.delay * 0.9
                guard elapsed > 0 else { continue }
                let y = -20 + elapsed * piece.speed * size.height * 0.4
                let fade = 1 - Motion.progress(y, from: size.height * 0.6, lasting: size.height * 0.25)
                guard fade > 0 else { continue }
                let x = piece.x * size.width + sin(elapsed * 3 + piece.phase * 6) * 12
                let width = 3 + 7 * abs(cos(elapsed * 5 + piece.phase * 6))
                context.fill(
                    Path(roundedRect: CGRect(x: x, y: y, width: width, height: 7), cornerRadius: 2),
                    with: .color(piece.color.opacity(fade))
                )
            }
        }
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }
}
