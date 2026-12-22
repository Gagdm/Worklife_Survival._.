import SwiftUI

/// A cidade da tela inicial, em camadas de formas vetoriais.
///
/// As formas vêm de `shared/content/scenery.json`, o mesmo arquivo da versão
/// Python, e continuam nítidas em qualquer zoom.
struct Scenery {
    /// Formas seguidas da mesma cor, desenhadas de uma vez.
    struct Batch {
        let color: Color
        var path: Path
        /// Retângulos retos ficam sem suavização, para não abrir frestas entre eles.
        let isSmooth: Bool
    }

    struct Layer {
        let name: String
        let depth: Double
        let drift: Double
        let batches: [Batch]
    }

    struct Garden {
        let depth: Double
        let leaves: [Leaf]
        /// Ponto mais alto das copas: dali para cima não há nada para redesenhar.
        let top: Double
    }

    /// Uma forma das copas, com a posição que o vento usa.
    struct Leaf {
        let color: Color
        let path: Path
        let center: CGPoint?
    }

    static let shared = load()

    let sky: Gradient
    let city: [Layer]
    /// Copas da frente, desenhadas forma por forma porque balançam com o vento.
    let garden: Garden
    let room: [Batch]

    fileprivate var cloudIndex: Int { city.firstIndex { $0.drift > 0 } ?? 0 }

    // MARK: Leitura

    private struct File: Decodable {
        struct Layer: Decodable {
            let name: String
            let depth: Double
            let drift: Double?
            let shapes: [Shape]
        }

        let sky: [String]
        let layers: [Layer]
        let room: [Shape]
    }

    /// `["r", cor, x, y, largura, altura]`, `["p", cor, x1, y1, …]` ou
    /// `["e", cor, centro x, centro y, raio x, raio y]`.
    fileprivate struct Shape: Decodable {
        let kind: String
        let color: String
        let values: [Double]

        init(from decoder: Decoder) throws {
            var list = try decoder.unkeyedContainer()
            kind = try list.decode(String.self)
            color = try list.decode(String.self)
            var values: [Double] = []
            while !list.isAtEnd { values.append(try list.decode(Double.self)) }
            self.values = values
        }

        var rect: CGRect? {
            kind == "r" ? CGRect(x: values[0], y: values[1], width: values[2], height: values[3]) : nil
        }

        var path: Path {
            if let rect { return Path(rect) }
            if kind == "e" {
                return Path(ellipseIn: CGRect(
                    x: values[0] - values[2], y: values[1] - values[3],
                    width: values[2] * 2, height: values[3] * 2
                ))
            }
            return Path { path in
                path.addLines(stride(from: 0, to: values.count, by: 2).map {
                    CGPoint(x: values[$0], y: values[$0 + 1])
                })
                path.closeSubpath()
            }
        }
    }

    private static func load() -> Scenery {
        do {
            let data = try Data(contentsOf: SharedAssets.url("content/scenery.json"))
            let file = try JSONDecoder().decode(File.self, from: data)
            var layers = file.layers.map { layer in
                Layer(
                    name: layer.name, depth: layer.depth, drift: layer.drift ?? 0,
                    batches: batches(layer.shapes)
                )
            }
            layers.removeLast()
            let last = file.layers[file.layers.count - 1]
            let leaves = last.shapes.map { shape in
                Leaf(
                    color: Color(hex: shape.color), path: shape.path,
                    center: shape.kind == "e" ? CGPoint(x: shape.values[0], y: shape.values[1]) : nil
                )
            }
            let garden = Garden(
                depth: last.depth, leaves: leaves, top: leaves.map { Double($0.path.boundingRect.minY) }.min() ?? 0
            )
            return Scenery(
                sky: Gradient(colors: file.sky.map { Color(hex: $0) }),
                city: layers, garden: garden, room: batches(file.room)
            )
        } catch {
            fatalError("O cenário em shared/content/scenery.json não pôde ser lido: \(error)")
        }
    }

    private static func batches(_ shapes: [Shape]) -> [Batch] {
        var result: [(kind: String, hex: String, batch: Batch)] = []
        for shape in shapes {
            // Polígonos ficam separados: juntos, as sobreposições poderiam se anular.
            if let last = result.last, last.kind == shape.kind, last.hex == shape.color, shape.kind != "p" {
                result[result.count - 1].batch.path.addPath(shape.path)
            } else {
                let batch = Batch(color: Color(hex: shape.color), path: shape.path, isSmooth: shape.kind != "r")
                result.append((shape.kind, shape.color, batch))
            }
        }
        return result.map(\.batch)
    }
}

/// Converte posições do cenário em posições da tela.
struct Camera: Equatable {
    var center: CGPoint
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

    /// Câmera de uma camada: quanto mais longe, menos ela acompanha.
    func atDepth(_ depth: Double, home: Camera) -> Camera {
        Camera(
            center: CGPoint(
                x: home.center.x + (center.x - home.center.x) * depth,
                y: home.center.y + (center.y - home.center.y) * depth
            ),
            zoom: home.zoom * pow(zoom / home.zoom, 0.35 + 0.65 * depth),
            size: size
        )
    }

    /// Zoom em velocidade constante para o olho, seguindo em linha reta.
    func traveling(to end: Camera, _ t: Double) -> Camera {
        let zoom = zoom * pow(end.zoom / self.zoom, t)
        let path = (1 / zoom - 1 / self.zoom) / (1 / end.zoom - 1 / self.zoom)
        return Camera(
            center: CGPoint(
                x: Motion.lerp(center.x, end.center.x, path), y: Motion.lerp(center.y, end.center.y, path)
            ),
            zoom: zoom, size: size
        )
    }
}

extension GraphicsContext {
    static let cloudLoop = 2500.0 // largura da faixa de nuvens

    func draw(_ batches: [Scenery.Batch], camera: Camera) {
        var context = self
        let origin = camera.point(0, 0)
        context.translateBy(x: origin.x, y: origin.y)
        context.scaleBy(x: camera.zoom, y: camera.zoom)
        for batch in batches {
            context.fill(batch.path, with: .color(batch.color), style: FillStyle(antialiased: batch.isSmooth))
        }
    }

    /// Só o céu, só as nuvens ou só os prédios, com a câmera parada na tela inicial.
    func drawPart(_ part: StillCityView.Part, home: Camera) {
        let scenery = Scenery.shared
        let split = scenery.cloudIndex
        switch part {
        case .sky:
            fill(
                Path(CGRect(origin: .zero, size: home.size)),
                with: .linearGradient(
                    scenery.sky, startPoint: .zero, endPoint: CGPoint(x: 0, y: home.size.height)
                )
            )
            for layer in scenery.city[..<split] { draw(layer.batches, camera: home) }
        case .clouds:
            draw(scenery.city[split].batches, camera: home)
        case .buildings:
            for layer in scenery.city[(split + 1)...] { draw(layer.batches, camera: home) }
        }
    }

    /// As copas ficam sempre na base da tela, seja qual for a proporção dela.
    fileprivate func drawGarden(_ view: Camera, time: Double) {
        let garden = Scenery.shared.garden
        var context = self
        let origin = view.point(0, 0)
        context.translateBy(x: origin.x, y: origin.y)
        context.scaleBy(x: view.zoom, y: view.zoom)
        for leaf in garden.leaves {
            let push = leaf.center.map { Self.wind($0.x, $0.y, time: time) } ?? 0
            context.fill(leaf.path.offsetBy(dx: push, dy: 0), with: .color(leaf.color))
        }
    }

    /// Quanto o vento empurra um ponto das copas: mais no alto, nada na base.
    private static func wind(_ x: Double, _ y: Double, time: Double) -> Double {
        guard time > 0 else { return 0 }
        let reach = 6 * max(0, min(1, (900 - y) / 110))
        let gust = 0.65 + 0.35 * sin(time * 0.45)
        return reach * gust * (sin(time * 1.4 + x * 0.012) + 0.3 * sin(time * 3.1 + x * 0.05))
    }
}

/// Parte da cidade que não muda de um quadro para o outro.
///
/// Como é `Equatable`, o SwiftUI guarda o desenho pronto e não o refaz.
struct StillCityView: View, Equatable {
    enum Part { case sky, clouds, buildings }

    let part: Part
    let home: Camera

    var body: some View {
        Canvas(rendersAsynchronously: true) { context, _ in context.drawPart(part, home: home) }
    }
}

/// O prédio da frente, sempre em vetor porque chega muito perto da câmera.
/// Com a câmera parada, não é redesenhado.
struct BuildingView: View, Equatable {
    let camera: Camera

    var body: some View {
        Canvas { context, _ in
            if let building = Scenery.shared.city.last { context.draw(building.batches, camera: camera) }
        }
        .accessibilityHidden(true)
    }
}

/// O que fica atrás do prédio, com a câmera em movimento.
///
/// Cada camada é desenhada uma única vez, um pouco maior que na tela inicial, e a
/// placa de vídeo cuida do zoom. Redesenhar mil formas por quadro travava a cena.
struct BackdropCityView: View {
    let camera: Camera
    let home: Camera
    let time: Double

    var body: some View {
        let scenery = Scenery.shared
        LinearGradient(gradient: scenery.sky, startPoint: .top, endPoint: .bottom)
        ForEach(0..<max(0, scenery.city.count - 1), id: \.self) { index in
            let view = camera.atDepth(scenery.city[index].depth, home: home)
            if index == scenery.cloudIndex {
                CloudsView(home: home, view: view, time: time)
            } else {
                let base = Self.base(home)
                CityLayerView(index: index, base: base)
                    .equatable()
                    .frame(width: base.size.width, height: base.size.height)
                    .scaleEffect(view.zoom / base.zoom)
                    .position(view.point(base.center.x, base.center.y))
            }
        }
        .accessibilityHidden(true)
    }

    /// Enquadramento em que cada camada é desenhada. Na queda a câmera desce além
    /// da tela inicial, então ele cobre um pouco mais para baixo.
    private static func base(_ home: Camera) -> Camera {
        let sharpness = 1.25
        let height = max(home.size.height / home.zoom, 900)
        let zoom = home.zoom * sharpness
        return Camera(
            center: CGPoint(x: home.center.x, y: height / 2), zoom: zoom,
            size: CGSize(width: home.size.width * sharpness, height: height * zoom)
        )
    }
}

/// Uma camada da cidade como peça pronta.
private struct CityLayerView: View, Equatable {
    let index: Int
    let base: Camera

    var body: some View {
        Canvas(rendersAsynchronously: true) { context, _ in
            context.draw(Scenery.shared.city[index].batches, camera: base)
        }
    }
}

/// Nuvens que atravessam o céu. A faixa é desenhada uma vez e só muda de lugar,
/// o que quase não gasta processador nem bateria.
struct CloudsView: View {
    let home: Camera
    let view: Camera
    let time: Double

    var body: some View {
        let scenery = Scenery.shared
        let layer = scenery.city[scenery.cloudIndex]
        let bounds = layer.batches.reduce(CGRect.null) { $0.union($1.path.boundingRect) }
        let strip = Camera(
            center: CGPoint(x: bounds.midX, y: bounds.midY), zoom: home.zoom,
            size: CGSize(width: bounds.width * home.zoom, height: bounds.height * home.zoom)
        )
        let shift = (layer.drift * time).truncatingRemainder(dividingBy: GraphicsContext.cloudLoop)
        // As nuvens dão a volta: a mesma faixa entra de novo pela esquerda.
        ForEach(0..<2, id: \.self) { turn in
            let x = bounds.midX + shift - Double(turn) * GraphicsContext.cloudLoop
            StillCityView(part: .clouds, home: strip)
                .equatable()
                .frame(width: strip.size.width, height: strip.size.height)
                .scaleEffect(view.zoom / strip.zoom)
                .position(view.point(x, bounds.midY))
        }
        .accessibilityHidden(true)
    }
}

/// Copas da frente, balançando com o vento. Só a parte de baixo da tela é redesenhada.
struct GardenView: View {
    let camera: Camera
    let home: Camera
    let time: Double

    var body: some View {
        let garden = Scenery.shared.garden
        let view = view(depth: garden.depth)
        let top = max(0, view.point(0, garden.top).y - 2)
        let height = camera.size.height - top
        if height > 0 {
            Canvas { context, _ in
                var context = context
                context.translateBy(x: 0, y: -top)
                context.drawGarden(view, time: time)
            }
            .frame(width: camera.size.width, height: height)
            .position(x: camera.size.width / 2, y: top + height / 2)
            .allowsHitTesting(false)
            .accessibilityHidden(true)
        }
    }

    private func view(depth: Double) -> Camera {
        var view = camera.atDepth(depth, home: home)
        view.center.y += Stage.world.height - (home.center.y + home.size.height / 2 / home.zoom)
        return view
    }
}

/// Poucas folhas soltas atravessam a cena, na frente de tudo, cada uma no seu tempo.
struct DriftingLeavesView: View {
    let home: Camera
    let time: Double

    var body: some View {
        if time > 0 {
            ForEach(0..<3, id: \.self) { index in
                let order = Double(index)
                let run = (time / (17 + order * 4) + order * 0.37).truncatingRemainder(dividingBy: 1)
                let thick = 2 + 3 * abs(cos(time * 0.9 + order))
                Blade()
                    .fill(Color(hex: "#86B838"))
                    .frame(width: 22 * home.zoom, height: 10 * home.zoom)
                    .scaleEffect(x: 1, y: thick / 5)
                    .rotationEffect(.radians(0.4 + 0.8 * sin(time * 1.3 + order)))
                    .position(home.point(
                        -200 + 1900 * run, 600 + order * 80 + 40 * sin(time * 0.7 + order * 2)
                    ))
            }
            .allowsHitTesting(false)
            .accessibilityHidden(true)
        }
    }

    /// Uma elipse que afina nas pontas e vira folha.
    private struct Blade: Shape {
        func path(in rect: CGRect) -> Path {
            Path { path in
                path.addLines((0..<24).map { step in
                    let (x, y) = (cos(Double(step) / 12 * .pi), sin(Double(step) / 12 * .pi))
                    return CGPoint(
                        x: rect.midX + x * rect.width / 2,
                        y: rect.midY + y * (1 - x * x * 0.6) * rect.height / 2
                    )
                })
                path.closeSubpath()
            }
        }
    }
}
