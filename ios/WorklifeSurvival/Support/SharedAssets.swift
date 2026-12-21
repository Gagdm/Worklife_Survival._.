import SwiftUI
import UIKit

/// Acesso à pasta `shared/`, copiada para dentro do app na compilação.
enum SharedAssets {
    // NSCache já é segura entre threads.
    nonisolated(unsafe) private static let cache = NSCache<NSString, UIImage>()

    static func url(_ path: String) -> URL {
        Bundle.main.bundleURL.appending(path: "shared/\(path)")
    }

    static func image(_ name: String) -> Image {
        Image(uiImage: uiImage(name))
    }

    /// Quadros das animações de abertura. Não ficam guardados, para que as
    /// centenas de imagens não ocupem a memória ao mesmo tempo.
    static func frame(_ animation: String, _ index: Int) -> Image {
        let path = "images/animations/\(animation)/\(String(format: "%03d", index)).png"
        return Image(uiImage: UIImage(contentsOfFile: url(path).path()) ?? UIImage())
    }

    static func uiImage(_ name: String) -> UIImage {
        if let cached = cache.object(forKey: name as NSString) { return cached }
        guard let image = UIImage(contentsOfFile: url("images/\(name).png").path()) else {
            assertionFailure("Imagem ausente: \(name)")
            return UIImage()
        }
        cache.setObject(image, forKey: name as NSString)
        return image
    }
}
