import SwiftUI

@main
struct WorklifeSurvivalApp: App {
    @State private var game = GameModel()

    var body: some Scene {
        WindowGroup {
            GameView()
                .environment(game)
                .statusBarHidden()
                .persistentSystemOverlays(.hidden)
        }
    }
}
