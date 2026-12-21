import SwiftUI

/// Caminhada entre as salas.
struct WalkView: View {
    private static let duration = 2.6

    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clock = SceneClock()
    let stage: Stage

    var body: some View {
        // No último mês ela sai pela direita e o cenário clareia.
        let isLeaving = game.flow.step == .leave
        let chapters = game.story.chapters
        let index = game.flow.chapter
        // Distância de um ciclo de passos, para o pé não deslizar.
        let stepLength = stage.adinhaHeight * 0.91

        SceneTimeline(clock: clock) { time in
            let t = Motion.easeInOut(Motion.progress(time, from: 0.2, lasting: Self.duration - 0.3))
            let distance = t * stage.size.width
            ZStack {
                Backdrop(name: chapters[index].background, stage: stage)
                    .offset(x: isLeaving ? 0 : -distance)
                if !isLeaving, index + 1 < chapters.count {
                    Backdrop(name: chapters[index + 1].background, stage: stage)
                        .offset(x: stage.size.width - distance)
                }
                WalkingAdinhaView(
                    feet: CGPoint(x: stage.adinhaX + (isLeaving ? distance : 0), y: stage.ground),
                    height: stage.adinhaHeight,
                    stride: 0.25 + distance / stepLength
                )
                Color.white.opacity(isLeaving ? Motion.progress(time, from: Self.duration - 0.7, lasting: 0.6) : 0)
            }
            .at(Self.duration, time: time) { game.advance() }
        }
        .contentShape(.rect)
        .onTapGesture { clock.jump(to: Self.duration - 0.1) }
        .onAppear { if reduceMotion { clock.jump(to: Self.duration - 0.1) } }
        .accessibilityHidden(true)
    }
}
