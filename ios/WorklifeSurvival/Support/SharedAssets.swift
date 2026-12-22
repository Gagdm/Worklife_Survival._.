import CoreText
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
            for name in ["walkBody", "walkCrown", "walkArm", "normal", "happy", "cheer"] {
                // Todos os tamanhos, porque ela muda de escala durante o zoom.
                for level in [1, 2, 4, 8] { _ = reduced("adinha/\(name)", level: level) }
            }
            for name in ["adinha/fallFrame1", "adinha/fallFrame2", "animations/apple/057"] {
                for level in [1, 2, 4] { _ = reduced(name, level: level) }
            }
        }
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
        let size = CGSize(
            width: original.size.width / CGFloat(level), height: original.size.height / CGFloat(level)
        )
        let reduced = original.preparingThumbnail(of: size) ?? original
        cache.setObject(reduced, forKey: key)
        return reduced
    }

    static func uiImage(_ name: String) -> UIImage {
        if let cached = cache.object(forKey: name as NSString) { return cached }
        guard let image = UIImage(contentsOfFile: url("images/\(name).webp").path()) else {
            assertionFailure("Imagem ausente: \(name)")
            return UIImage()
        }
        let ready = image.preparingForDisplay() ?? image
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
        let path = SharedAssets.url("images/animations/\(animation)/\(name).webp").path()
        Task { [weak self] in
            let image = await Task.detached(priority: .userInitiated) {
                UIImage(contentsOfFile: path)?.preparingForDisplay()
            }.value
            self?.frames[index] = image
        }
    }
}
