import SwiftUI

enum Theme {
    static let ink = Color(red: 29 / 255, green: 29 / 255, blue: 31 / 255)
    static let secondary = Color(red: 88 / 255, green: 88 / 255, blue: 94 / 255)
    static let brick = Color(red: 126 / 255, green: 63 / 255, blue: 17 / 255)
    static let glass = Color(red: 1, green: 185 / 255, blue: 78 / 255)
    static let cardRadius: CGFloat = 24
    static let controlRadius: CGFloat = 16
}

extension Color {
    /// Converte `#RRGGBB`, formato usado no roteiro.
    init(hex: String) {
        let value = UInt32(hex.trimmingCharacters(in: ["#"]), radix: 16) ?? 0
        self.init(
            red: Double(value >> 16 & 0xFF) / 255,
            green: Double(value >> 8 & 0xFF) / 255,
            blue: Double(value & 0xFF) / 255
        )
    }
}

extension View {
    /// Cartão branco usado nos balões, no caso real e no menu.
    func cardBackground() -> some View {
        // A sombra fica só na forma, para não aparecer também atrás do texto.
        background {
            RoundedRectangle(cornerRadius: Theme.cardRadius, style: .continuous)
                .fill(.white)
                .shadow(color: .black.opacity(0.18), radius: 14, y: 6)
        }
    }
}
