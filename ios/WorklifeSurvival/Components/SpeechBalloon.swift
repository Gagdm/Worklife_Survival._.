import SwiftUI

/// Balão recortado à mão, com o rabicho curvo dos quadrinhos.
struct BalloonBackground: View {
    /// Borda de onde sai o rabicho.
    enum Side { case left, bottom }

    @Environment(\.interfaceScale) private var scale
    /// Ponto da tela para onde o rabicho aponta.
    let tip: CGPoint
    var side = Side.left

    var body: some View {
        GeometryReader { proxy in
            let origin = proxy.frame(in: .named(GameView.space)).origin
            let rect = CGRect(origin: .zero, size: proxy.size)
            let point = CGPoint(x: tip.x - origin.x, y: tip.y - origin.y)
            let line = Theme.outline * scale
            Canvas { context, _ in
                // A tela do desenho é maior que o balão, para caber o rabicho.
                context.translateBy(x: Self.margin, y: Self.margin)
                let ink = GraphicsContext.Shading.color(Theme.ink)
                let paper = GraphicsContext.Shading.color(Theme.paper)
                context.fill(Self.blob(rect.insetBy(dx: -line, dy: -line)), with: ink)
                context.fill(tail(rect, to: point, growing: line), with: ink)
                context.fill(Self.blob(rect), with: paper)
                context.fill(tail(rect, to: point, growing: 0), with: paper)
            }
            .padding(-Self.margin)
        }
        .accessibilityHidden(true)
    }

    private static let margin: CGFloat = 120

    /// Um retângulo macio e um pouco irregular.
    private static func blob(_ rect: CGRect) -> Path {
        Path { path in
            path.addLines((0..<120).map { step in
                let angle = Double(step) / 120 * 2 * .pi
                let (x, y) = (cos(angle), sin(angle))
                let wobble = 1 + 0.008 * sin(3 * angle + 1.1) + 0.006 * sin(5 * angle)
                let corner = 2 / 6.5
                return CGPoint(
                    x: rect.midX + copysign(pow(abs(x), corner), x) * rect.width / 2 * wobble,
                    y: rect.midY + copysign(pow(abs(y), corner * 1.15), y) * rect.height / 2 * wobble
                )
            })
            path.closeSubpath()
        }
    }

    private func tail(_ rect: CGRect, to tip: CGPoint, growing line: CGFloat) -> Path {
        let half = 17 * scale + line
        var (base, end, across, bend) = (CGPoint.zero, tip, CGSize.zero, CGPoint.zero)
        switch side {
        case .left:
            let room = min(40 * scale, rect.height / 2)
            base = CGPoint(x: 16 * scale, y: min(max(tip.y + 8 * scale, room), rect.height - room))
            end.x -= line * 2.2
            across = CGSize(width: 0, height: half)
            bend = CGPoint(x: base.x + (end.x - base.x) * 0.6, y: base.y + (end.y - base.y) * 0.15)
        case .bottom:
            let room = min(60 * scale, rect.width / 2)
            base = CGPoint(x: min(max(tip.x + 26 * scale, room), rect.width - room), y: rect.height - 14 * scale)
            end.y += line * 2.2
            across = CGSize(width: half, height: 0)
            bend = CGPoint(x: base.x + (end.x - base.x) * 0.35, y: base.y + (end.y - base.y) * 0.75)
        }
        return Path { path in
            path.move(to: CGPoint(x: base.x - across.width, y: base.y - across.height))
            path.addQuadCurve(to: end, control: bend)
            path.addQuadCurve(to: CGPoint(x: base.x + across.width, y: base.y + across.height), control: bend)
            path.closeSubpath()
        }
    }
}

/// Texto que aparece letra por letra, sem mudar as quebras de linha.
struct TypedText: View {
    let text: String
    let shown: Int

    var body: some View {
        let line = text.typeset
        let count = max(0, shown)
        BalancedLines {
            Text(line.prefix(count)) + Text(line.dropFirst(count)).foregroundStyle(.clear)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(text)
    }
}

/// Fala da adinha: um balão baixo, ao lado dela, com o botão mordendo a borda.
/// Assim a sala continua visível em cima.
struct SpeechView: View {
    static let lettersPerSecond = 70.0

    struct Line {
        let text: String
        let font: GameFont
        let size: CGFloat
        let color: Color
    }

    @Environment(\.interfaceScale) private var scale
    let stage: Stage
    /// Boca da adinha, de onde sai o rabicho.
    let mouth: CGPoint
    let lines: [Line]
    /// Segundos desde que o balão apareceu.
    let time: Double
    let button: ActionButton

    var body: some View {
        let left = mouth.x + 34 * scale
        let width = min(740 * scale, stage.size.width - left - max(40 * scale, stage.insets.trailing))
        let top = max(16, stage.insets.top)
        let bottom = stage.size.height - max(46 * scale, stage.insets.bottom)
        // Com textos muito grandes o conteúdo passa a rolar.
        ViewThatFits(in: .vertical) {
            text
            ScrollView { text }.padding(.vertical, 14 * scale)
        }
        .padding(.bottom, 26 * scale)
        .frame(width: width)
        .background { BalloonBackground(tip: mouth) }
        .overlay(alignment: .bottomTrailing) {
            button.offset(x: -30 * scale, y: 22 * scale)
        }
        .frame(height: bottom - top, alignment: .bottom)
        .position(x: left + width / 2, y: (top + bottom) / 2)
    }

    private var text: some View {
        VStack(alignment: .leading, spacing: 6 * scale) {
            ForEach(Array(lines.enumerated()), id: \.offset) { index, line in
                let before = lines.prefix(index).reduce(0) { $0 + $1.text.count }
                TypedText(text: line.text, shown: Int(time * Self.lettersPerSecond) - before)
                    .gameFont(line.font, line.size)
                    .foregroundStyle(line.color)
                    .accessibilityAddTraits(line.font == .display ? .isHeader : [])
            }
        }
        .fixedSize(horizontal: false, vertical: true)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 38 * scale)
        .padding(.top, 28 * scale)
        .padding(.bottom, 26 * scale)
    }
}

/// Folhinha de parede com o mês e o assunto do capítulo.
struct CalendarPlaque: View {
    @Environment(\.interfaceScale) private var scale
    let month: String
    let topic: String
    let accent: Color

    var body: some View {
        let line = Theme.outline * scale
        let corner = 14 * scale - line
        VStack(spacing: 0) {
            Text(month)
                .gameFont(.bold, 16)
                .foregroundStyle(.white)
                .padding(.vertical, 3 * scale)
                .frame(maxWidth: .infinity)
                .background(
                    accent, in: .rect(topLeadingRadius: corner, topTrailingRadius: corner)
                )
            Text(topic)
                .gameFont(.display, 24)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 22 * scale)
                .padding(.top, 5 * scale)
                .padding(.bottom, 11 * scale)
        }
        .lineLimit(1)
        .fixedSize()
        .padding(line)
        .background(KeyPlate(radius: 14, lip: 5))
        .overlay(alignment: .top) {
            HStack {
                ring
                Spacer()
                ring
            }
            .padding(.horizontal, 18 * scale)
            .offset(y: -8 * scale)
        }
        .accessibilityElement(children: .combine)
    }

    private var ring: some View {
        Capsule()
            .fill(Theme.paper)
            .strokeBorder(Theme.ink, lineWidth: 2.5 * scale)
            .frame(width: 8 * scale, height: 19 * scale)
    }
}
