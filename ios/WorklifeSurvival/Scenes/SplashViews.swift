import SwiftUI

// O estúdio termina em branco, a cor de fundo da Academy, então uma abertura
// continua na outra sem piscar. Um toque pula cada uma.

/// LGBTarde: um fim de tarde com as cores do arco-íris.
///
/// A maçã cai no horizonte e se parte. Com o impacto, o arco-íris abre como um
/// sol se pondo, e as letras caem do céu ao redor da maçã, que vira o "a".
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
        let before = studio.before.map { Sign(String($0), size: Self.letterSize * stage.unit) }
        let after = studio.after.map { Sign(String($0), size: Self.letterSize * stage.unit) }

        SceneTimeline(clock: clock) { time in
            let unit = stage.unit
            let area = CGSize(width: stage.size.width / unit, height: stage.size.height / unit)
            let horizon = area.height * 0.68
            Canvas { context, _ in
                // Medidas para uma tela de 1280 × 800, iguais às da versão Python.
                context.scaleBy(x: unit, y: unit)
                let sky = Motion.easeOut(Motion.progress(time, from: 0, lasting: 0.35))
                context.fill(Path(CGRect(origin: .zero, size: area)), with: .color(Self.sky.opacity(sky)))
                drawRainbow(in: context, area: area, horizon: horizon, time: time)
                drawSea(in: context, area: area, horizon: horizon, time: time)
            }
            .overlay { name(before: before, after: after, area: area, horizon: horizon, time: time) }
            .overlay {
                let closing = Motion.progress(time, from: Self.close, lasting: Self.end - Self.close - 0.05)
                if closing > 0 {
                    let radius = Motion.easeIn(closing) * hypot(area.width, area.height) * unit
                    Circle()
                        .fill(.white)
                        .frame(width: radius * 2, height: radius * 2)
                        .position(x: stage.size.width / 2, y: (horizon - 60) * unit)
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

    /// Altura acima da água, em uma onda que passa pelas letras. Nunca é negativa.
    private static func hover(_ index: Int, time: Double) -> Double {
        3.5 * (1 + sin(time * 2.4 - Double(index) * 0.8))
    }

    /// O nome em peças prontas, que só mudam de lugar a cada quadro.
    private func name(
        before: [Sign], after: [Sign], area: CGSize, horizon: CGFloat, time: Double
    ) -> some View {
        let unit = stage.unit
        let signs: [Sign?] = before + [nil] + after
        let widths = signs.map { $0.map { $0.width / unit + 15 } ?? Self.appleSlot }
        let left = area.width / 2 - widths.reduce(0, +) / 2
        // O contorno também fica acima da linha do mar: nada do nome entra na água.
        let rest = horizon - Self.letterSize * 0.145
        return ZStack {
            ForEach(signs.indices, id: \.self) { index in
                let begin = Self.merge + 0.12 + abs(Double(index - before.count)) * 0.075
                let fall = Motion.progress(time, from: begin, lasting: 0.6)
                if let sign = signs[index], fall > 0 {
                    let height = (1 - Motion.bounce(fall)) * horizon + Self.hover(index, time: time) * fall
                    let x = left + widths[..<index].reduce(0, +) + widths[index] / 2
                    SignView(
                        sign: sign, x: x * unit, baseline: (rest - height) * unit,
                        color: .white, ink: Theme.ink
                    )
                }
            }
            appleView(
                slot: left + widths[..<before.count].reduce(0, +) + Self.appleSlot / 2 - 2,
                index: before.count, area: area, horizon: horizon, time: time
            )
        }
    }

    private func appleView(
        slot: CGFloat, index: Int, area: CGSize, horizon: CGFloat, time: Double
    ) -> some View {
        let merge = Motion.easeInOut(Motion.progress(time, from: Self.merge, lasting: 0.55))
        let fall = Motion.easeIn(Motion.progress(time, from: 0, lasting: Self.drop))
        let box = Motion.lerp(400, 160, merge)
        let frame = Int(max(0, time - Self.drop) * 30 * 1.25)
        // Depois que o nome se forma, ela flutua no mesmo ritmo das letras vizinhas.
        let floating = Motion.progress(time, from: Self.merge + 0.4, lasting: 0.6)
        // A maçã termina a 43,6% do centro do quadro, e encosta na linha do mar.
        let float = horizon - box * 0.436 - Self.hover(index, time: time) * floating
        let picture = frame < Self.lastFrame
            ? apple.image(frame)
            : SharedAssets.image("animations/apple/057", height: box * stage.unit)
        return picture
            .resizable()
            .interpolation(.high)
            .frame(width: box * stage.unit, height: box * stage.unit)
            .position(
                x: Motion.lerp(area.width / 2, slot, merge) * stage.unit,
                y: Motion.lerp(-260, float, fall) * stage.unit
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
