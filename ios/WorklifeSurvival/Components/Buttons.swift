import SwiftUI

// Todos os botões partem da mesma receita, tirada da adinha: traço escuro como
// o dos óculos, papel creme como o brilho da maçã e uma folhinha. São teclas
// que afundam ao toque, ideia que vem dos botões da primeira versão.

/// Peça com contorno e borda grossa embaixo.
struct KeyPlate: View {
    @Environment(\.interfaceScale) private var scale
    var color = Theme.paper
    var radius: CGFloat = 20
    var lip = Theme.lip
    var sink: CGFloat = 0

    var body: some View {
        let line = Theme.outline * scale
        let inner = RoundedRectangle(cornerRadius: max(0, radius * scale - line))
        ZStack {
            RoundedRectangle(cornerRadius: radius * scale).fill(Theme.ink)
            inner.fill(color)
                .overlay(inner.fill(Theme.ink.opacity(0.34)))
                .padding(line)
            inner.fill(color)
                .padding(line)
                .padding(.bottom, (lip - sink) * scale)
        }
        .padding(.top, sink * scale)
    }
}

/// A folhinha da adinha, que brota de todos os botões. A base fica no centro.
private struct Leaf: View {
    let size: CGFloat

    private static func blade(widening: Double = 1, heightening: Double = 1) -> Path {
        Path { path in
            path.addLines((0..<40).map { index in
                // Elipse apontada nas duas extremidades.
                let angle = Double(index) / 40 * 2 * .pi
                return CGPoint(
                    x: 0.56 + 0.52 * cos(angle) * widening,
                    y: -0.34 - 0.27 * sin(angle) * abs(sin(angle)) * heightening
                )
            })
            path.closeSubpath()
        }
    }

    var body: some View {
        Canvas { context, area in
            context.translateBy(x: area.width / 2, y: area.height / 2)
            context.scaleBy(x: size, y: size)
            var tilted = context
            tilted.rotate(by: .degrees(-24))
            tilted.fill(Self.blade(widening: 1.24, heightening: 1.42), with: .color(Theme.ink))
            tilted.fill(Self.blade(), with: .color(Theme.leaf))
            let stem = Path { path in
                path.addLines([(-0.1, 0.12), (-0.16, -0.5), (0.14, -0.56), (0.12, 0.12)].map { CGPoint(x: $0.0, y: $0.1) })
                path.closeSubpath()
            }
            context.fill(stem, with: .color(Theme.ink))
        }
        .frame(width: size * 3, height: size * 3)
    }
}

struct KeyButtonStyle: ButtonStyle {
    var color = Theme.green
    var radius: CGFloat = 20

    func makeBody(configuration: Configuration) -> some View {
        KeyBody(configuration: configuration, color: color, radius: radius)
    }

    private struct KeyBody: View {
        @Environment(\.interfaceScale) private var scale
        let configuration: ButtonStyleConfiguration
        let color: Color
        let radius: CGFloat

        var body: some View {
            let sink: CGFloat = configuration.isPressed ? Theme.lip - 2 : 0
            let sprout = 28 * scale
            configuration.label
                .padding(.bottom, Theme.lip * scale)
                .offset(y: sink * scale)
                .background {
                    KeyPlate(color: color, radius: radius, sink: sink)
                        .overlay(alignment: .topLeading) {
                            shine.offset(y: sink * scale)
                        }
                }
                .background(alignment: .topTrailing) {
                    Leaf(size: sprout)
                        .offset(
                            x: sprout * 0.75 - radius * scale,
                            y: (4 + sink) * scale - sprout * 1.5
                        )
                }
                .contentShape(.rect(cornerRadius: radius * scale))
                .contentShape(.hoverEffect, .rect(cornerRadius: radius * scale))
                .hoverEffect()
                .animation(.easeOut(duration: 0.06), value: configuration.isPressed)
        }

        /// O brilho da maçã, no mesmo canto em todos os botões.
        private var shine: some View {
            HStack(spacing: 4 * scale) {
                Capsule().frame(width: 7 * scale, height: 5 * scale)
                Capsule().frame(width: 20 * scale, height: 5 * scale)
            }
            .foregroundStyle(.white.opacity(0.55))
            .padding(.leading, 16 * scale)
            .padding(.top, 9 * scale)
        }
    }
}

/// Avança a história: verde, com o nome da ação e um ícone.
struct ActionButton: View {
    @Environment(\.interfaceScale) private var scale
    let title: String
    var icon = "play.fill"
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: 12 * scale) {
                Text(title).gameFont(.display, 23)
                Image(systemName: icon)
                    .gameFont(.bold, 18)
                    .accessibilityHidden(true)
            }
            .foregroundStyle(.white)
            .lineLimit(1)
            .padding(.horizontal, 26 * scale)
            .frame(minHeight: (Theme.buttonHeight - Theme.lip) * scale)
        }
        .buttonStyle(KeyButtonStyle())
    }
}

/// Alternativa da pergunta: a peça inteira é tocável.
struct OptionButton: View {
    @Environment(\.interfaceScale) private var scale
    let letter: String
    let text: String
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: 14 * scale) {
                Text(letter)
                    .gameFont(.display, 24)
                    .foregroundStyle(.white)
                    .frame(width: 50 * scale, height: 50 * scale)
                    .background(Theme.red, in: .circle)
                    .overlay(Circle().strokeBorder(Theme.ink, lineWidth: Theme.outline * scale))
                Text(text)
                    .gameFont(.bold, 20)
                    .foregroundStyle(Theme.ink)
                    .multilineTextAlignment(.leading)
                    .fixedSize(horizontal: false, vertical: true)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            .padding(.horizontal, 20 * scale)
            .padding(.vertical, 16 * scale)
            .frame(minHeight: 96 * scale, maxHeight: .infinity)
        }
        .buttonStyle(KeyButtonStyle(color: Theme.paper))
    }
}

/// Tecla quadrada só com ícone, como a de pausa. O nome vai para o VoiceOver.
struct IconButton: View {
    @Environment(\.interfaceScale) private var scale
    let icon: String
    let label: String
    var color = Theme.amber
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Image(systemName: icon)
                .font(.system(size: 26 * scale, weight: .black))
                .foregroundStyle(Theme.ink)
                .frame(width: Theme.buttonHeight * scale, height: (Theme.buttonHeight - Theme.lip) * scale)
        }
        .buttonStyle(KeyButtonStyle(color: color))
        .accessibilityLabel(label)
    }
}

/// Tecla grande do menu, com ícone e nome.
struct TileButton: View {
    @Environment(\.interfaceScale) private var scale
    let title: String
    let icon: String
    let color: Color
    var ink = Color.white
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            VStack(spacing: 12 * scale) {
                Image(systemName: icon)
                    .font(.system(size: 52 * scale, weight: .black))
                    .frame(height: 62 * scale)
                    .accessibilityHidden(true)
                Text(title)
                    .gameFont(.display, 23)
                    .lineLimit(1)
                    .minimumScaleFactor(0.6)
            }
            .foregroundStyle(ink)
            .padding(10 * scale)
            .frame(width: 172 * scale, height: 164 * scale)
        }
        .buttonStyle(KeyButtonStyle(color: color, radius: 24))
    }
}
