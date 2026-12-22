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
        /// Paredes grandes: quando uma cobre a tela, o que está atrás some.
        let walls: [CGRect]
    }

    struct Garden {
        let depth: Double
        let leaves: [Leaf]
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
                    batches: batches(layer.shapes),
                    walls: layer.shapes.compactMap(\.rect).filter { $0.width > 300 && $0.height > 200 }
                )
            }
            layers.removeLast()
            let last = file.layers[file.layers.count - 1]
            let garden = Garden(depth: last.depth, leaves: last.shapes.map { shape in
                Leaf(
                    color: Color(hex: shape.color), path: shape.path,
                    center: shape.kind == "e" ? CGPoint(x: shape.values[0], y: shape.values[1]) : nil
                )
            })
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
    fileprivate static let cloudLoop = 2500.0 // largura da faixa de nuvens

    func draw(_ batches: [Scenery.Batch], camera: Camera) {
        var context = self
        let origin = camera.point(0, 0)
        context.translateBy(x: origin.x, y: origin.y)
        context.scaleBy(x: camera.zoom, y: camera.zoom)
        for batch in batches {
            context.fill(batch.path, with: .color(batch.color), style: FillStyle(antialiased: batch.isSmooth))
        }
    }

    /// A cidade inteira, com a câmera em movimento. `home` é o enquadramento da tela inicial.
    func drawCity(camera: Camera, home: Camera, time: Double) {
        let scenery = Scenery.shared
        let screen = CGRect(origin: .zero, size: camera.size)
        var views: [(Scenery.Layer, Camera)] = []
        var isCovered = false
        for layer in scenery.city.reversed() where !isCovered {
            var view = camera.atDepth(layer.depth, home: home)
            isCovered = layer.walls.contains { view.rect($0).contains(screen) }
            if layer.drift > 0 {
                // As nuvens dão a volta: a mesma faixa entra de novo pela esquerda.
                view.center.x -= (layer.drift * time).truncatingRemainder(dividingBy: Self.cloudLoop)
                var again = view
                again.center.x += Self.cloudLoop
                views.append((layer, again))
            }
            views.append((layer, view))
        }
        if !isCovered {
            fill(
                Path(screen),
                with: .linearGradient(scenery.sky, startPoint: .zero, endPoint: CGPoint(x: 0, y: screen.height))
            )
        }
        for (layer, view) in views.reversed() { draw(layer.batches, camera: view) }
    }

    /// Só o céu, só as nuvens ou só os prédios, com a câmera parada na tela inicial.
    func drawPart(_ part: StillCityView.Part, home: Camera, time: Double = 0) {
        let scenery = Scenery.shared
        let split = scenery.city.firstIndex { $0.drift > 0 } ?? 0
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
            let layer = scenery.city[split]
            let shift = (layer.drift * time).truncatingRemainder(dividingBy: Self.cloudLoop)
            for x in [shift, shift - Self.cloudLoop] {
                var view = home
                view.center.x -= x
                draw(layer.batches, camera: view)
            }
        case .buildings:
            for layer in scenery.city[(split + 1)...] { draw(layer.batches, camera: home) }
        }
    }

    /// As copas ficam sempre na base da tela, seja qual for a proporção dela.
    func drawGarden(camera: Camera, home: Camera, time: Double) {
        let garden = Scenery.shared.garden
        var view = camera.atDepth(garden.depth, home: home)
        view.center.y += Stage.world.height - (home.center.y + home.size.height / 2 / home.zoom)
        var context = self
        let origin = view.point(0, 0)
        context.translateBy(x: origin.x, y: origin.y)
        context.scaleBy(x: view.zoom, y: view.zoom)
        for leaf in garden.leaves {
            let push = leaf.center.map { Self.wind($0.x, $0.y, time: time) } ?? 0
            context.fill(leaf.path.offsetBy(dx: push, dy: 0), with: .color(leaf.color))
        }
    }

    /// Poucas folhas soltas atravessam a cena, na frente de tudo, cada uma no seu tempo.
    func drawLeaves(home: Camera, time: Double) {
        guard time > 0 else { return }
        var context = self
        let origin = home.point(0, 0)
        context.translateBy(x: origin.x, y: origin.y)
        context.scaleBy(x: home.zoom, y: home.zoom)
        for index in 0..<3 {
            let order = Double(index)
            let run = (time / (17 + order * 4) + order * 0.37).truncatingRemainder(dividingBy: 1)
            let thick = 2 + 3 * abs(cos(time * 0.9 + order))
            var leaf = context
            leaf.translateBy(x: -200 + 1900 * run, y: 600 + order * 80 + 40 * sin(time * 0.7 + order * 2))
            leaf.rotate(by: .radians(0.4 + 0.8 * sin(time * 1.3 + order)))
            // A elipse afina nas pontas e vira folha.
            let blade = Path { path in
                path.addLines((0..<24).map { step in
                    let (x, y) = (cos(Double(step) / 12 * .pi), sin(Double(step) / 12 * .pi))
                    return CGPoint(x: x * 11, y: y * thick * (1 - x * x * 0.6))
                })
                path.closeSubpath()
            }
            leaf.fill(blade, with: .color(Color(hex: "#86B838")))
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
        Canvas { context, _ in context.drawPart(part, home: home) }
    }
}
