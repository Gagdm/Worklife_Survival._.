import SwiftUI

// Todos os botões partem da mesma receita, tirada da adinha: traço escuro como
// o dos óculos, papel creme como o brilho da maçã e o talo com a folhinha. São teclas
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

/// Botão que reage ao toque como vidro líquido.
///
/// No iOS 26, a face é o Liquid Glass do próprio sistema, que se estica e se
/// ilumina sob o dedo. Nos anteriores, a tecla cede, um reflexo atravessa a peça
/// e ela volta balançando. A ação espera um instante, para o efeito ser visto
/// antes de a tela mudar.
struct KeyButton<Label: View>: View {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var isBusy = false
    @State private var isSqueezed = false
    @State private var sweep = 0.0
    @State private var taps = 0
    var color = Theme.green
    var radius: CGFloat = 20
    let action: () -> Void
    @ViewBuilder let label: Label

    var body: some View {
        Button(action: press) { label }
            .buttonStyle(KeyButtonStyle(color: color, radius: radius, isSqueezed: isSqueezed, sweep: sweep))
            .sensoryFeedback(.impact(flexibility: .soft, intensity: 0.8), trigger: taps)
    }

    private func press() {
        guard !isBusy else { return }
        isBusy = true
        taps += 1
        guard !reduceMotion else {
            action()
            isBusy = false
            return
        }
        sweep = 0
        withAnimation(.easeInOut(duration: 0.42)) { sweep = 1 }
        withAnimation(.snappy(duration: 0.1)) { isSqueezed = true }
        Task {
            try? await Task.sleep(for: .milliseconds(100))
            withAnimation(.bouncy(duration: 0.4, extraBounce: 0.3)) { isSqueezed = false }
            try? await Task.sleep(for: .milliseconds(210))
            action()
            isBusy = false
        }
    }
}

private struct KeyButtonStyle: ButtonStyle {
    let color: Color
    let radius: CGFloat
    let isSqueezed: Bool
    let sweep: Double

    func makeBody(configuration: Configuration) -> some View {
        KeyBody(
            label: configuration.label, isPressed: configuration.isPressed || isSqueezed,
            color: color, radius: radius, sweep: sweep
        )
    }

    private struct KeyBody: View {
        @Environment(\.interfaceScale) private var scale
        @Environment(\.accessibilityReduceMotion) private var reduceMotion
        let label: ButtonStyleConfiguration.Label
        let isPressed: Bool
        let color: Color
        let radius: CGFloat
        let sweep: Double

        var body: some View {
            let sink: CGFloat = isPressed ? Theme.lip - 2 : 0
            let sprout = 28 * scale
            // O vidro do sistema já tem o seu próprio movimento.
            let gives = isPressed && !reduceMotion && !LiquidGlass.isNative
            label
                .modifier(LiquidGlass(color: color, radius: radius * scale, line: Theme.outline * scale))
                .overlay(alignment: .topLeading) { shine }
                .padding(.bottom, Theme.lip * scale)
                .offset(y: sink * scale)
                .background {
                    KeyPlate(color: color, radius: radius, sink: sink)
                }
                .background(alignment: .topTrailing) {
                    SproutView(size: sprout)
                        .rotationEffect(.degrees(isPressed && !reduceMotion ? -16 : 0))
                        .offset(
                            x: sprout * 0.88 - radius * scale,
                            y: (3 + sink) * scale - sprout * 1.5
                        )
                }
                .overlay { if !LiquidGlass.isNative { gloss.padding(.top, sink * scale) } }
                // Espalha para os lados ao ser apertada, como uma gota.
                .scaleEffect(x: gives ? 1.06 : 1, y: gives ? 0.9 : 1, anchor: .bottom)
                .contentShape(.rect(cornerRadius: radius * scale))
                .contentShape(.hoverEffect, .rect(cornerRadius: radius * scale))
                .hoverEffect()
                .animation(
                    isPressed ? .snappy(duration: 0.1) : .bouncy(duration: 0.4, extraBounce: 0.3),
                    value: isPressed
                )
        }

        /// Luz do vidro: borda acesa enquanto aperta e um reflexo que atravessa.
        private var gloss: some View {
            let face = RoundedRectangle(cornerRadius: max(0, radius - Theme.outline) * scale)
            return GeometryReader { proxy in
                let band = max(46 * scale, proxy.size.width * 0.3)
                ZStack {
                    face.fill(
                        LinearGradient(
                            colors: [.white.opacity(0.5), .white.opacity(0.05), .white.opacity(0.22)],
                            startPoint: .top, endPoint: .bottom
                        )
                    )
                    face.strokeBorder(.white.opacity(0.8), lineWidth: 2 * scale)
                }
                .opacity(isPressed ? 1 : 0)
                LinearGradient(
                    colors: [.clear, .white.opacity(0.6), .clear], startPoint: .leading, endPoint: .trailing
                )
                .frame(width: band, height: proxy.size.height * 1.6)
                .rotationEffect(.degrees(18))
                .position(
                    x: Motion.lerp(-band, proxy.size.width + band, sweep), y: proxy.size.height / 2
                )
            }
            .clipShape(face)
            .padding(Theme.outline * scale)
            .padding(.bottom, Theme.lip * scale)
            .allowsHitTesting(false)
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
            .allowsHitTesting(false)
            .accessibilityHidden(true)
        }
    }
}

/// Face do botão em Liquid Glass, o material nativo da Apple no iOS 26.
private struct LiquidGlass: ViewModifier {
    @Environment(\.isEnabled) private var isEnabled
    let color: Color
    let radius: CGFloat
    let line: CGFloat

    static var isNative: Bool {
        #if compiler(>=6.2)
        if #available(iOS 26, *) { return true }
        #endif
        return false
    }

    func body(content: Content) -> some View {
        #if compiler(>=6.2)
        if #available(iOS 26, *) {
            // Fica por dentro do traço, que continua sendo o mesmo dos óculos.
            content.glassEffect(
                .regular.tint(color).interactive(isEnabled),
                in: RoundedRectangle(cornerRadius: radius).inset(by: line)
            )
        } else {
            content
        }
        #else
        content
        #endif
    }
}

/// Avança a história: verde, com o nome da ação e um ícone.
struct ActionButton: View {
    @Environment(\.interfaceScale) private var scale
    let title: String
    var icon = "play.fill"
    let action: () -> Void

    var body: some View {
        KeyButton(action: action) {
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
    }
}

/// Alternativa da pergunta: a peça inteira é tocável.
struct OptionButton: View {
    @Environment(\.interfaceScale) private var scale
    let letter: String
    let text: String
    let action: () -> Void

    var body: some View {
        KeyButton(color: Theme.paper, action: action) {
            HStack(spacing: 14 * scale) {
                Text(letter)
                    .gameFont(.display, 24)
                    .foregroundStyle(.white)
                    .frame(width: 50 * scale, height: 50 * scale)
                    .background(Theme.red, in: .circle)
                    .overlay(Circle().strokeBorder(Theme.ink, lineWidth: Theme.outline * scale))
                BalancedLines { Text(text.typeset) }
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
        KeyButton(color: color, action: action) {
            Image(systemName: icon)
                .font(.system(size: 26 * scale, weight: .black))
                .foregroundStyle(Theme.ink)
                .frame(width: Theme.buttonHeight * scale, height: (Theme.buttonHeight - Theme.lip) * scale)
        }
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
        KeyButton(color: color, radius: 24, action: action) {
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
    }
}
