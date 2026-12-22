import SwiftUI

/// Fim da jornada e agradecimento à Academy.
struct EndingView: View {
    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clock = SceneClock()
    // Guardado na entrada, porque recomeçar apaga as respostas durante a saída.
    @State private var score = 0
    let stage: Stage

    private var ending: Story.Ending { game.story.endings[score] }
    private var credits: Story.Message {
        score == game.story.chapters.count ? game.story.credits : game.story.creditsWithMistakes
    }

    var body: some View {
        let isLast = game.flow.step == .credits
        let height = stage.adinhaHeight * 1.12
        let feet = CGPoint(x: stage.adinhaX, y: stage.ground)

        SceneTimeline(clock: clock) { time in
            // Sem movimento, mostra a reação já terminada.
            let moving = reduceMotion ? ReactionView.still : time
            let speech = reduceMotion ? 60 : time - (isLast ? 0 : 0.5)
            let show = Motion.easeOut(Motion.progress(speech, from: 0, lasting: 0.25))
            ZStack {
                Backdrop(name: "doorway", stage: stage)
                // Nos agradecimentos ela já se recuperou, qualquer que tenha sido o placar.
                ReactionView(
                    reaction: isLast ? .proud : ending.reaction, feet: feet, height: height, time: moving
                )
                SpeechView(
                    stage: stage,
                    mouth: CGPoint(x: feet.x + height * 0.49, y: feet.y - height * 0.49),
                    lines: lines(isLast ? credits : ending.message, isLast: isLast),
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
        .onAppear {
            score = game.results.filter(\.self).count
            game.audio.play(score > 1 ? .correct : .wrong)
        }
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
