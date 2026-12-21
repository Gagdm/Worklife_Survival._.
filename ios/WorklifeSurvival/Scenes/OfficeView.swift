import SwiftUI

/// Escritório: a chegada, a situação do mês e a pergunta.
struct OfficeView: View {
    private static let land = 0.75
    private static let turn = 1.35

    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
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
                if isArriving, time < balloonAt + 0.4 {
                    arrival(time: time)
                } else {
                    AdinhaView.idle(
                        isArriving ? .happy : .normal,
                        feet: feet, height: stage.adinhaHeight, time: reduceMotion ? 0 : time
                    )
                }
                balloon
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
        .onTapGesture { clock.jump(to: balloonAt + 0.5) }
        .onAppear { if reduceMotion { clock.jump(to: balloonAt + 0.5) } }
        .onChange(of: step) { clock.restart() }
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
                height: stage.adinhaHeight, squash: 1.08
            )
        } else {
            let bounce = Motion.progress(time, from: Self.land, lasting: 0.5)
            dust(bounce)
            AdinhaView(
                pose: time < Self.turn ? .fallFrame1 : .despair,
                feet: feet, height: stage.adinhaHeight,
                squash: 1 - 0.32 * exp(-4 * bounce) * cos(bounce * 11)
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

    // MARK: - Balão

    private var balloon: some View {
        let tip = CGPoint(
            x: feet.x + stage.adinhaHeight * 0.46, y: feet.y - stage.adinhaHeight * 0.84
        )
        return SpeechBalloon(stage: stage, tip: tip) {
            VStack(alignment: .leading, spacing: 14) {
                if isArriving {
                    text(nil, game.story.premise.headline, game.story.premise.body)
                    continueButton
                } else if step == .question {
                    text(eyebrow, game.story.question, [])
                    options
                } else {
                    text(eyebrow, game.chapter.headline, game.chapter.body)
                    continueButton
                }
            }
        }
    }

    private var eyebrow: String { "\(game.chapter.month) · \(game.chapter.topic)" }

    private func text(_ eyebrow: String?, _ headline: String, _ body: [String]) -> some View {
        BalloonText(eyebrow: eyebrow, headline: headline, paragraphs: body, accent: accent)
    }

    private var continueButton: some View {
        Button(game.story.ui.continue) {
            game.audio.play(.tap)
            game.advance()
        }
        .buttonStyle(PrimaryButtonStyle(accent: accent))
        .frame(maxWidth: .infinity, alignment: .trailing)
    }

    private var options: some View {
        VStack(spacing: 10) {
            ForEach(Array(game.chapter.options.enumerated()), id: \.offset) { index, option in
                Button(option.text) { game.choose(index) }
                    .buttonStyle(OptionButtonStyle(letter: ["A", "B"][index], accent: accent))
                    .accessibilityIdentifier("option-\(index)")
            }
        }
    }
}
