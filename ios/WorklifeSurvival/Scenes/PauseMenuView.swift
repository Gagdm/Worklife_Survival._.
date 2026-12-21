import SwiftUI

/// Menu de pausa: Voltar, Reiniciar e Mudo.
struct PauseMenuView: View {
    @Environment(GameModel.self) private var game

    var body: some View {
        let ui = game.story.ui
        let isMuted = game.audio.isMuted
        ZStack {
            Color.black.opacity(0.45)
                .ignoresSafeArea()
                .onTapGesture { game.setPaused(false) }
                .accessibilityHidden(true)
            VStack(spacing: 18) {
                Text(ui.menu)
                    .font(.title.weight(.black))
                    .foregroundStyle(Theme.ink)
                    .accessibilityAddTraits(.isHeader)
                HStack(spacing: 14) {
                    tile(ui.back, icon: "play.fill") { game.setPaused(false) }
                    tile(ui.restart, icon: "arrow.counterclockwise") { game.restart() }
                    tile(
                        isMuted ? ui.unmute : ui.mute,
                        icon: isMuted ? "speaker.wave.2.fill" : "speaker.slash.fill"
                    ) { game.audio.toggleMute() }
                }
            }
            .padding(26)
            .cardBackground()
            .accessibilityAddTraits(.isModal)
        }
    }

    private func tile(_ label: String, icon: String, action: @escaping () -> Void) -> some View {
        Button {
            game.audio.play(.tap)
            action()
        } label: {
            VStack(spacing: 14) {
                Image(systemName: icon)
                    .font(.system(size: 30, weight: .bold))
                    .frame(height: 34)
                Text(label)
                    .font(.headline)
                    .lineLimit(1)
                    .minimumScaleFactor(0.7)
            }
            .foregroundStyle(Theme.ink)
            .padding(10)
            .frame(width: 124, height: 124)
            .background(
                Theme.ink.opacity(0.06),
                in: .rect(cornerRadius: Theme.controlRadius, style: .continuous)
            )
        }
        .buttonStyle(.plain)
        .hoverEffect()
    }
}
