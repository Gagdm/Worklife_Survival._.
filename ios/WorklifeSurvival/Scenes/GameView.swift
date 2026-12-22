import SwiftUI

/// Escolhe a cena de cada passo e mostra o menu por cima.
struct GameView: View {
    static let space = "stage"

    @Environment(GameModel.self) private var game
    @Environment(\.scenePhase) private var scenePhase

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
                scene(stage)
                    .frame(width: stage.size.width, height: stage.size.height)
                    .clipped()
                    .allowsHitTesting(!game.isPaused)
                    .accessibilityHidden(game.isPaused)
                if game.flow.canPause { pauseButton(stage) }
                if game.isPaused { PauseMenuView().transition(.opacity) }
            }
            .frame(width: stage.size.width, height: stage.size.height)
            .environment(\.interfaceScale, stage.interface)
            .coordinateSpace(.named(Self.space))
            .ignoresSafeArea()
        }
        .background(.white)
        .preferredColorScheme(.light)
        .onChange(of: scenePhase) { _, phase in
            if phase != .active { game.setPaused(true) }
        }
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

    private func pauseButton(_ stage: Stage) -> some View {
        IconButton(icon: "pause.fill", label: game.story.ui.menu) {
            game.audio.play(.tap)
            game.setPaused(true)
        }
        .accessibilityHidden(game.isPaused)
        .padding(.leading, stage.controlInset.width)
        .padding(.top, stage.controlInset.height)
    }
}
