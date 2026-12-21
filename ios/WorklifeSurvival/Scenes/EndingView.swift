import SwiftUI

/// Fim da jornada e agradecimento à Academy.
struct EndingView: View {
    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clock = SceneClock()
    let stage: Stage

    var body: some View {
        let isLast = game.flow.step == .credits
        let message = isLast ? game.story.credits : game.story.ending
        let height = stage.adinhaHeight * 1.12
        let feet = CGPoint(x: stage.adinhaX, y: stage.ground)

        SceneTimeline(clock: clock) { time in
            let moving = reduceMotion ? 0 : time
            let show = isLast ? 1 : Motion.easeOut(Motion.progress(time, from: 0.5, lasting: 0.4))
            let hop = !isLast && moving < 1.885 ? abs(sin(moving * 5)) * height * 0.12 : 0
            ZStack {
                Backdrop(name: "doorway", stage: stage)
                AdinhaView.idle(
                    isLast && moving.truncatingRemainder(dividingBy: 3) < 1.6 ? .okays : .happy,
                    feet: CGPoint(x: feet.x, y: feet.y - hop), height: height, time: moving
                )
                SpeechBalloon(
                    stage: stage,
                    tip: CGPoint(x: feet.x + height * 0.46, y: feet.y - height * 0.84)
                ) {
                    VStack(alignment: .leading, spacing: 14) {
                        BalloonText(
                            eyebrow: message.eyebrow, headline: message.headline,
                            paragraphs: message.body, accent: Theme.brick
                        )
                        Button(isLast ? game.story.ui.replay : game.story.ui.continue) {
                            game.audio.play(.tap)
                            game.advance()
                        }
                        .buttonStyle(PrimaryButtonStyle(accent: Theme.brick))
                        .frame(maxWidth: .infinity, alignment: .trailing)
                    }
                }
                .offset(y: (1 - show) * 24)
                .opacity(show)
            }
        }
        .onAppear { game.audio.play(.correct) }
        .onChange(of: isLast) { clock.restart() }
    }
}
