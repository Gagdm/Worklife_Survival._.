import SwiftUI

/// Caminhada entre as salas.
struct WalkView: View {
    private static let start = 0.15
    private static let walk = 3.5
    private static let duration = 3.95

    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clock = SceneClock()
    let stage: Stage

    var body: some View {
        // No último mês ela sai pela direita e o cenário clareia.
        let isLeaving = game.flow.step == .leave
        let chapters = game.story.chapters
        let index = game.flow.chapter
        let gait = Gait(
            distance: stage.size.width, duration: Self.walk,
            cycle: Footstep.cycle * stage.adinhaHeight, start: Self.start
        )

        SceneTimeline(clock: clock) { time in
            let step = gait.at(time)
            let feet = CGPoint(x: stage.adinhaX + (isLeaving ? step.distance : 0), y: stage.ground)
            ZStack {
                Backdrop(name: chapters[index].background, stage: stage)
                    .offset(x: isLeaving ? 0 : -step.distance)
                if !isLeaving, index + 1 < chapters.count {
                    Backdrop(name: chapters[index + 1].background, stage: stage)
                        .offset(x: stage.size.width - step.distance)
                }
                AdinhaShadow(feet: feet, height: stage.adinhaHeight)
                if time >= Self.start, time < Self.start + Self.walk {
                    WalkingAdinhaView(feet: feet, height: stage.adinhaHeight, step: step)
                } else {
                    AdinhaView(
                        pose: .normal, feet: feet, height: stage.adinhaHeight, squash: turningSquash(at: time)
                    )
                }
                Color.white.opacity(isLeaving ? Motion.progress(time, from: Self.duration - 0.7, lasting: 0.6) : 0)
            }
            .at(Self.duration, time: time) { game.advance() }
        }
        .contentShape(.rect)
        .onTapGesture { clock.jump(to: Self.duration - 0.1) }
        .onAppear { if reduceMotion { clock.jump(to: Self.duration - 0.1) } }
        .accessibilityHidden(true)
    }

    /// Vira de lado e de frente com uma mola curta, em vez de um corte seco.
    private func turningSquash(at time: Double) -> Double {
        if time < Self.start { return 1 - 0.07 * Motion.progress(time, from: 0, lasting: Self.start) }
        let settle = Motion.progress(time, from: Self.start + Self.walk, lasting: 0.3)
        return 1 - 0.07 * cos(settle * 7) * (1 - settle)
    }
}
