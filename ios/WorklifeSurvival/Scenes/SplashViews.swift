import SwiftUI

// O estúdio termina em branco, a cor de fundo da Academy, então uma abertura
// continua na outra sem piscar. Um toque pula cada uma.

/// LGBTarde: um fim de tarde com as cores do arco-íris.
///
/// A maçã cai no horizonte e se parte. Com o impacto, o arco-íris abre como um
/// sol se pondo, e as letras saltam do mar ao redor da maçã, que vira o "a".
struct StudioSplashView: View {
    private static let drop = 0.45
    private static let burst = 0.5
    private static let merge = 1.75
    private static let close = 4.55
    private static let end = 5.1
    private static let lastFrame = 57

    private static let sky = Color(255, 233, 194)
    private static let sea = Color(47, 38, 92)
    // De fora para dentro, na ordem do arco-íris.
    private static let bands = [
        Color(218, 52, 23), Color(255, 138, 38), Color(255, 201, 60),
        Color(110, 184, 48), Color(46, 158, 224), Color(128, 78, 190),
    ]
    private static let letterSize: CGFloat = 158
    private static let appleSlot: CGFloat = 134 // espaço da maçã no lugar da letra "a"

    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clock = SceneClock()
    @State private var apple = FrameStrip("apple", last: lastFrame)
    let stage: Stage

    var body: some View {
        let studio = game.story.studio
        let before = studio.before.map { Sign(String($0), size: Self.letterSize) }
        let after = studio.after.map { Sign(String($0), size: Self.letterSize) }

        SceneTimeline(clock: clock) { time in
            Canvas { context, size in
                // Medidas para uma tela de 1280 × 800, iguais às da versão Python.
                context.scaleBy(x: stage.unit, y: stage.unit)
                let area = CGSize(width: size.width / stage.unit, height: size.height / stage.unit)
                let horizon = area.height * 0.68
                let sky = Motion.easeOut(Motion.progress(time, from: 0, lasting: 0.35))
                context.fill(Path(CGRect(origin: .zero, size: area)), with: .color(Self.sky.opacity(sky)))
                drawRainbow(in: context, area: area, horizon: horizon, time: time)
                drawSea(in: context, area: area, horizon: horizon, time: time)
                drawName(in: context, before: before, after: after, area: area, horizon: horizon, time: time)
                let closing = Motion.progress(time, from: Self.close, lasting: Self.end - Self.close - 0.05)
                if closing > 0 {
                    let radius = Motion.easeIn(closing) * hypot(area.width, area.height)
                    context.fill(
                        circle(CGPoint(x: area.width / 2, y: horizon - 60), radius), with: .color(.white)
                    )
                }
            }
            .at(Self.drop - 0.05, time: time) { game.audio.play(.land) }
            .at(Self.merge + 0.2, time: time) { game.audio.play(.correct) }
            .at(Self.end, time: time) { game.advance() }
        }
        .background(.white)
        .contentShape(.rect)
        .onTapGesture { game.advance() }
        .onAppear { if reduceMotion { clock.jump(to: Self.merge + 1.5) } }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(game.story.studio.name)
        .accessibilityHint(game.story.ui.skip)
        .accessibilityAddTraits(.isButton)
    }

    private func circle(_ center: CGPoint, _ radius: Double) -> Path {
        Path(ellipseIn: CGRect(x: center.x - radius, y: center.y - radius, width: radius * 2, height: radius * 2))
    }

    private func drawRainbow(in context: GraphicsContext, area: CGSize, horizon: CGFloat, time: Double) {
        let center = CGPoint(x: area.width / 2, y: horizon)
        for (index, color) in Self.bands.enumerated() {
            let order = Double(index)
            let opening = Motion.spring(Motion.progress(time, from: Self.burst + order * 0.07, lasting: 0.9))
            guard opening > 0 else { continue }
            // Cada faixa respira de leve, em tempos diferentes.
            let sway = 5 * sin(time * 1.7 - order * 0.7) * min(1, opening)
            context.fill(circle(center, (520 - order * 62) * opening + sway), with: .color(color))
        }
        let sun = Motion.spring(Motion.progress(time, from: Self.burst + 0.45, lasting: 0.8))
        if sun > 0 { context.fill(circle(center, 152 * sun), with: .color(Theme.paper)) }
    }

    /// O mar, com o reflexo do arco-íris em traços que ondulam.
    private func drawSea(in context: GraphicsContext, area: CGSize, horizon: CGFloat, time: Double) {
        let rise = (1 - Motion.easeOut(Motion.progress(time, from: 0, lasting: 0.4))) * area.height * 0.4
        let water = CGRect(x: 0, y: horizon + rise, width: area.width, height: area.height)
        context.fill(Path(water), with: .color(Self.sea))
        let middle = area.width / 2
        for row in 0..<7 {
            let line = Double(row)
            for index in -5..<7 {
                let column = Double(index)
                let order = abs(column - 0.5) + line * 0.8
                let start = Self.burst + 0.35 + order * 0.07
                let show = Motion.easeOut(Motion.progress(time, from: start, lasting: 0.5))
                guard show > 0 else { continue }
                let drift = 14 * sin(time * 1.5 + line * 1.3 + column)
                let width = (92 - line * 7 + 26 * sin(column * 2.4 + line)) * show
                let x = middle - 58 + column * 118 + (row.isMultiple(of: 2) ? 0 : 58) + drift
                // O brilho se concentra embaixo do sol e afina com a distância.
                let reach = max(0, 1 - abs(x - middle) / (600 - line * 62))
                let fade = pow(reach, 0.8) * (1 - line * 0.07)
                let bar = CGRect(x: x - width / 2, y: horizon + 26 + line * 31, width: width, height: 9)
                let band = Self.bands[(row * 2 + index + 6) % Self.bands.count]
                context.fill(Path(roundedRect: bar, cornerRadius: 4.5), with: .color(band.opacity(fade)))
            }
        }
    }

    private func drawName(
        in context: GraphicsContext, before: [Sign], after: [Sign],
        area: CGSize, horizon: CGFloat, time: Double
    ) {
        let middle = area.width / 2
        let signs: [Sign?] = before + [nil] + after
        func width(_ sign: Sign?) -> CGFloat { sign.map { $0.width + 15 } ?? Self.appleSlot }

        // Só aparece a parte acima da linha do mar.
        var sky = context
        sky.clip(to: Path(CGRect(x: 0, y: 0, width: area.width, height: horizon)))
        var x = middle - signs.reduce(0) { $0 + width($1) } / 2
        var slot = middle
        for (index, sign) in signs.enumerated() {
            defer { x += width(sign) }
            guard let sign else {
                slot = x + Self.appleSlot / 2 - 2
                continue
            }
            let begin = Self.merge + 0.12 + abs(Double(index - before.count)) * 0.075
            let jump = Motion.spring(Motion.progress(time, from: begin, lasting: 0.75))
            guard jump > 0 else { continue }
            let hop = 5 * sin(time * 2.4 - Double(index) * 0.8) * min(1, jump)
            let baseline = horizon + (1 - jump) * Self.letterSize * 1.15 + 4 + hop
            sign.draw(in: sky, x: x + width(sign) / 2, baseline: baseline, color: .white, ink: Theme.ink)
        }

        let merge = Motion.easeInOut(Motion.progress(time, from: Self.merge, lasting: 0.55))
        let fall = Motion.easeIn(Motion.progress(time, from: 0, lasting: Self.drop))
        let box = Motion.lerp(400, 160, merge)
        let frame = Int(max(0, time - Self.drop) * 30 * 1.25)
        // Depois que o nome se forma, ela boia no mesmo ritmo das letras vizinhas.
        let floating = Motion.progress(time, from: Self.merge + 0.4, lasting: 0.6)
        let hop = 5 * sin(time * 2.4 - Double(before.count) * 0.8) * floating
        // O desenho ocupa 84% do quadro; a base da maçã encosta na água.
        let rest = horizon - box * 0.42 + Motion.lerp(12, 3, merge)
        let center = CGPoint(
            x: Motion.lerp(middle, slot, merge), y: Motion.lerp(-260, rest, fall) + hop
        )
        let picture = frame < Self.lastFrame
            ? apple.image(frame)
            : SharedAssets.image("animations/apple/057", height: box * stage.unit)
        // Como as letras, só aparece a parte acima da linha do mar.
        var air = context
        air.clip(to: Path(CGRect(x: 0, y: -400, width: area.width, height: 400 + horizon + (1 - merge) * 60)))
        air.draw(
            picture, in: CGRect(x: center.x - box / 2, y: center.y - box / 2, width: box, height: box)
        )
    }
}

/// A maçã vira corações; quando eles viram maçã de novo, entra o nome.
struct AcademySplashView: View {
    private static let caption = 3.25
    private static let end = 5.4
    private static let lastFrame = 131

    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clock = SceneClock()
    @State private var heart = FrameStrip("heart", last: lastFrame)
    let stage: Stage

    var body: some View {
        SceneTimeline(clock: clock) { time in
            let show = Motion.easeOut(Motion.progress(time, from: Self.caption, lasting: 0.6))
            let enter = Motion.progress(time, from: 0, lasting: 0.3)
            let exit = Motion.easeInOut(Motion.progress(time, from: Self.end - 0.4, lasting: 0.4))
            let center = stage.size.height * 0.42
            let size = 560 * stage.unit
            ZStack {
                heart.image(Int(time * 30))
                    .resizable()
                    .interpolation(.high)
                    .frame(width: size, height: size)
                    .position(x: stage.size.width / 2, y: center)
                VStack(spacing: 4 * stage.interface) {
                    Text(game.story.academy.name)
                        .gameFont(.bold, 36)
                        .foregroundStyle(Theme.ink)
                    Text(game.story.academy.years)
                        .gameFont(.medium, 24)
                        .foregroundStyle(Theme.secondary)
                }
                .offset(y: (1 - show) * 14)
                .opacity(show)
                .position(x: stage.size.width / 2, y: center + 150 * stage.unit + 40 * stage.interface)
            }
            .opacity(enter * (1 - exit))
            .at(Self.end, time: time) { game.advance() }
        }
        .background(.white)
        .contentShape(.rect)
        .onTapGesture { game.advance() }
        .onAppear { if reduceMotion { clock.jump(to: Self.caption + 0.4) } }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(game.story.academy.name), \(game.story.academy.years)")
        .accessibilityHint(game.story.ui.skip)
        .accessibilityAddTraits(.isButton)
    }
}
