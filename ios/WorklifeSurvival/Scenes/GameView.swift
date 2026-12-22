import SwiftUI

/// Escolhe a cena de cada passo e mostra o menu por cima.
struct GameView: View {
    static let space = "stage"

    @Environment(GameModel.self) private var game
    @Environment(\.scenePhase) private var scenePhase
    @Environment(\.displayScale) private var displayScale

    /// Há um menu por cima da cena.
    private var isCovered: Bool { game.isPaused || game.showsSettings }

    var body: some View {
        GeometryReader { proxy in
            let insets = proxy.safeAreaInsets
            let stage = Stage(
                size: CGSize(
                    width: proxy.size.width + insets.leading + insets.trailing,
                    height: proxy.size.height + insets.top + insets.bottom
                ),
                insets: insets
            )
            ZStack(alignment: .topLeading) {
                if game.flow.step == .studio { glassWarmUp }
                scene(stage)
                    .id(game.round)
                    .transition(.identity)
                    .frame(width: stage.size.width, height: stage.size.height)
                    .clipped()
                    .disabled(isCovered)
                    .allowsHitTesting(!isCovered)
                    .accessibilityHidden(isCovered)
                if game.flow.canPause { controls(stage) }
                ZStack {
                    if game.isPaused { PauseMenuView().transition(.opacity) }
                }
                .animation(.easeOut(duration: 0.2), value: game.isPaused)
                if game.showsSettings { SettingsView().transition(.opacity) }
            }
            .frame(width: stage.size.width, height: stage.size.height)
            .environment(\.interfaceScale, stage.interface)
            .coordinateSpace(.named(Self.space))
            .ignoresSafeArea()
            // Só depois da abertura, para não disputar com ela.
            .task(id: game.hasSeenOpening ? stage.size : nil) {
                guard game.hasSeenOpening else { return }
                await SharedAssets.prepareBackdrops(
                    game.story.chapters.map(\.background) + ["doorway"],
                    size: Backdrop.size(on: stage.size, scale: displayScale), scale: displayScale
                )
            }
        }
        .background(.white)
        .preferredColorScheme(.light)
        .onChange(of: scenePhase) { _, phase in
            if phase != .active { game.setPaused(true) }
        }
    }

    /// O primeiro vidro do sistema leva uns 100 ms para ser montado. Feito atrás da
    /// abertura, ele não trava a tela inicial quando o Start aparece.
    private var glassWarmUp: some View {
        KeyButton(action: {}) { Text(verbatim: " ").padding(40) }
            .allowsHitTesting(false)
            .accessibilityHidden(true)
    }

    @ViewBuilder
    private func scene(_ stage: Stage) -> some View {
        switch game.flow.step {
        case .studio:
            StudioSplashView(stage: stage)
        case .academy:
            AcademySplashView(stage: stage)
        case .title, .fall:
            FacadeView(stage: stage).transition(.opacity)
        case .premise, .briefing, .question:
            OfficeView(stage: stage)
        case .outcome:
            OutcomeView(stage: stage).transition(.opacity)
        case .walk, .leave:
            WalkView(stage: stage)
        case .ending, .credits:
            EndingView(stage: stage).transition(.opacity)
        }
    }

    /// Pausa e placar, no canto de cima.
    private func controls(_ stage: Stage) -> some View {
        HStack(spacing: Stage.controlGap * stage.interface) {
            IconButton(icon: "pause.fill", label: game.story.ui.menu) {
                game.audio.play(.tap)
                game.setPaused(true)
            }
            .disabled(game.isPaused)
            ScoreView(
                results: game.results, total: game.story.chapters.count, label: game.story.ui.score
            )
        }
        .accessibilityHidden(game.isPaused)
        .padding(.leading, stage.controlInset.width)
        .padding(.top, stage.controlInset.height)
    }
}
