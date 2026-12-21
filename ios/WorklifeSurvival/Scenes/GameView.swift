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
            .coordinateSpace(.named(Self.space))
            .ignoresSafeArea()
        }
        .background(.white)
        .fontDesign(.rounded)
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
        Button {
            game.audio.play(.tap)
            game.setPaused(true)
        } label: {
            Image(systemName: "pause.fill")
                .font(.headline)
                .foregroundStyle(Theme.ink)
                .frame(width: 44, height: 44)
                .background(.white, in: .circle)
                .shadow(color: .black.opacity(0.18), radius: 6, y: 3)
        }
        .accessibilityLabel(game.story.ui.menu)
        .accessibilityHidden(game.isPaused)
        .padding(.leading, max(20, stage.insets.leading))
        .padding(.top, max(20, stage.insets.top))
    }
}
