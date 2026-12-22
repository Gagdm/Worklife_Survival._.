import CoreText
import SwiftUI
import UIKit

/// Letreiros: letra com contorno grosso e volume embaixo, desenhada como forma.
/// Fica nítida em qualquer tamanho e pode ser animada letra por letra.
enum Lettering {
    private static let referenceSize: CGFloat = 100

    /// Contorno do texto, com o começo da linha de base em (0, 0).
    static func outline(_ text: String, size: CGFloat) -> (path: Path, width: CGFloat) {
        let font = UIFont(name: "TitanOne", size: referenceSize) ?? .systemFont(ofSize: referenceSize, weight: .black)
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: [.font: font]))
        var path = Path()
        for run in CTLineGetGlyphRuns(line) as? [CTRun] ?? [] {
            let count = CTRunGetGlyphCount(run)
            var glyphs = [CGGlyph](repeating: 0, count: count)
            var positions = [CGPoint](repeating: .zero, count: count)
            CTRunGetGlyphs(run, CFRange(), &glyphs)
            CTRunGetPositions(run, CFRange(), &positions)
            for (glyph, position) in zip(glyphs, positions) {
                guard let shape = CTFontCreatePathForGlyph(font, glyph, nil) else { continue }
                path.addPath(Path(shape), transform: CGAffineTransform(a: 1, b: 0, c: 0, d: -1, tx: position.x, ty: 0))
            }
        }
        let scale = size / referenceSize
        let width = CTLineGetTypographicBounds(line, nil, nil, nil)
        return (path.applying(CGAffineTransform(scaleX: scale, y: scale)), width * scale)
    }
}

/// Letreiro pronto para ser desenhado em um `Canvas`.
struct Sign: Equatable {
    let size: CGFloat
    let width: CGFloat
    private let path: Path

    init(_ text: String, size: CGFloat) {
        self.size = size
        (path, width) = Lettering.outline(text, size: size)
    }

    /// O desenho depende só do texto e do tamanho, e a largura resume os dois.
    static func == (a: Sign, b: Sign) -> Bool { a.size == b.size && a.width == b.width }

    /// Maior letreiro que cabe em `limit`, contando o contorno, sem passar de `size`.
    init(_ text: String, size: CGFloat, fitting limit: CGFloat) {
        let full = Lettering.outline(text, size: size).width + size * 0.11
        self.init(text, size: size * min(1, max(0.1, limit / full)))
    }

    /// Desenha centralizado em `x`, com as letras apoiadas em `baseline`.
    func draw(in context: GraphicsContext, x: CGFloat, baseline: CGFloat, color: Color, ink: Color) {
        var context = context
        context.translateBy(x: x - width / 2, y: baseline)
        let stroke = StrokeStyle(lineWidth: size * 0.11, lineCap: .round, lineJoin: .round)
        for drop in [size * 0.085, size * 0.0425, 0] {
            let shape = path.offsetBy(dx: 0, dy: drop)
            context.fill(shape, with: .color(ink))
            context.stroke(shape, with: .color(ink), style: stroke)
        }
        context.fill(path, with: .color(color))
    }
}

/// Letreiro como peça pronta: o desenho é feito uma vez e depois só muda de lugar.
struct SignView: View {
    let sign: Sign
    let x: CGFloat
    let baseline: CGFloat
    let color: Color
    let ink: Color
    /// Texto lido pelo VoiceOver. Vazio quando a cena já tem a própria descrição.
    var label = ""

    var body: some View {
        let height = sign.size * 1.6
        Drawing(sign: sign, color: color, ink: ink)
            .equatable()
            .frame(width: sign.width + sign.size * 0.4, height: height)
            .accessibilityElement()
            .accessibilityLabel(label)
            .accessibilityAddTraits(.isHeader)
            .accessibilityHidden(label.isEmpty)
            .position(x: x, y: baseline - height * Drawing.line + height / 2)
    }

    private struct Drawing: View, Equatable {
        /// Altura da linha de base dentro da peça.
        static let line = 0.72

        let sign: Sign
        let color: Color
        let ink: Color

        var body: some View {
            Canvas { context, area in
                sign.draw(
                    in: context, x: area.width / 2, baseline: area.height * Self.line, color: color, ink: ink
                )
            }
        }
    }
}
