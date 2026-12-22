import SwiftUI

/// Configurações da tela inicial: começar, som e créditos.
struct SettingsView: View {
    @Environment(GameModel.self) private var game
    @Environment(\.interfaceScale) private var scale
    @State private var showsCredits = false

    var body: some View {
        let ui = game.story.ui
        ZStack {
            Theme.ink.opacity(0.5)
                .ignoresSafeArea()
                .onTapGesture { game.setSettings(shown: false) }
                .accessibilityHidden(true)
            // As opções e os créditos ocupam a mesma placa, que não muda de tamanho.
            options
                .opacity(showsCredits ? 0 : 1)
                .accessibilityHidden(showsCredits)
                .overlay { if showsCredits { credits } }
            .padding(.horizontal, 40 * scale)
            .padding(.top, 28 * scale)
            .padding(.bottom, 46 * scale)
            .background(KeyPlate(radius: 34, lip: 10))
            .overlay(alignment: .topTrailing) {
                IconButton(icon: "xmark", label: ui.close) {
                    game.audio.play(.tap)
                    game.setSettings(shown: false)
                }
                .offset(x: 20 * scale, y: -22 * scale)
            }
            .accessibilityAddTraits(.isModal)
        }
    }

    private var options: some View {
        let ui = game.story.ui
        let isMuted = game.audio.isMuted
        return VStack(spacing: 30 * scale) {
            title(ui.settings)
            HStack(spacing: 22 * scale) {
                TileButton(title: ui.start, icon: "play.fill", color: Theme.green) {
                    game.audio.play(.tap)
                    game.setSettings(shown: false)
                    game.advance()
                }
                TileButton(
                    title: isMuted ? ui.unmute : ui.mute,
                    icon: isMuted ? "speaker.wave.2.fill" : "speaker.slash.fill", color: Theme.red
                ) {
                    game.audio.play(.tap)
                    game.audio.toggleMute()
                }
                TileButton(title: ui.credits, icon: "person.3.fill", color: Theme.amber, ink: Theme.ink) {
                    game.audio.play(.tap)
                    showsCredits = true
                }
            }
            .allowsHitTesting(!showsCredits)
        }
    }

    private var credits: some View {
        let story = game.story
        return VStack(spacing: 10 * scale) {
            title(story.ui.credits)
            ForEach(story.team, id: \.self) { name in
                Text(name)
                    .gameFont(.bold, 27)
                    .foregroundStyle(Theme.ink)
                    .lineLimit(1)
                    .minimumScaleFactor(0.6)
            }
            VStack(spacing: 4 * scale) {
                Text(story.challenge)
                Text("\(story.studio.name) · \(story.academy.name) \(story.academy.years)")
            }
            .gameFont(.bold, 19)
            .foregroundStyle(Theme.secondary)
            .lineLimit(1)
            .minimumScaleFactor(0.6)
            Spacer(minLength: 0)
        }
        .overlay(alignment: .bottom) {
            // O botão morde a borda da placa, como nos balões.
            ActionButton(title: story.ui.back, icon: "arrow.uturn.backward") {
                game.audio.play(.tap)
                showsCredits = false
            }
            .offset(y: 78 * scale)
        }
    }

    private func title(_ text: String) -> some View {
        Text(text)
            .gameFont(.display, 44)
            .foregroundStyle(Theme.ink)
            .accessibilityAddTraits(.isHeader)
    }
}
