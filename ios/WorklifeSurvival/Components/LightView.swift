import SwiftUI

/// Luz em volta da adinha, que a separa do fundo.
///
/// A arte é toda chapada, então a profundidade vem da claridade: um halo quente
/// atrás dela e o resto do lugar um pouco mais escuro. Os valores são os de `light.py`.
struct LightView: View, Equatable {
    private static let glowColor = Color(255, 250, 228)
    /// Até onde a penumbra cresce, em raios do halo.
    private static let reach = 2.6

    let center: CGPoint
    let radius: CGFloat
    let size: CGSize
    var glow = 0.62
    var shade = 0.2
    var tone = Color(26, 12, 24)

    var body: some View {
        RadialGradient(
            stops: stops, center: UnitPoint(x: center.x / size.width, y: center.y / size.height),
            startRadius: 0, endRadius: radius * Self.reach
        )
        .frame(width: size.width, height: size.height)
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }

    private var stops: [Gradient.Stop] {
        let steps = (0...8).map { Double($0) / 8 }
        let halo = steps.map { t in
            Gradient.Stop(
                color: Self.glowColor.opacity(glow * (1 - Self.smooth(t, from: 0.3, to: 1))),
                location: t / Self.reach
            )
        }
        let dark = steps.map { t in
            Gradient.Stop(
                color: tone.opacity(shade * Self.smooth(t, from: 0, to: 1)),
                location: (1 + t * (Self.reach - 1)) / Self.reach
            )
        }
        return halo + dark
    }

    private static func smooth(_ value: Double, from start: Double, to end: Double) -> Double {
        let t = min(1, max(0, (value - start) / (end - start)))
        return t * t * (3 - 2 * t)
    }
}

extension LightView {
    /// A luz das salas, medida a partir dos pés dela.
    init(feet: CGPoint, stage: Stage, glow: Double = 0.62) {
        let height = stage.adinhaHeight
        self.init(
            center: CGPoint(x: feet.x, y: feet.y - height * 0.52), radius: height * 1.2,
            size: stage.size, glow: glow
        )
    }
}
