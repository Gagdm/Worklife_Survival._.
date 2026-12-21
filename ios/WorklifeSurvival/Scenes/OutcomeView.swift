import SwiftUI

/// Resultado da escolha.
///
/// À esquerda fica a reação, que é o que a pessoa quer saber primeiro. À
/// direita, o caso real, com título, fatos em lista e aprendizado em destaque.
struct OutcomeView: View {
    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clock = SceneClock()
    @State private var isVisible = false
    // Guardados na entrada, porque a escolha é apagada durante a saída da tela.
    @State private var chapter: Story.Chapter?
    @State private var choice = 0
    let stage: Stage

    private var split: CGFloat { max(stage.size.width * 0.37, stage.insets.leading + 220) }

    var body: some View {
        ZStack {
            if let chapter {
                let isCorrect = chapter.options[choice].correct
                let outcome = chapter.outcome(for: choice)
                Color(hex: chapter.tint)
                HStack(spacing: 0) {
                    reaction(chapter, outcome, isCorrect: isCorrect)
                        .padding(.leading, stage.insets.leading)
                        .frame(width: split)
                    card(chapter, outcome, isCorrect: isCorrect)
                        .padding(.vertical, max(18, stage.insets.bottom))
                        .padding(.trailing, max(20, stage.insets.trailing))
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

    private func reaction(
        _ chapter: Story.Chapter, _ outcome: Story.Outcome, isCorrect: Bool
    ) -> some View {
        let accent = Color(hex: chapter.accent)
        let height = max(116, 250 * stage.unit)
        return VStack(spacing: 6) {
            SceneTimeline(clock: clock) { time in
                let moving = reduceMotion ? 0 : time
                ZStack {
                    Circle()
                        .fill(accent.opacity(0.16))
                        .frame(width: height * 1.5)
                        .scaleEffect(Motion.easeOut(Motion.progress(time, from: 0, lasting: 0.5)))
                    if isCorrect {
                        character(.happy, height: height, time: moving) { time in
                            CGSize(width: 0, height: time < 2.42 ? -0.1 * height * abs(sin(time * 5.2)) : 0)
                        }
                    } else {
                        RainCloud(accent: accent, time: moving, unit: height / 250)
                            .offset(y: -height * 0.82)
                        character(.despair, height: height, time: moving) { time in
                            CGSize(width: time < 0.8 ? sin(time * 30) * 3 : 0, height: 0)
                        }
                    }
                }
            }
            .frame(height: height * 1.55)
            Text(outcome.headline)
                .font(isCorrect ? .largeTitle.weight(.black) : .title2.weight(.black))
                .foregroundStyle(Theme.ink)
                .accessibilityAddTraits(.isHeader)
            Text(outcome.message)
                .font(.callout.weight(.medium))
                .foregroundStyle(Theme.secondary)
        }
        .multilineTextAlignment(.center)
        .minimumScaleFactor(0.7)
        .padding(.horizontal, 16)
        .frame(maxHeight: .infinity)
        .background {
            if isCorrect, !reduceMotion {
                SceneTimeline(clock: clock) { Confetti(time: $0) }
            }
        }
    }

    private func character(
        _ pose: AdinhaView.Pose, height: CGFloat, time: Double,
        offset: (Double) -> CGSize
    ) -> some View {
        let shift = offset(time)
        return ZStack {
            Ellipse()
                .fill(.black.opacity(0.12))
                .frame(width: height * 0.8, height: height * 0.1)
                .offset(y: height * 0.5)
            GeometryReader { proxy in
                AdinhaView.idle(
                    pose,
                    feet: CGPoint(
                        x: proxy.size.width / 2 + shift.width,
                        y: proxy.size.height / 2 + height * 0.5 + shift.height
                    ),
                    height: height, time: time
                )
            }
        }
    }

    // MARK: - Caso real

    private func card(
        _ chapter: Story.Chapter, _ outcome: Story.Outcome, isCorrect: Bool
    ) -> some View {
        let accent = Color(hex: chapter.accent)
        return VStack(spacing: 0) {
            ViewThatFits(in: .vertical) {
                details(chapter, outcome, isCorrect: isCorrect)
                ScrollView { details(chapter, outcome, isCorrect: isCorrect) }
                    .scrollIndicatorsFlash(onAppear: true)
            }
            Divider()
            Button(game.story.ui.continue) {
                game.audio.play(.tap)
                game.advance()
            }
            .buttonStyle(PrimaryButtonStyle(accent: accent))
            .frame(maxWidth: .infinity, alignment: .trailing)
            .padding(.horizontal, 22)
            .padding(.vertical, 10)
        }
        .clipShape(.rect(cornerRadius: Theme.cardRadius, style: .continuous))
        .cardBackground()
    }

    private func details(
        _ chapter: Story.Chapter, _ outcome: Story.Outcome, isCorrect: Bool
    ) -> some View {
        let accent = Color(hex: chapter.accent)
        return VStack(alignment: .leading, spacing: 10) {
            VStack(alignment: .leading, spacing: 2) {
                Text("\(game.story.ui.case) · \(chapter.topic)")
                    .font(.subheadline.weight(.bold))
                    .foregroundStyle(accent)
                Text(chapter.case.name)
                    .font(.title.weight(.black))
                    .accessibilityAddTraits(.isHeader)
            }
            .modifier(Appearing(order: 0, isVisible: isVisible))
            if let contrast = outcome.contrast {
                Text(contrast)
                    .font(.headline)
                    .modifier(Appearing(order: 1, isVisible: isVisible))
            }
            Text(outcome.intro)
                .foregroundStyle(Theme.secondary)
                .modifier(Appearing(order: 2, isVisible: isVisible))
            ForEach(Array(chapter.case.facts.enumerated()), id: \.offset) { index, fact in
                HStack(alignment: .firstTextBaseline, spacing: 12) {
                    Circle().fill(accent).frame(width: 7, height: 7).offset(y: -3)
                    Text(fact)
                }
                .accessibilityElement(children: .combine)
                .modifier(Appearing(order: 3 + index, isVisible: isVisible))
            }
            if let conclusion = outcome.conclusion {
                Text(conclusion)
                    .fontWeight(.bold)
                    .modifier(Appearing(order: 7, isVisible: isVisible))
            }
            if !isCorrect {
                VStack(alignment: .leading, spacing: 4) {
                    Text(game.story.ui.learned)
                        .font(.subheadline.weight(.bold))
                        .foregroundStyle(accent)
                    Text(game.story.lesson).fontWeight(.bold)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(14)
                .background(
                    Color(hex: chapter.tint),
                    in: .rect(cornerRadius: Theme.controlRadius, style: .continuous)
                )
                .modifier(Appearing(order: 8, isVisible: isVisible))
            }
        }
        .font(.body.weight(.medium))
        .foregroundStyle(Theme.ink)
        .fixedSize(horizontal: false, vertical: true)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(22)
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

    private static let colors: [Color] = [.orange, .green, .red, .blue, .purple]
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

private struct RainCloud: View {
    let accent: Color
    let time: Double
    let unit: CGFloat

    var body: some View {
        Canvas { context, size in
            var layer = context
            layer.translateBy(x: size.width / 2 + sin(time * 1.1) * 6, y: 58 * unit)
            layer.scaleBy(x: unit, y: unit)
            for index in 0..<5 {
                let fall = (time * 0.9 + Double(index) * 0.37).truncatingRemainder(dividingBy: 1)
                let drop = CGRect(x: -64 + Double(index) * 32, y: 24 + fall * 62, width: 5, height: 15)
                layer.fill(Path(roundedRect: drop, cornerRadius: 2.5), with: .color(accent.opacity(0.7 * (1 - fall))))
            }
            var cloud = Path(roundedRect: CGRect(x: -80, y: 6, width: 166, height: 30), cornerRadius: 15)
            for (x, y, radius) in [(-54.0, 8.0, 28.0), (-18, -12, 38), (28, -4, 33), (62, 10, 25)] {
                cloud.addEllipse(in: CGRect(x: x - radius, y: y - radius, width: radius * 2, height: radius * 2))
            }
            // Uma camada só, para as partes não somarem transparência.
            layer.opacity = 0.42
            layer.drawLayer { $0.fill(cloud, with: .color(accent)) }
        }
        .frame(width: 200 * unit, height: 150 * unit)
        .accessibilityHidden(true)
    }
}
