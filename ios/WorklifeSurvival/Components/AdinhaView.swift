import SwiftUI

/// A personagem. A posição é sempre o ponto em que os pés tocam o chão, o que
/// facilita andar, pular e cair.
struct AdinhaView: View {
    enum Pose: String {
        case normal, happy, despair, okays, fallFrame1, fallFrame2
    }

    static let bodyHeight: CGFloat = 390
    private static let frame = CGSize(width: 510, height: 450)
    private static let feet = CGPoint(x: 259, y: 424)

    let pose: Pose
    let feet: CGPoint
    let height: CGFloat
    /// Menor que 1 achata; maior que 1 estica.
    var squash: CGFloat = 1
    var angle: Angle = .zero

    var body: some View {
        let unit = height / Self.bodyHeight
        let width = Self.frame.width * unit / squash
        let tall = Self.frame.height * unit * squash
        SharedAssets.image("adinha/\(pose.rawValue)")
            .resizable()
            .frame(width: width, height: tall)
            .rotationEffect(angle)
            .position(
                x: feet.x - Self.feet.x * unit / squash + width / 2,
                y: feet.y - Self.feet.y * unit * squash + tall / 2
            )
            .accessibilityHidden(true)
    }

    /// Parada, respirando de leve e piscando de vez em quando.
    static func idle(_ pose: Pose, feet: CGPoint, height: CGFloat, time: Double) -> AdinhaView {
        let blinks = pose == .normal && time.truncatingRemainder(dividingBy: 5) > 4.7
        return AdinhaView(
            pose: blinks ? .okays : pose,
            feet: feet,
            height: height,
            squash: 1 + 0.012 * sin(time * 2.6)
        )
    }
}

/// Caminhada para a direita, montada com corpo, braços e pés separados.
/// Cada unidade de `stride` é um ciclo de dois passos.
struct WalkingAdinhaView: View {
    let feet: CGPoint
    let height: CGFloat
    let stride: Double

    var body: some View {
        Canvas { context, _ in
            let unit = height / AdinhaView.bodyHeight
            let phase = stride * 2 * .pi
            let bob = -9 * abs(sin(phase))
            let swing = cos(phase)

            func place(
                _ part: String, pivot: CGPoint, at point: CGPoint, degrees: Double, isFar: Bool = false
            ) {
                let image = SharedAssets.uiImage("adinha/\(part)")
                var layer = context
                layer.translateBy(
                    x: feet.x + (point.x - 262) * unit,
                    y: feet.y + (point.y - 414) * unit
                )
                layer.rotate(by: .degrees(degrees))
                // O lado de trás fica mais escuro, para dar profundidade.
                if isFar { layer.addFilter(.colorMultiply(Color(white: 0.82))) }
                layer.draw(
                    Image(uiImage: image),
                    in: CGRect(
                        x: -pivot.x * unit, y: -pivot.y * unit,
                        width: image.size.width * unit, height: image.size.height * unit
                    )
                )
            }

            func foot(_ step: Double, hip: Double, isFar: Bool) {
                let lift = max(0, -sin(step)) // o pé sobe quando vai para a frente
                let tilt = 24 * lift * cos(step + 0.9) - 8 * cos(step) * lift
                place(
                    "walkFoot", pivot: CGPoint(x: 40, y: 20),
                    at: CGPoint(x: hip + 42 * cos(step), y: 384 - 26 * lift),
                    degrees: tilt, isFar: isFar
                )
            }

            let shoulder = CGPoint(x: 30, y: 20)
            place("walkArm", pivot: shoulder, at: CGPoint(x: 418, y: 262 + bob), degrees: -28 * swing, isFar: true)
            foot(phase + .pi, hip: 280, isFar: true)
            place(
                "walkBody", pivot: CGPoint(x: 255, y: 400),
                at: CGPoint(x: 255, y: 400 + bob), degrees: 2.2 * sin(phase) + 2
            )
            foot(phase, hip: 242, isFar: false)
            place("walkArm", pivot: shoulder, at: CGPoint(x: 100, y: 260 + bob), degrees: 28 * swing + 12)
        }
        .accessibilityHidden(true)
    }
}
