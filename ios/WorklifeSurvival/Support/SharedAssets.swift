import CoreText
import ImageIO
import os
import SwiftUI
import UIKit

/// Acesso à pasta `shared/`, copiada para dentro do app na compilação.
enum SharedAssets {
    // NSCache já é segura entre threads.
    nonisolated(unsafe) private static let cache = NSCache<NSString, UIImage>()

    // Os cenários ficam fora do NSCache, que pode descartá-los no meio da caminhada.
    private static let backdrops = OSAllocatedUnfairLock<[String: UIImage]>(initialState: [:])

    static func url(_ path: String) -> URL {
        Bundle.main.bundleURL.appending(path: "shared/\(path)")
    }

    /// A fonte dos títulos fica em `shared/`, então é registrada ao abrir o app.
    static func registerFonts() {
        CTFontManagerRegisterFontsForURL(url("fonts/TitanOne-Regular.ttf") as CFURL, .process, nil)
    }

    /// Prepara a cidade e a adinha durante as aberturas, fora da thread
    /// principal, para a tela inicial entrar sem espera.
    static func warmUp() {
        Task.detached(priority: .userInitiated) {
            _ = Scenery.shared
            for level in [1, 2, 4] { _ = reduced("title", level: level) }
            for name in ["walkBody", "walkCrown", "walkArm", "normal", "happy", "cheer"] {
                // Todos os tamanhos, porque ela muda de escala durante o zoom.
                for level in [1, 2, 4, 8] { _ = reduced("adinha/\(name)", level: level) }
            }
            for name in ["adinha/fallFrame1", "adinha/fallFrame2", "animations/apple/057"] {
                for level in [1, 2, 4] { _ = reduced(name, level: level) }
            }
        }
    }

    /// Lê uma imagem e entrega os pixels prontos.
    ///
    /// `preparingForDisplay` não serve para WebP: registra o erro -17102 e devolve a
    /// imagem ainda comprimida, que é decodificada de novo quando vai para a tela.
    static func decode(_ path: String) -> UIImage? {
        guard
            let source = CGImageSourceCreateWithURL(url("images/\(path).webp") as CFURL, nil),
            let image = CGImageSourceCreateImageAtIndex(source, 0, nil)
        else { return nil }
        return bitmap(image, height: image.height)
    }

    private static func bitmap(_ image: CGImage, height: Int) -> UIImage? {
        let isOpaque = [.none, .noneSkipFirst, .noneSkipLast].contains(image.alphaInfo)
        let alpha: CGImageAlphaInfo = isOpaque ? .noneSkipFirst : .premultipliedFirst
        let width = max(1, image.width * height / image.height)
        // Mesmo formato da tela, para seguir direto para a placa de vídeo.
        guard let space = CGColorSpace(name: CGColorSpace.sRGB), let context = CGContext(
            data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: 0, space: space,
            bitmapInfo: alpha.rawValue | CGBitmapInfo.byteOrder32Little.rawValue
        ) else { return nil }
        context.interpolationQuality = .high
        context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
        return context.makeImage().map { UIImage(cgImage: $0) }
    }

    /// Cenário reduzido uma única vez para o tamanho exato da tela.
    static func backdrop(_ name: String, size: CGSize, scale: CGFloat) -> UIImage {
        let key = "\(name)@\(size.width)x\(size.height)x\(scale)"
        if let cached = backdrops.withLock({ $0[key] }) { return cached }
        guard let original = UIImage(contentsOfFile: url("images/backgrounds/\(name).webp").path()) else {
            assertionFailure("Cenário ausente: \(name)")
            return UIImage()
        }
        let format = UIGraphicsImageRendererFormat()
        format.scale = scale
        format.opaque = true
        format.preferredRange = .standard
        let drawn = UIGraphicsImageRenderer(size: size, format: format).image { context in
            context.cgContext.interpolationQuality = .high
            original.draw(in: CGRect(origin: .zero, size: size))
        }
        // Já no formato da tela, para não ser convertida quando aparecer.
        let ready = drawn.preparingForDisplay() ?? drawn
        backdrops.withLock { stored in
            // Quando a tela muda de tamanho, os cenários antigos saem da memória.
            stored = stored.filter { $0.value.size == size }
            stored[key] = ready
        }
        return ready
    }

    /// Prepara os cenários fora da thread principal, para a caminhada não travar
    /// quando a próxima sala aparece.
    static func prepareBackdrops(_ names: [String], size: CGSize, scale: CGFloat) async {
        await Task.detached(priority: .utility) {
            for name in names {
                _ = backdrop(name, size: size, scale: scale)
                try? await Task.sleep(for: .milliseconds(200)) // um de cada vez, com folga
            }
        }.value
    }

    /// Imagem no tamanho mais próximo de como ela aparece na tela, em pontos.
    ///
    /// Reduzir um desenho grande de uma vez só deixa as bordas serrilhadas.
    /// Por isso ele é reduzido antes, com cuidado, pela metade ou por um quarto.
    static func image(_ name: String, height: CGFloat) -> Image {
        let original = uiImage(name)
        let pixels = original.size.height * original.scale
        var level = 1
        while level < 8, pixels / CGFloat(level * 2) >= height * 3 { level *= 2 }
        return Image(uiImage: reduced(name, level: level))
    }

    private static func reduced(_ name: String, level: Int) -> UIImage {
        let original = uiImage(name)
        guard level > 1 else { return original }
        let key = "\(name)@\(level)" as NSString
        if let cached = cache.object(forKey: key) { return cached }
        guard let image = original.cgImage else { return original }
        let reduced = bitmap(image, height: max(1, image.height / level)) ?? original
        cache.setObject(reduced, forKey: key)
        return reduced
    }

    static func uiImage(_ name: String) -> UIImage {
        if let cached = cache.object(forKey: name as NSString) { return cached }
        guard let ready = decode(name) else {
            assertionFailure("Imagem ausente: \(name)")
            return UIImage()
        }
        cache.setObject(ready, forKey: name as NSString)
        return ready
    }
}

/// Quadros das animações de abertura.
///
/// Prepara alguns quadros à frente, fora da thread principal, e descarta os que
/// já passaram. Assim a animação não engasga nem ocupa a memória toda.
@MainActor
final class FrameStrip {
    private static let ahead = 10
    private let animation: String
    private let last: Int
    private var frames: [Int: UIImage] = [:]
    private var requested: Set<Int> = []

    init(_ animation: String, last: Int) {
        self.animation = animation
        self.last = last
    }

    func image(_ index: Int) -> Image {
        let index = min(last, max(0, index))
        for next in index...min(last, index + Self.ahead) where !requested.contains(next) {
            load(next)
        }
        guard let nearest = frames.keys.filter({ $0 <= index }).max() else { return Image(uiImage: UIImage()) }
        frames = frames.filter { $0.key >= nearest }
        return Image(uiImage: frames[nearest] ?? UIImage())
    }

    private func load(_ index: Int) {
        requested.insert(index)
        let name = String(format: "%03d", index)
        let path = "animations/\(animation)/\(name)"
        Task { [weak self] in
            let image = await Task.detached(priority: .userInitiated) {
                SharedAssets.decode(path)
            }.value
            self?.frames[index] = image
        }
    }
}
