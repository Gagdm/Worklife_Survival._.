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
    var ground: CGFloat { size.height * Self.groundRatio }
}

/// Cenário preenchendo a tela sem distorcer, com o chão sempre visível.
struct Backdrop: View {
    let name: String
    let stage: Stage

    var body: some View {
        let zoom = max(stage.size.width / Stage.world.width, stage.size.height / Stage.world.height)
        let height = Stage.world.height * zoom
        SharedAssets.image("backgrounds/\(name)", height: height)
            .resizable()
            .frame(width: Stage.world.width * zoom, height: height)
            .position(
                x: stage.size.width / 2,
                y: height / 2 - (height - stage.size.height) * 0.85
            )
            .frame(width: stage.size.width, height: stage.size.height)
            .clipped()
            .accessibilityHidden(true)
    }
}
