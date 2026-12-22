import SwiftUI

/// Fachada do prédio: a caminhada na janela, a tela inicial e a queda.
///
/// Tudo acontece no mesmo cenário, com uma câmera que se move. Por isso a tela
/// "abre" da janela para o título sem nenhum corte. Título, adinha e botão ficam
/// no eixo do prédio, e a cidade fica em camadas atrás dele.
struct FacadeView: View {
    private static let axis = 756.0
    private static let window = CGRect(x: 684.5, y: 520.5, width: 144, height: 160)
    private static let floor = window.maxY + 46
    private static let ledge = CGPoint(x: axis, y: 433) // o palco do letreiro
    private static let start = CGRect(x: axis - 158, y: 468, width: 316, height: 112)
    private static let adinhaHeight = 154.0
    private static let walkFrom = window.minX - 92

    // Abertura, em segundos.
    private static let walk = (start: 0.3, end: 2.3)
    private static let open = (start: 3.2, end: 4.9)
    private static let jump = (start: 3.85, end: 4.7)
    private static let winkAt = 2.6
    private static let titleAt = 4.65
    private static let readyAt = 5.3

    // Queda.
    private static let slip = 0.95
    private static let fallEnd = 2.05
    private static let irisStart = 2.5
    private static let fallDone = 3.15

    private static let gait = Gait(
        distance: window.midX - walkFrom, duration: walk.end - walk.start,
        cycle: Footstep.cycle * adinhaHeight, start: walk.start
    )

    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clock = SceneClock()
    @State private var opened = Date.now
    /// O relógio só recomeça depois que o passo muda. Até lá, a queda está no instante 0.
    @State private var hasFallBegun = false
    let stage: Stage

    private var isFalling: Bool { game.flow.step == .fall }

    var body: some View {
        let sign = Sign(game.story.title, size: 118 * home.zoom, fitting: stage.titleWidth)
        SceneTimeline(clock: clock) { elapsed in
            let time = isFalling && !hasFallBegun ? 0 : elapsed
            let camera = camera(at: time)
            // As nuvens seguem um relógio próprio, que não recomeça na queda.
            let clouds = reduceMotion ? 0 : Date.now.timeIntervalSince(opened)
            ZStack {
                city(camera, time: clouds)
                if !isFalling, time < Self.open.end { windowScene(camera, time: time) }
                Canvas { context, _ in context.drawGarden(camera: camera, home: home, time: clouds) }
                if isFalling {
                    title(camera, sign: sign, time: Self.readyAt)
                        .opacity(1 - Motion.progress(time, from: Self.slip, lasting: 0.35))
                    fall(camera, time: time)
                } else {
                    title(camera, sign: sign, time: time)
                    adinha(camera, time: time)
                    if time >= Self.open.end {
                        Canvas { context, _ in context.drawLeaves(home: home, time: clouds) }
                            .allowsHitTesting(false)
                            .accessibilityHidden(true)
                    }
                    settingsButton(time: time)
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
            if falling { clock.restart() }
            hasFallBegun = falling
            guard falling else { return }
            if reduceMotion { game.advance() }
        }
    }

    // MARK: - Câmera

    /// Enquadramento da tela inicial.
    private var home: Camera {
        let zoom = max(stage.size.width / Stage.world.width, stage.size.height / Stage.world.height)
        return Camera(
            center: CGPoint(x: Stage.world.width / 2, y: stage.size.height / zoom / 2),
            zoom: zoom, size: stage.size
        )
    }

    private func camera(at time: Double) -> Camera {
        if isFalling {
            let close = Camera(
                center: CGPoint(x: Self.ledge.x, y: fallY(at: time) - 62),
                zoom: home.zoom * (stage.size.height / stage.size.width < 0.55 ? 2.4 : 3.1),
                size: stage.size
            )
            let t = Motion.progress(time, from: Self.slip + 0.1, lasting: Self.fallEnd - Self.slip - 0.1)
            return home.traveling(to: close, Motion.easeInOut(t))
        }
        let window = Camera(
            center: CGPoint(x: Self.window.midX, y: Self.window.midY),
            zoom: stage.size.height * 0.74 / Self.window.height, size: stage.size
        )
        return window.traveling(to: home, opening(at: time))
    }

    private func opening(at time: Double) -> Double {
        Motion.easeInOut(Motion.progress(time, from: Self.open.start, lasting: Self.open.end - Self.open.start))
    }

    // MARK: - Cidade

    /// Embaixo fica a cidade da tela inicial, já pronta, onde só as nuvens se movem.
    /// Enquanto a câmera anda, outra cidade é desenhada por cima.
    @ViewBuilder
    private func city(_ camera: Camera, time: Double) -> some View {
        StillCityView(part: .sky, home: home).equatable()
        let isStill = abs(camera.zoom / home.zoom - 1) < 1e-6
        if isStill { Canvas { context, _ in context.drawPart(.clouds, home: home, time: time) } }
        StillCityView(part: .buildings, home: home).equatable()
        if !isStill { Canvas { context, _ in context.drawCity(camera: camera, home: home, time: time) } }
    }

    // MARK: - Janela

    /// A adinha passando atrás do vidro, sem aparecer por inteiro.
    private func windowScene(_ camera: Camera, time: Double) -> some View {
        let area = camera.rect(Self.window)
        let step = Self.gait.at(time)
        let feet = camera.point(Self.walkFrom + step.distance, Self.floor)
        let height = Self.adinhaHeight * camera.zoom

        return ZStack {
            Canvas { context, _ in context.draw(Scenery.shared.room, camera: camera) }
            if time < Self.walk.end {
                WalkingAdinhaView(feet: feet, height: height, step: step)
            } else if time < Self.jump.start {
                let settle = Motion.progress(time, from: Self.walk.end, lasting: 0.45)
                let bounce = 0.03 * cos(settle * 7) * (1 - settle)
                let crouch = Motion.easeInOut(Motion.progress(time, from: Self.jump.start - 0.3, lasting: 0.3))
                let wink = time - Self.winkAt
                // De braço abaixado o olho é o mesmo, então a troca não aparece.
                WinkingAdinhaView(
                    pose: Eyelid.winkClosed.contains(wink) ? .cheer : .normal,
                    feet: feet, height: height, time: wink, squash: 1 - bounce - 0.07 * crouch
                )
            }
        }
        .mask { Rectangle().frame(width: area.width, height: area.height).position(x: area.midX, y: area.midY) }
        .accessibilityHidden(true)
    }

    // MARK: - Tela inicial

    @ViewBuilder
    private func adinha(_ camera: Camera, time: Double) -> some View {
        let height = Self.adinhaHeight * camera.zoom
        if time >= Self.jump.start, time < Self.jump.end {
            let t = Motion.progress(time, from: Self.jump.start, lasting: Self.jump.end - Self.jump.start)
            let y = Motion.lerp(Self.floor, Self.ledge.y, t) - 4 * 150 * t * (1 - t)
            AdinhaView(
                pose: .happy, feet: camera.point(Self.axis, y), height: height,
                squash: 1.05 - 0.08 * sin(t * .pi)
            )
        } else if time >= Self.jump.end {
            let feet = camera.point(Self.ledge.x, Self.ledge.y)
            let landing = Motion.progress(time, from: Self.jump.end, lasting: 0.35)
            if landing < 1 {
                AdinhaView(pose: .happy, feet: feet, height: height, squash: 1 - 0.07 * sin(landing * .pi))
            } else {
                AdinhaView.idle(.normal, feet: feet, height: height, time: reduceMotion ? 0 : time)
            }
        }
    }

    @ViewBuilder
    private func title(_ camera: Camera, sign: Sign, time: Double) -> some View {
        let show = Motion.progress(time, from: Self.titleAt, lasting: 0.55)
        if show > 0 {
            // 97% da altura da letra: distância do topo até a linha de base.
            // Se ele encolher para não encostar no botão, continua no meio da faixa que ocuparia.
            let top = camera.point(0, 26).y + (118 * home.zoom - sign.size) / 2
            let baseline = top - (1 - Motion.spring(show)) * 90 * home.zoom + sign.size * 0.97
            Canvas { context, _ in
                sign.draw(
                    in: context, x: camera.point(Self.axis, 0).x, baseline: baseline,
                    color: Theme.paper, ink: Theme.titleInk
                )
            }
            .compositingGroup()
            .opacity(min(1, show * 2))
            .accessibilityElement()
            .accessibilityLabel(game.story.title)
            .accessibilityAddTraits(.isHeader)
            startButton(camera, time: time)
        }
    }

    /// Fica no canto da pausa, onde os outros menus também se abrem.
    @ViewBuilder
    private func settingsButton(time: Double) -> some View {
        if time >= Self.readyAt {
            IconButton(icon: "gearshape.fill", label: game.story.ui.settings) {
                game.audio.play(.tap)
                game.setSettings(shown: true)
            }
            .padding(.leading, stage.controlInset.width)
            .padding(.top, stage.controlInset.height)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            .transition(.opacity)
        }
    }

    /// O Start é uma placa pendurada no palco, que desce por duas cordas.
    @ViewBuilder
    private func startButton(_ camera: Camera, time: Double) -> some View {
        let drop = Motion.spring(Motion.progress(time, from: Self.titleAt + 0.15, lasting: 0.6))
        if drop > 0 {
            let place = camera.rect(Self.start)
            let rect = place.offsetBy(dx: 0, dy: (drop - 1) * place.height * 0.9)
            let hook = camera.point(0, 445).y
            Path { path in
                for side in [-1.0, 1.0] {
                    let x = rect.midX + side * rect.width * 0.24
                    path.move(to: CGPoint(x: x, y: hook))
                    path.addLine(to: CGPoint(x: x, y: max(hook, rect.minY + 6)))
                }
            }
            .stroke(Theme.ink, lineWidth: 4 * stage.interface)
            .accessibilityHidden(true)
            KeyButton(radius: 24) {
                game.audio.play(.tap)
                game.advance()
            } label: {
                Text(game.story.ui.start)
                    .font(GameFont.display.font(size: rect.height * 0.46))
                    .foregroundStyle(.white)
                    .frame(width: rect.width, height: rect.height - Theme.lip * stage.interface)
            }
            .position(x: rect.midX, y: rect.midY)
            .allowsHitTesting(!isFalling)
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
