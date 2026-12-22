import SwiftUI

/// Medidas da tela: o cenário ocupa tudo e o conteúdo respeita a área segura.
struct Stage: Equatable {
    static let world = CGSize(width: 1512, height: 982)
    static let groundRatio = 0.93

    let size: CGSize
    let insets: EdgeInsets

    /// Escala dos desenhos, a partir de uma tela de referência de 1280 × 800.
    var unit: CGFloat { min(size.width / 1280, size.height / 800) }
    /// Escala dos textos e botões. No iPhone encolhe menos que os desenhos, para
    /// o texto continuar legível e os botões terem pelo menos 44 pt.
    var interface: CGFloat { min(1.2, max(0.72, unit * 1.2)) }
    var adinhaHeight: CGFloat { max(132, 250 * unit) }
    var adinhaX: CGFloat { max(size.width * 0.16, insets.leading + adinhaHeight * 0.62) }
    /// Respiro do botão de pausa até as bordas. Em cima sobra espaço para a folhinha.
    var controlInset: CGSize {
        CGSize(width: max(24 * interface, insets.leading), height: max(48 * interface, insets.top + 24 * interface))
    }
    /// Espaço entre o botão de pausa, o placar e a plaquinha do mês.
    static let controlGap: CGFloat = 20
    /// Largura livre no meio do topo: desconta o botão do canto e o mesmo espaço à direita.
    var titleWidth: CGFloat {
        size.width - 2 * (max(controlInset.width, insets.trailing) + (Theme.buttonHeight + Self.controlGap) * interface)
    }
    var ground: CGFloat { size.height * Self.groundRatio }
}

/// Cenário preenchendo a tela sem distorcer, com o chão sempre visível.
///
/// A imagem já vem no tamanho exato e anda de pixel em pixel. Entre dois pixels,
/// ela seria redesenhada borrada a cada quadro e pareceria tremer.
struct Backdrop: View {
    @Environment(\.displayScale) private var displayScale
    let name: String
    let stage: Stage
    /// Deslocamento para o lado, na caminhada entre as salas.
    var shift: CGFloat = 0

    var body: some View {
        let size = Self.size(on: stage.size, scale: displayScale)
        Image(uiImage: SharedAssets.backdrop(name, size: size, scale: displayScale))
            .offset(
                x: aligned((stage.size.width - size.width) / 2),
                y: aligned((stage.size.height - size.height) * 0.85)
            )
            .frame(width: stage.size.width, height: stage.size.height, alignment: .topLeading)
            .clipped()
            .offset(x: aligned(shift))
            .accessibilityHidden(true)
    }

    /// Tamanho que cobre a tela, em pixels inteiros.
    static func size(on screen: CGSize, scale: CGFloat) -> CGSize {
        let zoom = max(screen.width / Stage.world.width, screen.height / Stage.world.height)
        return CGSize(
            width: (Stage.world.width * zoom * scale).rounded(.up) / scale,
            height: (Stage.world.height * zoom * scale).rounded(.up) / scale
        )
    }

    private func aligned(_ value: CGFloat) -> CGFloat {
        (value * displayScale).rounded() / displayScale
    }
}
