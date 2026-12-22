import SwiftUI

/// O talo com a folha e as maçãs do placar.
///
/// O desenho vem de `shared/content/fruit.json`, o mesmo arquivo da versão
/// Python. O talo e a folha são uma peça só: nos botões e nas maçãs, é sempre a
/// mesma.
struct Fruit: Decodable {
    struct Sprout: Decodable {
        let stem, leaf: Outline
    }

    struct Apple: Decodable {
        let whole, bruised, shine: Outline
        let marks: [Outline]
    }

    /// Contorno fechado em torno de (0, 0).
    struct Outline: Decodable {
        let path: Path

        init(from decoder: Decoder) throws {
            let points = try decoder.singleValueContainer().decode([[Double]].self)
            path = Path { path in
                path.addLines(points.map { CGPoint(x: $0[0], y: $0[1]) })
                path.closeSubpath()
            }
        }
    }

    let sprout: Sprout
    let apple: Apple

    static let shared: Fruit = {
        do {
            let data = try Data(contentsOf: SharedAssets.url("content/fruit.json"))
            return try JSONDecoder().decode(Fruit.self, from: data)
        } catch {
            fatalError("O desenho em shared/content/fruit.json não pôde ser lido: \(error)")
        }
    }()
}

extension GraphicsContext {
    /// Talo e folha. O ponto é o pé do talo; `sway` inclina a peça inteira.
    func drawSprout(at foot: CGPoint, size: CGFloat, sway: Double = 0, color: Color = Theme.leaf, line: Double = 0.1) {
        let sprout = Fruit.shared.sprout
        var layer = self
        layer.translateBy(x: foot.x, y: foot.y)
        layer.rotate(by: .degrees(sway))
        layer.scaleBy(x: size, y: size)
        layer.fill(sprout.stem.path, with: .color(Theme.ink))
        layer.fillOutlined(sprout.leaf.path, color: color, line: line)
    }

    /// Maçã do placar: escura (sem resposta), madura (acerto) ou amassada (erro).
    /// A silhueta também muda, para não depender só da cor.
    func drawApple(at center: CGPoint, size: CGFloat, isCorrect: Bool?, squash: Double = 1) {
        let apple = Fruit.shared.apple
        let isBruised = isCorrect == false
        let (skin, leaf) = switch isCorrect {
        case .none: (Color(74, 70, 72), Color(60, 59, 60))
        case .some(true): (Theme.red, Theme.leaf)
        case .some(false): (Color(150, 62, 38), Color(142, 138, 52))
        }
        var layer = self
        layer.translateBy(x: center.x, y: center.y + 0.5 * (1 - squash) * size)
        layer.scaleBy(x: size / squash, y: size * squash)
        // A folha murcha tomba junto com o talo.
        layer.drawSprout(
            at: CGPoint(x: 0, y: isBruised ? -0.2 : -0.36), size: 0.5, sway: isBruised ? 38 : 0,
            color: leaf, line: 0.14
        )
        layer.fillOutlined(isBruised ? apple.bruised.path : apple.whole.path, color: skin, line: 0.095)
        if isCorrect == true { layer.fill(apple.shine.path, with: .color(Theme.paper)) }
        if isBruised {
            for mark in apple.marks { layer.fill(mark.path, with: .color(Color(96, 38, 26))) }
        }
    }

    /// Estrelinha de quatro pontas.
    func drawStar(at center: CGPoint, size: CGFloat, degrees: Double, line: Double = 0) {
        guard size > 0 else { return }
        let star = Path { path in
            path.addLines((0..<8).map { index in
                let reach = index.isMultiple(of: 2) ? 1 : 0.36
                let angle = Double(index) * .pi / 4
                return CGPoint(x: cos(angle) * reach, y: sin(angle) * reach)
            })
            path.closeSubpath()
        }
        var layer = self
        layer.translateBy(x: center.x, y: center.y)
        layer.rotate(by: .degrees(degrees))
        layer.scaleBy(x: size, y: size)
        layer.fillOutlined(star, color: Theme.star, line: line)
    }

    private func fillOutlined(_ path: Path, color: Color, line: Double) {
        if line > 0 {
            stroke(path, with: .color(Theme.ink), style: StrokeStyle(lineWidth: line * 2, lineJoin: .round))
        }
        fill(path, with: .color(color))
    }
}

/// O talo com a folha que brota de todos os botões. O pé fica no centro.
struct SproutView: View {
    let size: CGFloat

    var body: some View {
        Canvas { context, area in
            context.drawSprout(at: CGPoint(x: area.width / 2, y: area.height / 2), size: size)
        }
        .frame(width: size * 3, height: size * 3)
        .accessibilityHidden(true)
    }
}

/// Uma maçã por mês, ao lado do botão de pausa: começam escuras, ganham cor no
/// acerto e ficam amassadas no erro.
struct ScoreView: View {
    private static let slot: CGFloat = 46
    private static let settling = 1.6

    @Environment(\.interfaceScale) private var scale
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var answeredAt: Date?
    let results: [Bool]
    let total: Int
    let label: String

    static func width(_ total: Int) -> CGFloat { slot * CGFloat(total) + 28 }

    var body: some View {
        TimelineView(.animation(paused: answeredAt == nil)) { timeline in
            // Segundos desde a última resposta.
            let time = answeredAt.map { max(0, timeline.date.timeIntervalSince($0)) } ?? Self.settling
            Canvas { context, _ in
                context.scaleBy(x: scale, y: scale)
                for index in 0..<total { draw(index, in: context, time: time) }
            }
        }
        .frame(width: Self.width(total) * scale, height: Theme.buttonHeight * scale)
        .background { KeyPlate(lip: 5) }
        .onChange(of: results.count) { before, after in
            answeredAt = after > before && !reduceMotion ? .now : nil
        }
        .task(id: answeredAt) {
            guard answeredAt != nil else { return }
            try? await Task.sleep(for: .seconds(Self.settling))
            if !Task.isCancelled { answeredAt = nil }
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(label): \(results.filter(\.self).count) de \(total)")
        .accessibilityIdentifier("score")
    }

    private func draw(_ index: Int, in context: GraphicsContext, time: Double) {
        var result = index < results.count ? results[index] : nil
        var center = CGPoint(x: 14 + Self.slot * (CGFloat(index) + 0.5), y: 34)
        var (size, squash) = (31.0, 1.0)
        if index == results.count - 1 {
            // A maçã pula, muda de cor no alto e cai de volta.
            let jump = Motion.progress(time, from: 0.45, lasting: 0.45)
            if jump < 0.5 { result = nil }
            center.y -= 20 * sin(jump * .pi)
            size *= 1 + 0.25 * sin(jump * .pi)
            let landing = Motion.progress(time, from: 0.9, lasting: 0.5)
            if landing > 0, landing < 1 {
                squash = 1 - 0.3 * cos(landing * 9) * (1 - Motion.easeOut(landing))
            }
        }
        context.drawApple(at: center, size: size, isCorrect: result, squash: squash)
    }
}
