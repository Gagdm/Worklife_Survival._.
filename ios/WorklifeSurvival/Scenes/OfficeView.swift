import SwiftUI

/// Escritório: a chegada, a situação do mês e a pergunta.
struct OfficeView: View {
    private static let land = 0.75
    private static let turn = 1.35

    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.interfaceScale) private var scale
    @State private var clock = SceneClock()
    let stage: Stage

    private var step: GameFlow.Step { game.flow.step }
    private var isArriving: Bool { step == .premise }
    private var accent: Color { Color(hex: game.chapter.accent) }
    private var balloonAt: Double { isArriving ? 1.7 : step == .briefing ? 0.2 : 0 }
    private var feet: CGPoint { CGPoint(x: stage.adinhaX, y: stage.ground) }

    var body: some View {
        SceneTimeline(clock: clock) { time in
            let show = Motion.easeOut(Motion.progress(time, from: balloonAt, lasting: 0.35))
            ZStack {
                Backdrop(name: game.chapter.background, stage: stage)
                LightView(feet: feet, stage: stage).equatable()
                if !isArriving { calendar(time: time) }
                if isArriving, time < balloonAt + 0.4 {
                    arrival(time: time)
                } else {
                    AdinhaShadow(feet: feet, height: stage.adinhaHeight)
                    AdinhaView.idle(
                        isArriving ? .happy : .normal,
                        feet: feet, height: stage.adinhaHeight, time: reduceMotion ? 0 : time
                    )
                }
                speech(time: time)
                    .offset(y: (1 - show) * 24)
                    .opacity(show)
                    .allowsHitTesting(show > 0.5)
                    .accessibilityHidden(show < 0.5)
                if isArriving, time < 0.8 {
                    Iris(
                        center: CGPoint(x: feet.x, y: feet.y - stage.adinhaHeight / 2),
                        opening: Motion.easeIn(Motion.progress(time, from: 0, lasting: 0.7))
                    )
                }
            }
            .at(Self.land, time: isArriving ? time : 0) { game.audio.play(.land) }
        }
        .contentShape(.rect)
        .onTapGesture { clock.jump(to: balloonAt + 4) }
        .onAppear { skipWriting() }
        .onChange(of: step) {
            clock.restart()
            skipWriting()
        }
    }

    // MARK: - Chegada

    /// Termina a queda de bundinha, quica e se vira para a frente.
    @ViewBuilder
    private func arrival(time: Double) -> some View {
        if time < Self.land {
            let fall = Motion.easeIn(Motion.progress(time, from: 0.1, lasting: Self.land - 0.1))
            AdinhaView(
                pose: .fallFrame2,
                feet: CGPoint(x: feet.x, y: feet.y - (1 - fall) * stage.size.height),
                height: stage.adinhaHeight, squash: 1.04
            )
        } else {
            let bounce = Motion.progress(time, from: Self.land, lasting: 0.5)
            AdinhaShadow(feet: feet, height: stage.adinhaHeight)
            dust(bounce)
            AdinhaView(
                pose: time < Self.turn ? .fallFrame1 : .despair,
                feet: feet, height: stage.adinhaHeight,
                squash: 1 - 0.16 * exp(-4 * bounce) * cos(bounce * 11)
            )
        }
    }

    private func dust(_ t: Double) -> some View {
        Canvas { context, _ in
            let unit = stage.adinhaHeight / 230
            for side in [-1.0, 1.0] {
                for index in 0..<3 {
                    let order = Double(index)
                    let radius = (20 - order * 4) * (1 - t * 0.5) * unit
                    let x = feet.x + side * Motion.easeOut(t) * (110 + order * 34) * unit
                    let y = feet.y - (8 + order * 14 * t) * unit
                    let puff = CGRect(x: x - radius, y: y - radius, width: radius * 2, height: radius * 2)
                    context.fill(Path(ellipseIn: puff), with: .color(.white.opacity(0.7 * (1 - t))))
                }
            }
        }
        .accessibilityHidden(true)
    }

    // MARK: - Interface

    private func skipWriting() {
        if reduceMotion { clock.jump(to: balloonAt + 4) }
    }

    private func calendar(time: Double) -> some View {
        let drop = step == .briefing && !reduceMotion
            ? Motion.spring(Motion.progress(time, from: 0.05, lasting: 0.6)) : 1
        // No meio da tela, como título da sala. Em telas estreitas, encosta no placar.
        let controls = Theme.buttonHeight + ScoreView.width(game.story.chapters.count) + 2 * Stage.controlGap
        return HStack(spacing: 0) {
            Spacer(minLength: stage.controlInset.width + controls * scale)
            CalendarPlaque(month: game.chapter.month, topic: game.chapter.topic, accent: accent)
            Spacer(minLength: 0)
        }
        .padding(.top, stage.controlInset.height - 10 * scale)
        .offset(y: (drop - 1) * 140 * scale)
        .frame(maxHeight: .infinity, alignment: .top)
    }

    @ViewBuilder
    private func speech(time: Double) -> some View {
        if step == .question {
            question(time: time)
        } else {
            let headline = isArriving ? game.story.premise.headline : game.chapter.headline
            let paragraphs = isArriving ? game.story.premise.body : game.chapter.body
            SpeechView(
                stage: stage,
                mouth: point(122, 122),
                lines: [SpeechView.Line(text: headline, font: .display, size: 30, color: Theme.ink)]
                    + paragraphs.map {
                        SpeechView.Line(text: $0, font: .bold, size: 21, color: Theme.secondary)
                    },
                time: time - balloonAt,
                button: ActionButton(title: game.story.ui.continue) {
                    game.audio.play(.tap)
                    game.advance()
                }
            )
        }
    }

    /// Ponto ao redor da adinha, em medidas de uma adinha de 250 de altura.
    private func point(_ right: CGFloat, _ up: CGFloat) -> CGPoint {
        let unit = stage.adinhaHeight / 250
        return CGPoint(x: feet.x + right * unit, y: feet.y - up * unit)
    }

    /// Pergunta curta no balão e respostas lado a lado, no chão da sala.
    private func question(time: Double) -> some View {
        let left = point(156, 0).x
        let right = stage.size.width - max(40 * scale, stage.insets.trailing)
        let bottom = stage.size.height - max(30 * scale, stage.insets.bottom * 0.8)
        let top = max(16, stage.insets.top)
        return VStack(alignment: .leading, spacing: 26 * scale) {
            Text(game.story.question)
                .gameFont(.display, 32)
                .foregroundStyle(Theme.ink)
                .fixedSize(horizontal: false, vertical: true)
                .padding(.horizontal, 42 * scale)
                .padding(.vertical, 23 * scale)
                .background { BalloonBackground(tip: point(116, 172)) }
                .accessibilityAddTraits(.isHeader)
            HStack(spacing: 22 * scale) {
                ForEach(Array(game.flow.order.enumerated()), id: \.element) { index, option in
                    let start = 0.12 + Double(index) * 0.1
                    let enter = reduceMotion ? 1 : Motion.spring(Motion.progress(time, from: start, lasting: 0.55))
                    OptionButton(letter: ["A", "B"][index], text: game.chapter.options[option].text) { game.choose(option) }
                        .accessibilityIdentifier("option-\(index)")
                        .offset(y: (1 - enter) * 60 * scale)
                }
            }
            .fixedSize(horizontal: false, vertical: true)
        }
        .frame(width: right - left, height: bottom - top, alignment: .bottomLeading)
        .position(x: (left + right) / 2, y: (top + bottom) / 2)
    }
}
