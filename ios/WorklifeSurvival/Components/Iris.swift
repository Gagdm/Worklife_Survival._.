import SwiftUI

/// Fecha (0) ou abre (1) a cena em um círculo, como nos desenhos animados.
struct Iris: View {
    let center: CGPoint
    let opening: Double

    var body: some View {
        Canvas { context, size in
            let radius = opening * hypot(size.width, size.height)
            var shape = Path(CGRect(origin: .zero, size: size))
            shape.addEllipse(
                in: CGRect(
                    x: center.x - radius, y: center.y - radius, width: radius * 2, height: radius * 2
                )
            )
            context.fill(shape, with: .color(Theme.ink), style: FillStyle(eoFill: true))
        }
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }
}
