import SwiftUI

/// A personagem. A posição é sempre o ponto em que os pés tocam o chão, o que
/// facilita andar, pular e cair.
struct AdinhaView: View {
    enum Pose: String {
        case normal, happy, despair, fallFrame1, fallFrame2
        case cheer, awkward, shrug, dizzy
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
    /// Quanto cada pálpebra está fechada, de 0 a 1.
    var eyelids = (left: 0.0, right: 0.0)

    var body: some View {
        let unit = height / Self.bodyHeight
        let width = Self.frame.width * unit / squash
        let tall = Self.frame.height * unit * squash
        SharedAssets.image("adinha/\(pose.rawValue)", height: Self.frame.height * unit)
            .resizable()
            .interpolation(.high)
            .frame(width: width, height: tall)
            .overlay {
                if max(eyelids.left, eyelids.right) > 0.01 {
                    Canvas { context, area in
                        context.scaleBy(x: area.width / Self.frame.width, y: area.height / Self.frame.height)
                        // A pose feliz fica um pouco à esquerda das outras.
                        if pose == .happy { context.translateBy(x: -10, y: 0) }
                        Eyelid.draw(in: context, over: 0, closed: eyelids.left)
                        Eyelid.draw(in: context, over: 1, closed: eyelids.right)
                    }
                }
            }
            .rotationEffect(angle)
            .position(
                x: feet.x - Self.feet.x * unit / squash + width / 2,
                y: feet.y - Self.feet.y * unit * squash + tall / 2
            )
            .accessibilityHidden(true)
    }

    /// Parada, respirando de leve e piscando de vez em quando.
    static func idle(_ pose: Pose, feet: CGPoint, height: CGFloat, time: Double) -> AdinhaView {
        let blinks = [.normal, .happy, .shrug, .awkward].contains(pose)
        let closed = blinks ? Eyelid.blink(at: time) : 0
        return AdinhaView(
            pose: pose,
            feet: feet,
            height: height,
            squash: 1 + 0.012 * sin(time * 2.6),
            eyelids: (closed, closed)
        )
    }
}

/// Pálpebras desenhadas sobre os olhos. Elas descem e sobem até se encontrar.
/// Os tempos e as medidas são os de `adinha.py`.
enum Eyelid {
    // Centro e raio das lentes, na moldura.
    private static let lenses = [CGPoint(x: 175.6, y: 225), CGPoint(x: 341.8, y: 225)]
    private static let radius = 67.0
    // Uma piscada, em segundos.
    private static let close = 0.15
    private static let hold = 0.07
    private static let open = 0.25
    private static let winkHold = 0.38
    /// Trecho da piscadinha em que o olho está totalmente fechado.
    static let winkClosed = close..<(close + winkHold)

    /// Piscadas em intervalos desiguais; uma delas é dupla, como a de gente.
    static func blink(at time: Double) -> Double {
        let moment = time.truncatingRemainder(dividingBy: 11)
        return [2.4, 6.3, 6.85].map { closed(moment - $0, hold: hold) }.max() ?? 0
    }

    static func wink(at time: Double) -> Double { closed(time, hold: winkHold) }

    private static func closed(_ time: Double, hold: Double) -> Double {
        if time < close { return Motion.easeInOut(Motion.progress(time, from: 0, lasting: close)) }
        return 1 - Motion.easeInOut(Motion.progress(time, from: close + hold, lasting: open))
    }

    /// Desenha as pálpebras de um olho, em unidades da moldura (510 × 450).
    static func draw(in context: GraphicsContext, over eye: Int, closed: Double) {
        guard closed > 0.01 else { return }
        let center = lenses[eye]
        func point(_ angle: Double, reach: Double, height: Double) -> CGPoint {
            CGPoint(x: center.x + cos(angle) * reach, y: center.y + sin(angle) * height)
        }
        let ring = (0...20).map { Double($0) / 20 * .pi }
        for side in [-1.0, 1.0] { // pálpebra de cima e de baixo
            let edge = Motion.lerp(side, 0.3, closed)
            let lid = Path { path in
                path.addLines(ring.map { point($0, reach: radius, height: side * radius) })
                path.addLines(ring.reversed().map { point($0, reach: radius, height: edge * radius) })
                path.closeSubpath()
            }
            context.fill(lid, with: .color(Color(236, 152, 137)))
        }
        // O traço engrossa no meio e some nas pontas.
        let crease = (0...16).map { index in
            let t = Double(index) / 16
            let middle = point(
                (0.06 + 0.88 * t) * .pi, reach: radius * 0.74, height: Motion.lerp(-1, 0.3, closed) * 62
            )
            return (middle, sin((0.08 + 0.84 * t) * .pi) * 5.5 * closed)
        }
        let line = Path { path in
            path.addLines(
                crease.map { CGPoint(x: $0.x, y: $0.y - $1) }
                    + crease.reversed().map { CGPoint(x: $0.x, y: $0.y + $1) }
            )
            path.closeSubpath()
        }
        context.fill(line, with: .color(Color(120, 104, 100)))
    }
}

/// Uma piscadinha de um olho só, com o braço levantado e um brilho.
struct WinkingAdinhaView: View {
    var pose = AdinhaView.Pose.cheer
    let feet: CGPoint
    let height: CGFloat
    /// Segundos desde o começo da piscadinha.
    let time: Double
    var squash: CGFloat = 1

    var body: some View {
        let unit = height / AdinhaView.bodyHeight
        let closed = Eyelid.wink(at: time)
        ZStack {
            AdinhaView(
                pose: pose, feet: feet, height: height, squash: squash + 0.02 * closed, eyelids: (0, closed)
            )
            Canvas { context, _ in
                let glow = sin(Motion.progress(time, from: 0.1, lasting: 0.55) * .pi)
                context.drawStar(
                    at: CGPoint(x: feet.x + 152 * unit, y: feet.y - 222 * unit * squash),
                    size: 30 * unit * glow, degrees: time * 160
                )
            }
            .accessibilityHidden(true)
        }
    }
}

/// Como ela recebe o resultado final, com a sombra no chão.
struct ReactionView: View {
    /// Instante que representa a reação quando o movimento está reduzido.
    static let still = 1.85

    let reaction: Story.Reaction
    let feet: CGPoint
    let height: CGFloat
    let time: Double

    var body: some View {
        switch reaction {
        case .dizzy:
            dizzy
        case .awkward:
            let shiver = time.truncatingRemainder(dividingBy: 2.2) < 0.5 ? 1.6 * sin(time * 34) : 0
            AdinhaShadow(feet: feet, height: height)
            AdinhaView.idle(.awkward, feet: CGPoint(x: feet.x + shiver, y: feet.y), height: height, time: time)
        case .shrug:
            AdinhaShadow(feet: feet, height: height)
            shrug
        case .proud:
            let beat = time < 0.7 ? -1 : (time - 0.7).truncatingRemainder(dividingBy: 2.8)
            AdinhaShadow(feet: feet, height: height)
            WinkingAdinhaView(feet: feet, height: height, time: beat, squash: 1.02 + 0.012 * sin(time * 2.6))
        case .party:
            let hops = time.truncatingRemainder(dividingBy: 3.77) < 1.885
            let hop = hops ? 0.13 * height * abs(sin(time * 5)) : 0
            AdinhaShadow(feet: feet, height: height, lift: hop)
            AdinhaView.idle(.happy, feet: CGPoint(x: feet.x, y: feet.y - hop), height: height, time: time)
        }
    }

    /// Ombros sobem com uma mola e descem devagar.
    @ViewBuilder
    private var shrug: some View {
        let beat = time.truncatingRemainder(dividingBy: 2.8) - 0.4
        if (0..<1.5).contains(beat) {
            let settle = Motion.progress(beat, from: 0, lasting: 0.5)
            AdinhaView(
                pose: .shrug, feet: feet, height: height,
                squash: 1.04 - 0.09 * cos(settle * 9) * (1 - settle)
            )
        } else {
            AdinhaView.idle(.normal, feet: feet, height: height, time: time)
        }
    }

    /// Cambaleia, tomba para o lado e fica vendo estrelas.
    @ViewBuilder
    private var dizzy: some View {
        let unit = height / AdinhaView.bodyHeight
        let fall = Motion.easeIn(Motion.progress(time, from: 0.7, lasting: 0.45))
        let bounce = Motion.progress(time, from: 1.15, lasting: 0.6)
        let angle = 7 * sin(time * 9) * (1 - fall) - 80 * fall + 9 * abs(sin(bounce * 7)) * (1 - bounce)
        let turn = angle * .pi / 180
        let center = CGPoint(
            x: feet.x + (199 * sin(turn) + 150 * fall) * unit,
            y: feet.y - (199 * cos(turn) + 192 * abs(sin(turn))) * unit
        )
        AdinhaShadow(
            feet: CGPoint(x: fall > 0 ? center.x : feet.x, y: feet.y), height: height * (1 + 0.12 * fall)
        )
        AdinhaView(
            pose: .dizzy, feet: CGPoint(x: center.x + 4 * unit, y: center.y + 199 * unit),
            height: height, angle: .degrees(angle)
        )
        Canvas { context, _ in
            let show = Motion.easeOut(Motion.progress(time, from: 1.25, lasting: 0.4))
            for index in 0..<4 {
                let orbit = time * 2.6 + Double(index) * .pi / 2
                context.drawStar(
                    at: CGPoint(
                        x: center.x + (cos(orbit) * 170 - 40) * unit,
                        y: center.y + (sin(orbit) * 34 - 215) * unit
                    ),
                    size: 26 * unit * (1 + 0.3 * sin(orbit)) * show,
                    degrees: time * 90 + Double(index) * 30, line: 0.13
                )
            }
        }
        .accessibilityHidden(true)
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
    static let stance = 0.46
    /// Alcance do pé, para a frente e para trás, em unidades da moldura.
    static let reach = 118.0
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
            let heel = max(0, 1 - t / 0.18) * -12
            let toe = pow(max(0, (t - 0.72) / 0.28), 2) * 20
            return (half * (1 - 2 * t), toe * 0.35 * stride, (heel + toe) * stride)
        }
        let t = (phase - stance) / (1 - stance)
        // Curva de Hermite: entra e sai do ar na velocidade do chão, sem tranco.
        let slope = -2 * half * (1 - stance) / stance
        let forward = t * t * (3 - 2 * t)
        let blend = t * (1 - t) * (1 - 2 * t)
        let lift = 19 * sin(.pi * pow(t, 0.85)) + 7 * pow(1 - t, 3)
        return (-half + 2 * half * forward + slope * blend, lift * stride, (20 - 32 * forward) * stride)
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
        // Passinho saltitante: 1 com o peso sobre um pé, -1 no ar, entre um pé e outro.
        let beat = cos(4 * .pi * (phase - Footstep.stance / 2 - 0.02))
        let drop = 5 * beat * stride - 7 * min(1, stride * 2)
        let squash = 1 - 0.03 * beat * stride
        let roll = 3.4 * sin(2 * .pi * phase) * stride + 2.6 * stride

        func leg(_ phase: Double, hip: Double, isFar: Bool) {
            let (advance, lift, tilt) = Footstep.position(phase: phase, stride: stride)
            let foot = CGPoint(x: hip + advance, y: 407 - lift)
            let knee = CGPoint(x: hip + advance * 0.5 + lift * 0.4, y: 392 - lift * 0.6)
            // O lado de trás fica mais escuro, para dar profundidade.
            let color = GraphicsContext.Shading.color(isFar ? Color(179, 43, 19) : Theme.red)
            let limb = Path { path in
                path.move(to: CGPoint(x: hip, y: 370 + drop))
                path.addQuadCurve(to: foot, control: knee)
            }
            context.stroke(limb, with: color, style: StrokeStyle(lineWidth: 46, lineCap: .round))
            // Pé arredondado: mais alto no calcanhar, mais fino na ponta.
            let sole = Path { path in
                path.addLines((0..<32).map { index in
                    let angle = Double(index) / 32 * 2 * .pi
                    return CGPoint(x: cos(angle) * 29 + 5, y: sin(angle) * (18 - 2 * cos(angle)))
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
        leg(phase + 0.5, hip: 284, isFar: true)
        leg(phase, hip: 238, isFar: false)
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
