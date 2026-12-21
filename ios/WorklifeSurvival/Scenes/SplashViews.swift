import SwiftUI

// As duas aberturas usam fundo branco, o mesmo da tela de lançamento, então uma
// continua na outra sem piscar. Um toque pula cada uma.

/// A maçã partida cai, se abre e vira a letra "a" de LGBTarde.
struct StudioSplashView: View {
    private static let drop = 0.45
    private static let merge = 1.75
    private static let end = 4.1
    private static let lastFrame = 57

    @Environment(GameModel.self) private var game
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clock = SceneClock()
    let stage: Stage

    var body: some View {
        SceneTimeline(clock: clock) { time in
            let unit = stage.unit * 1.15
            let merge = Motion.easeInOut(Motion.progress(time, from: Self.merge, lasting: 0.6))
            let reveal = Motion.easeOut(Motion.progress(time, from: Self.merge + 0.25, lasting: 0.6))
            let exit = Motion.easeInOut(Motion.progress(time, from: Self.end - 0.4, lasting: 0.4))
            HStack(spacing: 0) {
                letters(game.story.studio.before, unit: unit)
                    .offset(x: (1 - reveal) * 70 * unit)
                    .opacity(reveal)
                // Espaço da maçã, no lugar da letra "a".
                Color.clear.frame(width: 126 * unit, height: 10)
                    .overlay { apple(time: time, merge: merge, unit: unit) }
                    .zIndex(1)
                letters(game.story.studio.after, unit: unit)
                    .offset(x: (reveal - 1) * 70 * unit)
                    .opacity(reveal)
            }
            .fixedSize()
            .frame(width: stage.size.width, height: stage.size.height)
            .coordinateSpace(.named("studio"))
            .opacity(1 - exit)
            .at(Self.drop - 0.05, time: time) { game.audio.play(.land) }
            .at(Self.end, time: time) { game.advance() }
        }
        .background(.white)
        .contentShape(.rect)
        .onTapGesture { game.advance() }
        .onAppear { if reduceMotion { clock.jump(to: Self.merge + 0.6) } }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(game.story.studio.name)
        .accessibilityHint(game.story.ui.skip)
        .accessibilityAddTraits(.isButton)
    }

    private func letters(_ text: String, unit: CGFloat) -> some View {
        Text(text)
            .font(.system(size: 144 * unit, weight: .black, design: .rounded))
            .foregroundStyle(Theme.ink)
    }

    private func apple(time: Double, merge: Double, unit: CGFloat) -> some View {
        let fall = Motion.easeIn(Motion.progress(time, from: 0, lasting: Self.drop))
        let frame = min(Self.lastFrame, Int(max(0, time - Self.drop) * 30 * 1.25))
        let size = Motion.lerp(430, 150, merge) * unit
        return GeometryReader { proxy in
            // Antes de assumir o lugar da letra, a maçã fica no centro da tela.
            let slot = proxy.frame(in: .named("studio"))
            let center = stage.size.width / 2 - slot.minX
            SharedAssets.frame("apple", frame)
                .resizable()
                .frame(width: size, height: size)
                .position(
                    x: Motion.lerp(center, slot.width / 2, merge),
                    y: slot.height / 2 + Motion.lerp(0, 9 * unit, merge)
                        - (1 - fall) * (stage.size.height / 2 + 260 * unit)
                )
        }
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
    let stage: Stage

    var body: some View {
        SceneTimeline(clock: clock) { time in
            let show = Motion.easeOut(Motion.progress(time, from: Self.caption, lasting: 0.6))
            let enter = Motion.progress(time, from: 0, lasting: 0.3)
            let exit = Motion.easeInOut(Motion.progress(time, from: Self.end - 0.4, lasting: 0.4))
            let center = stage.size.height * 0.41
            let size = 600 * stage.unit
            ZStack {
                SharedAssets.frame("heart", min(Self.lastFrame, Int(time * 30)))
                    .resizable()
                    .frame(width: size, height: size)
                    .position(x: stage.size.width / 2, y: center)
                VStack(spacing: 4) {
                    Text(game.story.academy.name)
                        .font(.title.weight(.bold))
                        .foregroundStyle(Theme.ink)
                    Text(game.story.academy.years)
                        .font(.title3.weight(.medium))
                        .foregroundStyle(Theme.secondary)
                }
                .offset(y: (1 - show) * 14)
                .opacity(show)
                .position(x: stage.size.width / 2, y: center + 160 * stage.unit + 44)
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
