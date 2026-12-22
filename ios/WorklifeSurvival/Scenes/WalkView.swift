import SwiftUI

/// Caminhada entre as salas.
struct WalkView: View {
    private static let start = 0.15

    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.displayScale) private var displayScale
    @State private var clock = SceneClock()
    let stage: Stage

    /// Telas largas têm mais chão, então a caminhada dura um pouco mais.
    private var walk: Double { min(4.2, max(3.2, stage.size.width / stage.adinhaHeight * 0.67)) }
    private var duration: Double { Self.start + walk + 0.3 }

    var body: some View {
        // No último mês ela sai pela direita e o cenário clareia.
        let isLeaving = game.flow.step == .leave
        let chapters = game.story.chapters
        let index = game.flow.chapter
        let gait = Gait(
            distance: stage.size.width, duration: walk,
            cycle: Footstep.cycle * stage.adinhaHeight, start: Self.start
        )

        let rooms = chapters[index...].prefix(isLeaving ? 1 : 2).map(\.background)

        SceneTimeline(clock: clock) { time in
            let step = gait.at(time)
            let feet = CGPoint(x: stage.adinhaX + (isLeaving ? step.distance : 0), y: stage.ground)
            ZStack {
                RoomsView(rooms: rooms, stage: stage)
                    .equatable()
                    .offset(x: isLeaving ? 0 : -(step.distance * displayScale).rounded() / displayScale)
                LightView(feet: feet, stage: stage).equatable()
                AdinhaShadow(feet: feet, height: stage.adinhaHeight)
                if time >= Self.start, time < Self.start + walk {
                    WalkingAdinhaView(feet: feet, height: stage.adinhaHeight, step: step)
                } else {
                    AdinhaView(
                        pose: .normal, feet: feet, height: stage.adinhaHeight, squash: turningSquash(at: time)
                    )
                }
                Color.white.opacity(isLeaving ? Motion.progress(time, from: duration - 0.7, lasting: 0.6) : 0)
            }
            .at(duration, time: time) { game.advance() }
        }
        .contentShape(.rect)
        .onTapGesture { clock.jump(to: duration - 0.1) }
        .onAppear { if reduceMotion { clock.jump(to: duration - 0.1) } }
        .accessibilityHidden(true)
    }

    /// Vira de lado e de frente com uma mola curta, em vez de um corte seco.
    private func turningSquash(at time: Double) -> Double {
        if time < Self.start { return 1 - 0.03 * Motion.progress(time, from: 0, lasting: Self.start) }
        let settle = Motion.progress(time, from: Self.start + walk, lasting: 0.3)
        return 1 - 0.03 * cos(settle * 7) * (1 - settle)
    }
}

/// As salas lado a lado, como uma peça só.
///
/// Durante a caminhada ela não é refeita: a placa de vídeo só muda a peça de lugar.
private struct RoomsView: View, Equatable {
    let rooms: [String]
    let stage: Stage

    nonisolated static func == (a: Self, b: Self) -> Bool {
        a.rooms == b.rooms && a.stage.size == b.stage.size
    }

    var body: some View {
        ZStack {
            ForEach(Array(rooms.enumerated()), id: \.offset) { index, name in
                Backdrop(name: name, stage: stage, shift: CGFloat(index) * stage.size.width)
            }
        }
    }
}
