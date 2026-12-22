import SwiftUI

/// Fim da jornada e agradecimento à Academy.
struct EndingView: View {
    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clock = SceneClock()
    let stage: Stage

    var body: some View {
        let isLast = game.flow.step == .credits
        let height = stage.adinhaHeight * 1.12
        let feet = CGPoint(x: stage.adinhaX, y: stage.ground)

        SceneTimeline(clock: clock) { time in
            let moving = reduceMotion ? 0 : time
            let speech = reduceMotion ? 60 : time - (isLast ? 0 : 0.5)
            let show = Motion.easeOut(Motion.progress(speech, from: 0, lasting: 0.25))
            let hop = !isLast && moving < 1.885 ? abs(sin(moving * 5)) * height * 0.12 : 0
            ZStack {
                Backdrop(name: "doorway", stage: stage)
                AdinhaShadow(feet: feet, height: height, lift: hop)
                AdinhaView.idle(
                    isLast && moving.truncatingRemainder(dividingBy: 3) < 1.6 ? .okays : .happy,
                    feet: CGPoint(x: feet.x, y: feet.y - hop), height: height, time: moving
                )
                SpeechView(
                    stage: stage,
                    mouth: CGPoint(x: feet.x + height * 0.49, y: feet.y - height * 0.49),
                    lines: lines(isLast ? game.story.credits : game.story.ending, isLast: isLast),
                    time: speech,
                    button: ActionButton(
                        title: isLast ? game.story.ui.replay : game.story.ui.continue,
                        icon: isLast ? "arrow.counterclockwise" : "play.fill"
                    ) {
                        game.audio.play(.tap)
                        game.advance()
                    }
                )
                .offset(y: (1 - show) * 24)
                .opacity(show)
            }
        }
        .contentShape(.rect)
        .onTapGesture { clock.jump(to: 6) }
        .onAppear { game.audio.play(.correct) }
        .onChange(of: isLast) { clock.restart() }
    }

    private func lines(_ message: Story.Message, isLast: Bool) -> [SpeechView.Line] {
        let eyebrow = message.eyebrow.map {
            [SpeechView.Line(text: $0, font: .bold, size: 18, color: Theme.red)]
        }
        let headline = SpeechView.Line(
            text: message.headline, font: .display, size: isLast ? 27 : 33, color: Theme.ink
        )
        let body = message.body.map {
            SpeechView.Line(text: $0, font: .bold, size: 21, color: Theme.secondary)
        }
        return (eyebrow ?? []) + [headline] + body
    }
}
