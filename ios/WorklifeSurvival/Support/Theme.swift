import SwiftUI

/// Cores, medidas e tipografia. Os mesmos valores estão em `theme.py`.
///
/// Títulos e botões usam a Titan One nas duas versões: letras gordinhas e de
/// ponta redonda, como a adinha. Os textos longos ficam na SF Pro Rounded.
enum Theme {
    static let ink = Color(29, 33, 31) // o preto dos óculos e do cabinho da adinha
    static let secondary = Color(84, 72, 62)
    static let red = Color(218, 52, 23)
    static let paper = Color(255, 246, 226) // o creme do brilho da maçã
    static let newsprint = Color(253, 248, 236)
    static let leaf = Color(150, 222, 12)
    static let green = Color(62, 130, 32) // avançar
    static let amber = Color(255, 185, 78) // pausar e recomeçar
    static let star = Color(255, 211, 92)
    static let titleInk = Color(62, 27, 4)
    static let dusk = Color(40, 34, 60)

    static let outline: CGFloat = 3.5 // o mesmo traço em balões, botões e placas
    static let lip: CGFloat = 8 // altura da borda de baixo dos botões
    static let buttonHeight: CGFloat = 64
}

extension Color {
    init(_ red: Double, _ green: Double, _ blue: Double) {
        self.init(red: red / 255, green: green / 255, blue: blue / 255)
    }

    /// Converte `#RRGGBB`, formato usado no roteiro e no cenário.
    init(hex: String) {
        let value = UInt32(hex.trimmingCharacters(in: ["#"]), radix: 16) ?? 0
        self.init(Double(value >> 16 & 0xFF), Double(value >> 8 & 0xFF), Double(value & 0xFF))
    }
}

// MARK: - Escala

private struct InterfaceScaleKey: EnvironmentKey {
    static let defaultValue: CGFloat = 1
}

extension EnvironmentValues {
    /// Fator que leva as medidas da interface, pensadas para uma tela de
    /// 1280 × 800, ao tamanho do aparelho.
    var interfaceScale: CGFloat {
        get { self[InterfaceScaleKey.self] }
        set { self[InterfaceScaleKey.self] = newValue }
    }
}

// MARK: - Tipografia

enum GameFont {
    case display, bold, medium

    func font(size: CGFloat) -> Font {
        switch self {
        case .display: Font(UIFont(name: "TitanOne", size: size) ?? .systemFont(ofSize: size, weight: .black))
        case .bold: .system(size: size, weight: .bold, design: .rounded)
        case .medium: .system(size: size, weight: .medium, design: .rounded)
        }
    }
}

private struct GameFontModifier: ViewModifier {
    @Environment(\.interfaceScale) private var scale
    // Acompanha o tamanho de texto escolhido nos Ajustes do sistema.
    @ScaledMetric(relativeTo: .body) private var dynamic: CGFloat = 100
    let font: GameFont
    let size: CGFloat

    func body(content: Content) -> some View {
        content.font(font.font(size: size * scale * dynamic / 100))
    }
}

extension View {
    func gameFont(_ font: GameFont, _ size: CGFloat) -> some View {
        modifier(GameFontModifier(font: font, size: size))
    }
}
