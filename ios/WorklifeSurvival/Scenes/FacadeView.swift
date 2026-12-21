import SwiftUI

/// Fachada do prédio: a caminhada na janela, a tela inicial e a queda.
///
/// Tudo acontece no mesmo cenário, com uma câmera que se move. Por isso a tela
/// "abre" da janela para o título sem nenhum corte.
struct FacadeView: View {
    private static let window = CGRect(x: 494.5, y: 520.5, width: 144, height: 160)
    private static let windows = [520.5, 756.5].flatMap { y in
        [494.5, 684.5, 874.5].map { CGRect(x: $0, y: y, width: 144, height: 160) }
    }
    private static let wall = CGRect(x: 414, y: 446, width: 606, height: 536)
    private static let ledge = CGPoint(x: 580, y: 430)
    private static let start = CGRect(x: 690, y: 278, width: 318, height: 121)
    private static let adinhaHeight = 142.0
    private static let titleColor = Color(red: 62 / 255, green: 27 / 255, blue: 4 / 255)

    // Abertura, em segundos.
    private static let walk = (start: 0.3, end: 2.7)
    private static let open = (start: 3.7, end: 5.3)
    private static let jump = (start: 4.35, end: 5.2)
    private static let titleAt = 5.1
    private static let readyAt = 5.7

    // Queda.
    private static let slip = 0.95
    private static let fallEnd = 2.05
    private static let irisStart = 2.5
    private static let fallDone = 3.15

    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clock = SceneClock()
    let stage: Stage

    private var isFalling: Bool { game.flow.step == .fall }

    var body: some View {
        SceneTimeline(clock: clock) { time in
            let camera = camera(at: time)
            ZStack {
                building(camera)
                if isFalling {
                    title(camera, time: Self.readyAt, isDown: true)
                        .opacity(1 - Motion.progress(time, from: Self.slip, lasting: 0.35))
                    fall(camera, time: time)
                } else {
                    if time < Self.open.end { windowScene(camera, time: time) }
                    title(camera, time: time, isDown: false)
                    adinha(camera, time: time)
                }
            }
            .at(Self.slip, time: isFalling ? time : 0) { game.audio.play(.fall) }
            .at(Self.fallDone, time: isFalling ? time : 0) { game.advance() }
            .at(Self.readyAt, time: isFalling ? 0 : time) { game.hasSeenOpening = true }
        }
        .contentShape(.rect)
        .onTapGesture { if !isFalling { clock.jump(to: Self.readyAt) } }
        .onAppear {
            if game.hasSeenOpening || reduceMotion { clock.jump(to: Self.readyAt) }
        }
        .onChange(of: isFalling) { _, falling in
            guard falling else { return }
            clock.restart()
            if reduceMotion { game.advance() }
        }
    }

    // MARK: - Câmera

    private struct Camera {
        let center: CGPoint
        let zoom: CGFloat
        let size: CGSize

        func point(_ x: CGFloat, _ y: CGFloat) -> CGPoint {
            CGPoint(
                x: (x - center.x) * zoom + size.width / 2,
                y: (y - center.y) * zoom + size.height / 2
            )
        }

        func rect(_ rect: CGRect) -> CGRect {
            CGRect(
                origin: point(rect.minX, rect.minY),
                size: CGSize(width: rect.width * zoom, height: rect.height * zoom)
            )
        }

        /// Zoom em velocidade constante para o olho, seguindo em linha reta.
        func traveling(to end: Camera, _ t: Double) -> Camera {
            let zoom = zoom * pow(end.zoom / self.zoom, t)
            let path = (1 / zoom - 1 / self.zoom) / (1 / end.zoom - 1 / self.zoom)
            return Camera(
                center: CGPoint(
                    x: Motion.lerp(center.x, end.center.x, path),
                    y: Motion.lerp(center.y, end.center.y, path)
                ),
                zoom: zoom,
                size: size
            )
        }
    }

    private func camera(at time: Double) -> Camera {
        let zoom = max(stage.size.width / Stage.world.width, stage.size.height / Stage.world.height)
        let title = Camera(
            center: CGPoint(x: Stage.world.width / 2, y: stage.size.height / zoom / 2),
            zoom: zoom, size: stage.size
        )
        if isFalling {
            let close = Camera(
                center: CGPoint(x: Self.ledge.x, y: fallY(at: time) - 62),
                zoom: zoom * (stage.size.height / stage.size.width < 0.55 ? 2.4 : 3.1),
                size: stage.size
            )
            let t = Motion.progress(time, from: Self.slip + 0.1, lasting: Self.fallEnd - Self.slip - 0.1)
            return title.traveling(to: close, Motion.easeInOut(t))
        }
        let window = Camera(
            center: CGPoint(x: Self.window.midX, y: Self.window.midY),
            zoom: stage.size.height * 0.74 / Self.window.height, size: stage.size
        )
        let t = Motion.progress(time, from: Self.open.start, lasting: Self.open.end - Self.open.start)
        return window.traveling(to: title, Motion.easeInOut(t))
    }

    // MARK: - Cenário

    private func building(_ camera: Camera) -> some View {
        let area = camera.rect(CGRect(origin: .zero, size: Stage.world))
        return ZStack {
            SharedAssets.image("backgrounds/buildingFacade")
                .resizable()
                .frame(width: area.width, height: area.height)
                .position(x: area.midX, y: area.midY)
            // Parede e janelas em formas nítidas, para não borrar no zoom.
            Canvas { context, _ in
                context.fill(Path(camera.rect(Self.wall)), with: .color(Theme.brick))
                for window in Self.windows {
                    context.fill(Path(camera.rect(window)), with: .color(Theme.glass))
                }
            }
        }
        .accessibilityHidden(true)
    }

    /// A adinha passando atrás do vidro, sem aparecer por inteiro.
    private func windowScene(_ camera: Camera, time: Double) -> some View {
        let area = camera.rect(Self.window)
        let detail = 1 - Motion.easeInOut(Motion.progress(time, from: Self.open.start + 0.7, lasting: 0.6))
        let walk = Motion.progress(time, from: Self.walk.start, lasting: Self.walk.end - Self.walk.start)
        // Velocidade constante e uma freada curta no fim.
        let braking = max(0, (walk - 0.8) / 0.2)
        let eased = (min(walk, 0.8) + 0.1 * (1 - pow(1 - braking, 2))) / 0.9
        let feet = camera.point(
            Motion.lerp(Self.window.minX - 78, Self.window.midX, eased), Self.window.maxY + 42
        )
        let height = Self.adinhaHeight * camera.zoom

        return ZStack {
            lamp(camera).opacity(detail)
            if walk < 1 {
                WalkingAdinhaView(feet: feet, height: height, stride: eased * 2.5 + 0.25)
            } else if time < Self.jump.start {
                let settle = 0.05 * sin(Motion.progress(time, from: Self.walk.end, lasting: 0.45) * .pi)
                let crouch = 0.12 * Motion.easeInOut(
                    Motion.progress(time, from: Self.jump.start - 0.3, lasting: 0.3)
                )
                AdinhaView(
                    pose: (3.15...3.5).contains(time) ? .okays : .normal,
                    feet: feet, height: height, squash: 1 - settle - crouch
                )
            }
        }
        .mask { Rectangle().frame(width: area.width, height: area.height).position(x: area.midX, y: area.midY) }
        .accessibilityHidden(true)
    }

    private func lamp(_ camera: Camera) -> some View {
        Canvas { context, _ in
            let origin = camera.point(Self.window.minX + 108, Self.window.minY + 34)
            let zoom = camera.zoom
            func shape(_ points: [(Double, Double)]) -> Path {
                Path { path in
                    path.addLines(points.map { CGPoint(x: origin.x + $0.0 * zoom, y: origin.y + $0.1 * zoom) })
                    path.closeSubpath()
                }
            }
            context.fill(shape([(-9, 0), (9, 0), (27, 62), (-27, 62)]), with: .color(.white.opacity(0.4)))
            let dark = GraphicsContext.Shading.color(Theme.brick.opacity(0.55))
            context.fill(shape([(-0.8, -40), (0.8, -40), (0.8, -9), (-0.8, -9)]), with: dark)
            context.fill(shape([(-4, -9), (4, -9), (12, 0), (-12, 0)]), with: dark)
        }
    }

    // MARK: - Tela inicial

    @ViewBuilder
    private func adinha(_ camera: Camera, time: Double) -> some View {
        let height = Self.adinhaHeight * camera.zoom
        if time >= Self.jump.start, time < Self.jump.end {
            let t = Motion.progress(time, from: Self.jump.start, lasting: Self.jump.end - Self.jump.start)
            let x = Motion.lerp(Self.window.midX, Self.ledge.x, t)
            let y = Motion.lerp(Self.window.maxY + 42, Self.ledge.y, t) - 4 * 190 * t * (1 - t)
            AdinhaView(pose: .happy, feet: camera.point(x, y), height: height, squash: 1.08)
        } else if time >= Self.jump.end {
            let feet = camera.point(Self.ledge.x, Self.ledge.y)
            let landing = Motion.progress(time, from: Self.jump.end, lasting: 0.35)
            if landing < 1 {
                AdinhaView(pose: .happy, feet: feet, height: height, squash: 1 - 0.14 * sin(landing * .pi))
            } else {
                AdinhaView.idle(.normal, feet: feet, height: height, time: reduceMotion ? 0 : time)
            }
        }
    }

    @ViewBuilder
    private func title(_ camera: Camera, time: Double, isDown: Bool) -> some View {
        let show = Motion.progress(time, from: Self.titleAt, lasting: 0.5)
        if show > 0 {
            let button = camera.rect(Self.start)
            let size = 104 * camera.zoom
            Text(game.story.title)
                .font(.system(size: size, weight: .black, design: .rounded))
                .lineLimit(1)
                .minimumScaleFactor(0.5)
                .foregroundStyle(Self.titleColor)
                .opacity(min(1, show * 2))
                .accessibilityAddTraits(.isHeader)
                .position(
                    x: stage.size.width / 2,
                    y: camera.point(0, 88).y - (1 - Motion.spring(show)) * 40
                )
            Button(game.story.ui.start) {
                game.audio.play(.tap)
                game.advance()
            }
            .buttonStyle(StartButtonStyle(isDown: isDown))
            // O estilo mostra só a arte, então o nome precisa ser informado.
            .accessibilityLabel(game.story.ui.start)
            .frame(width: button.width, height: button.height)
            .scaleEffect(max(0.01, Motion.spring(Motion.progress(time, from: Self.titleAt + 0.15, lasting: 0.45))))
            .position(x: button.midX, y: button.midY)
            .disabled(isDown)
        }
    }

    // MARK: - Queda

    private func fallY(at time: Double) -> Double {
        let t = Motion.progress(time, from: Self.slip, lasting: Self.fallEnd - Self.slip)
        return Self.ledge.y + Motion.easeIn(t) * 380
    }

    /// Vira de costas, balança a bundinha, escorrega e cai até o close.
    @ViewBuilder
    private func fall(_ camera: Camera, time: Double) -> some View {
        let height = Self.adinhaHeight * camera.zoom
        let feet = camera.point(Self.ledge.x, fallY(at: time))
        if time < Self.slip {
            let wiggle = sin((time - 0.2) * 22) * Motion.progress(time, from: 0.2, lasting: 0.1)
            AdinhaView(
                pose: .fallFrame1, feet: CGPoint(x: feet.x + wiggle * 4, y: feet.y),
                height: height, squash: 0.97, angle: .degrees(wiggle * 7)
            )
        } else {
            let shake = sin(time * 26)
            speedLines(time: time)
            AdinhaView(
                pose: Int(time * 9).isMultiple(of: 2) ? .fallFrame2 : .fallFrame1,
                feet: CGPoint(x: feet.x + shake * 2, y: feet.y),
                height: height, squash: 1.05, angle: .degrees(shake * 3)
            )
            let closing = Motion.progress(time, from: Self.irisStart, lasting: Self.fallDone - 0.1 - Self.irisStart)
            if closing > 0 {
                Iris(
                    center: CGPoint(x: feet.x, y: feet.y - height * 0.2),
                    opening: 1 - Motion.easeOut(closing)
                )
            }
        }
    }

    private func speedLines(time: Double) -> some View {
        Canvas { context, size in
            for index in 0..<9 {
                let step = Double(index)
                let x = (step * 0.618).truncatingRemainder(dividingBy: 1) * size.width
                let run = size.height + 120
                let y = size.height - (time * (900 + step * 80) + step * 97).truncatingRemainder(dividingBy: run)
                let line = CGRect(x: x, y: y, width: 3, height: 80)
                context.fill(Path(roundedRect: line, cornerRadius: 1.5), with: .color(.white.opacity(0.45)))
            }
        }
        .accessibilityHidden(true)
    }
}
