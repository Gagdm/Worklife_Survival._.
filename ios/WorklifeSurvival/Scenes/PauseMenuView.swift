import SwiftUI

/// Menu de pausa: Continuar, Reiniciar, Início e som.
struct PauseMenuView: View {
    @Environment(GameModel.self) private var game
    @Environment(\.interfaceScale) private var scale

    var body: some View {
        let ui = game.story.ui
        let isMuted = game.audio.isMuted
        ZStack {
            Theme.ink.opacity(0.5)
                .ignoresSafeArea()
                .onTapGesture { game.setPaused(false) }
                .accessibilityHidden(true)
            VStack(spacing: 30 * scale) {
                Text(ui.menu)
                    .gameFont(.display, 44)
                    .foregroundStyle(Theme.ink)
                    .accessibilityAddTraits(.isHeader)
                HStack(spacing: 22 * scale) {
                    TileButton(title: ui.continue, icon: "play.fill", color: Theme.green) {
                        game.audio.play(.tap)
                        game.setPaused(false)
                    }
                    TileButton(
                        title: ui.restart, icon: "arrow.counterclockwise", color: Theme.amber, ink: Theme.ink
                    ) {
                        game.audio.play(.tap)
                        game.restart()
                    }
                    TileButton(title: ui.home, icon: "house.fill", color: Theme.amber, ink: Theme.ink) {
                        game.audio.play(.tap)
                        game.goHome()
                    }
                    TileButton(
                        title: isMuted ? ui.unmute : ui.mute,
                        icon: isMuted ? "speaker.wave.2.fill" : "speaker.slash.fill", color: Theme.red
                    ) {
                        game.audio.play(.tap)
                        game.audio.toggleMute()
                    }
                }
            }
            .padding(.horizontal, 40 * scale)
            .padding(.top, 28 * scale)
            .padding(.bottom, 46 * scale)
            .background(KeyPlate(radius: 34, lip: 10))
            .accessibilityAddTraits(.isModal)
        }
    }
}
