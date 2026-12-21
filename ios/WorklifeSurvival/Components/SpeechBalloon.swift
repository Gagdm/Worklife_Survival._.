import SwiftUI

/// Balão de fala com a ponta virada para a adinha.
struct SpeechBalloon<Content: View>: View {
    let stage: Stage
    /// Ponto para onde a ponta do balão aponta.
    let tip: CGPoint
    let content: Content

    init(stage: Stage, tip: CGPoint, @ViewBuilder content: () -> Content) {
        self.stage = stage
        self.tip = tip
        self.content = content()
    }

    private var left: CGFloat { tip.x + max(24, 46 * stage.unit) }
    private var top: CGFloat { max(16, stage.insets.top) }
    private var bottom: CGFloat { tip.y + 30 }
    private var width: CGFloat {
        min(620, stage.size.width - left - max(20, stage.insets.trailing))
    }

    var body: some View {
        // Com textos muito grandes o conteúdo passa a rolar.
        ViewThatFits(in: .vertical) {
            padded
            ScrollView { padded }
        }
        .frame(width: width)
        .cardBackground()
        .background { tail }
        // A base fica sempre perto da adinha, e o balão cresce para cima.
        .frame(height: bottom - top, alignment: .bottom)
        .position(x: left + width / 2, y: (top + bottom) / 2)
    }

    private var padded: some View {
        content
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(22)
    }

    private var tail: some View {
        GeometryReader { proxy in
            let origin = proxy.frame(in: .named(GameView.space)).origin
            let point = CGPoint(x: tip.x - origin.x, y: tip.y - origin.y)
            let base = min(proxy.size.height - 46, max(46, point.y - 10))
            Path { path in
                path.move(to: CGPoint(x: 6, y: base - 18))
                path.addLine(to: CGPoint(x: 6, y: base + 18))
                path.addLine(to: point)
                path.closeSubpath()
            }
            .fill(.white)
        }
    }
}

/// Título e texto usados nos balões, em três níveis de importância.
struct BalloonText: View {
    let eyebrow: String?
    let headline: String
    let paragraphs: [String]
    let accent: Color

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            if let eyebrow {
                Text(eyebrow)
                    .font(.subheadline.weight(.bold))
                    .foregroundStyle(accent)
            }
            Text(headline)
                .font(.title2.weight(.black))
                .foregroundStyle(Theme.ink)
                .accessibilityAddTraits(.isHeader)
            ForEach(paragraphs, id: \.self) { paragraph in
                Text(paragraph)
                    .font(.body.weight(.medium))
                    .foregroundStyle(Theme.secondary)
            }
        }
        .fixedSize(horizontal: false, vertical: true)
    }
}
