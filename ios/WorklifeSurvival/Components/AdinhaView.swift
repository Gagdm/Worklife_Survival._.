import SwiftUI

/// A personagem. A posição é sempre o ponto em que os pés tocam o chão, o que
/// facilita andar, pular e cair.
struct AdinhaView: View {
    enum Pose: String {
        case normal, happy, despair, okays, fallFrame1, fallFrame2
    }

    static let bodyHeight: CGFloat = 390
    static let frame = CGSize(width: 510, height: 450)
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
        SharedAssets.image("adinha/\(pose.rawValue)", height: Self.frame.height * unit)
            .resizable()
            .interpolation(.high)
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

/// Sombra no chão, que encolhe quando ela sai do chão.
struct AdinhaShadow: View {
    let feet: CGPoint
    let height: CGFloat
    var lift: CGFloat = 0

    var body: some View {
        Ellipse()
            .fill(.black.opacity(0.18))
            .frame(width: height * 0.78 * max(0.4, 1 - lift / height), height: height * 0.09)
            .position(feet)
            .accessibilityHidden(true)
    }
}

/// Medidas do passo, iguais às de `adinha.py`.
enum Footstep {
    /// Parte do ciclo em que o pé fica apoiado.
    static let stance = 0.56
    /// Alcance do pé, para a frente e para trás, em unidades da moldura.
    static let reach = 176.0
    /// Distância por ciclo, para uma adinha de altura 1.
    static let cycle = reach / stance / Double(AdinhaView.bodyHeight)

    /// Posição do pé em relação ao quadril.
    ///
    /// No apoio, o pé recua na mesma velocidade em que o corpo avança. No ar,
    /// ele sai pela ponta, passa por baixo do corpo e chega pelo calcanhar.
    static func position(phase: Double, stride: Double) -> (advance: Double, lift: Double, tilt: Double) {
        let phase = phase - phase.rounded(.down)
        let half = reach * stride / 2
        if phase < stance {
            let t = phase / stance
            let heel = max(0, 1 - t / 0.18) * -16
            let toe = pow(max(0, (t - 0.72) / 0.28), 2) * 26
            return (half * (1 - 2 * t), toe * 0.35 * stride, (heel + toe) * stride)
        }
        let t = (phase - stance) / (1 - stance)
        // Curva de Hermite: entra e sai do ar na velocidade do chão, sem tranco.
        let slope = -2 * half * (1 - stance) / stance
        let forward = t * t * (3 - 2 * t)
        let blend = t * (1 - t) * (1 - 2 * t)
        let lift = 34 * sin(.pi * pow(t, 0.8)) + 9 * pow(1 - t, 3)
        return (-half + 2 * half * forward + slope * blend, lift * stride, (26 - 42 * forward) * stride)
    }
}

/// Caminhada para a direita, montada com corpo, folha, braços e pernas.
struct WalkingAdinhaView: View {
    let feet: CGPoint
    let height: CGFloat
    let step: Gait.Moment

    var body: some View {
        Canvas { context, _ in
            var rig = context
            let unit = height / AdinhaView.bodyHeight
            rig.translateBy(x: feet.x, y: feet.y)
            rig.scaleBy(x: unit, y: unit)
            rig.translateBy(x: -262, y: -424)
            draw(in: rig, unit: unit)
        }
        .accessibilityHidden(true)
    }

    /// Daqui em diante, tudo em unidades da moldura do desenho (510 × 450).
    private func draw(in context: GraphicsContext, unit: CGFloat) {
        let (phase, stride) = (step.phase, step.stride)
        let beat = cos(4 * .pi * (phase - 0.07)) // 1 no apoio duplo, -1 na passagem
        let drop = 8 * beat * stride - 13 * min(1, stride * 2)
        let squash = 1 - 0.026 * beat * stride
        let roll = 3.4 * sin(2 * .pi * phase) * stride + 2.6 * stride

        func leg(_ phase: Double, hip: Double, isFar: Bool) {
            let (advance, lift, tilt) = Footstep.position(phase: phase, stride: stride)
            let foot = CGPoint(x: hip + advance, y: 405 - lift)
            let knee = CGPoint(x: hip + advance * 0.42 + lift * 0.9, y: 392 - lift * 0.55)
            // O lado de trás fica mais escuro, para dar profundidade.
            let color = GraphicsContext.Shading.color(isFar ? Color(179, 43, 19) : Theme.red)
            let limb = Path { path in
                path.move(to: CGPoint(x: hip, y: 362 + drop))
                path.addQuadCurve(to: foot, control: knee)
            }
            context.stroke(limb, with: color, style: StrokeStyle(lineWidth: 47, lineCap: .round))
            // Pé arredondado: mais alto no calcanhar, mais fino na ponta.
            let sole = Path { path in
                path.addLines((0..<32).map { index in
                    let angle = Double(index) / 32 * 2 * .pi
                    return CGPoint(x: cos(angle) * 36 + 9, y: sin(angle) * (20 - 3 * cos(angle)))
                })
                path.closeSubpath()
            }
            var layer = context
            layer.translateBy(x: foot.x, y: foot.y)
            layer.rotate(by: .degrees(tilt))
            layer.fill(sole, with: color)
        }

        /// Peça em imagem, girada em torno do pivô.
        func part(
            _ name: String, size: CGSize = AdinhaView.frame, pivot: CGPoint, at point: CGPoint,
            degrees: Double, squash: Double = 1, tint: Double = 1
        ) {
            var layer = context
            layer.translateBy(x: point.x, y: point.y)
            layer.rotate(by: .degrees(degrees))
            layer.scaleBy(x: 1 / squash, y: squash)
            if tint < 1 { layer.addFilter(.colorMultiply(Color(white: tint))) }
            layer.draw(
                SharedAssets.image("adinha/\(name)", height: size.height * unit),
                in: CGRect(x: -pivot.x, y: -pivot.y, width: size.width, height: size.height)
            )
        }

        /// Leva um ponto do corpo para onde ele está depois de girar e achatar.
        func onBody(_ x: Double, _ y: Double) -> CGPoint {
            let (dx, dy) = ((x - 262) / squash, (y - 396) * squash)
            let angle = roll * .pi / 180
            return CGPoint(
                x: 262 + dx * cos(angle) - dy * sin(angle),
                y: 396 + drop + dx * sin(angle) + dy * cos(angle)
            )
        }

        let arm = CGSize(width: 60, height: 90)
        let shoulder = CGPoint(x: 30, y: 20)
        let swing = cos(2 * .pi * (phase - 0.05)) * stride
        part("walkArm", size: arm, pivot: shoulder, at: onBody(424, 262), degrees: 30 * swing + roll, tint: 0.82)
        leg(phase + 0.5, hip: 288, isFar: true)
        leg(phase, hip: 240, isFar: false)
        let waist = CGPoint(x: 262, y: 396)
        part("walkBody", pivot: waist, at: CGPoint(x: 262, y: 396 + drop), degrees: roll, squash: squash)
        // A folha chega um pouco depois do corpo, como uma antena.
        let late = 7 * sin(4 * .pi * (phase - 0.13)) * stride
        part(
            "walkCrown", pivot: CGPoint(x: 280, y: 96), at: onBody(280, 96),
            degrees: roll + late, squash: squash
        )
        part(
            "walkArm", size: arm, pivot: shoulder, at: onBody(100, 258),
            degrees: -34 * swing + roll + 8, tint: 0.925
        )
    }
}
