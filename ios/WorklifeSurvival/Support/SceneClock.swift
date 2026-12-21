import Observation
import SwiftUI

/// Relógio de uma cena. Para junto com o jogo quando o menu é aberto.
@MainActor
@Observable
final class SceneClock {
    private var elapsed = 0.0
    private var resumedAt: Date? = .now

    func time(at date: Date) -> Double {
        elapsed + max(0, resumedAt.map(date.timeIntervalSince) ?? 0)
    }

    func jump(to time: Double) {
        guard time > self.time(at: .now) else { return }
        elapsed = time
        if resumedAt != nil { resumedAt = .now }
    }

    func restart() {
        elapsed = 0
        if resumedAt != nil { resumedAt = .now }
    }

    func setPaused(_ paused: Bool) {
        if paused, resumedAt != nil {
            elapsed = time(at: .now)
            resumedAt = nil
        } else if !paused, resumedAt == nil {
            resumedAt = .now
        }
    }
}

/// Redesenha o conteúdo a cada quadro com o tempo da cena, em segundos.
struct SceneTimeline<Content: View>: View {
    @Environment(GameModel.self) private var game
    let clock: SceneClock
    @ViewBuilder let content: (Double) -> Content

    var body: some View {
        TimelineView(.animation(paused: game.isPaused)) { context in
            content(clock.time(at: context.date))
        }
        .onChange(of: game.isPaused, initial: true) { _, paused in
            clock.setPaused(paused)
        }
    }
}

extension View {
    /// Executa a ação uma vez, quando a cena alcança o momento indicado.
    func at(_ moment: Double, time: Double, perform action: @escaping () -> Void) -> some View {
        onChange(of: time >= moment) { _, reached in
            if reached { action() }
        }
    }
}
