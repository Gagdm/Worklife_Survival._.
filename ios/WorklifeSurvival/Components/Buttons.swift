import SwiftUI

/// Ação principal de cada tela, no formato de cápsula.
struct PrimaryButtonStyle: ButtonStyle {
    let accent: Color

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.headline)
            .foregroundStyle(.white)
            .padding(.horizontal, 26)
            .frame(minHeight: 44)
            .background(accent, in: .capsule)
            .brightness(configuration.isPressed ? -0.08 : 0)
            .scaleEffect(configuration.isPressed ? 0.97 : 1)
            .animation(.easeOut(duration: 0.12), value: configuration.isPressed)
            .contentShape(.hoverEffect, .capsule)
            .hoverEffect()
    }
}

/// Alternativa da pergunta: a linha inteira é tocável.
struct OptionButtonStyle: ButtonStyle {
    let letter: String
    let accent: Color

    func makeBody(configuration: Configuration) -> some View {
        HStack(spacing: 14) {
            Text(letter)
                .font(.headline.weight(.black))
                .foregroundStyle(.white)
                .frame(width: 32, height: 32)
                .background(accent, in: .circle)
            configuration.label
                .font(.callout.weight(.semibold))
                .foregroundStyle(Theme.ink)
                .multilineTextAlignment(.leading)
                .fixedSize(horizontal: false, vertical: true)
                .frame(maxWidth: .infinity, alignment: .leading)
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 10)
        .frame(minHeight: 56)
        .background(
            accent.opacity(configuration.isPressed ? 0.24 : 0.09),
            in: .rect(cornerRadius: Theme.controlRadius, style: .continuous)
        )
        .contentShape(.hoverEffect, .rect(cornerRadius: Theme.controlRadius, style: .continuous))
        .hoverEffect()
    }
}

/// Botão START original, com a arte da primeira versão.
struct StartButtonStyle: ButtonStyle {
    let isDown: Bool

    func makeBody(configuration: Configuration) -> some View {
        let down = isDown || configuration.isPressed
        SharedAssets.image(down ? "buttons/startPressed" : "buttons/start")
            .resizable()
            .scaleEffect(down ? 0.97 : 1)
            .contentShape(.rect)
    }
}
