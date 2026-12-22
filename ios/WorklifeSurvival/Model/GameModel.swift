import Observation
import SwiftUI

/// Estado do jogo compartilhado entre as telas.
@MainActor
@Observable
final class GameModel {
    let story: Story
    let audio = AudioPlayer()
    private(set) var flow: GameFlow
    private(set) var isPaused = false
    /// Configurações da tela inicial. O jogo só para no menu de pausa.
    private(set) var showsSettings = false
    /// Quem já viu a abertura na janela vai direto para o título.
    var hasSeenOpening = false

    init() {
        do {
            story = try Story.load()
        } catch {
            fatalError("O roteiro em shared/content/story.json não pôde ser lido: \(error)")
        }
        flow = GameFlow(chapterCount: story.chapters.count)
    }

    var chapter: Story.Chapter { story.chapters[flow.chapter] }
    var nextChapter: Story.Chapter? { story.chapters.dropFirst(flow.chapter + 1).first }

    /// Acertos e erros até agora, um por mês respondido.
    var results: [Bool] {
        zip(story.chapters, flow.choices).map { chapter, choice in chapter.options[choice].correct }
    }

    func advance() {
        change { $0.advance() }
    }

    func choose(_ option: Int) {
        change { $0.choose(option) }
    }

    func restart() {
        isPaused = false
        change { $0.restart() }
    }

    func setPaused(_ paused: Bool) {
        guard flow.canPause || !paused else { return }
        withAnimation(.easeOut(duration: 0.2)) { isPaused = paused }
    }

    func setSettings(shown: Bool) {
        guard flow.step == .title || !shown else { return }
        withAnimation(.easeOut(duration: 0.2)) { showsSettings = shown }
    }

    private func change(_ update: (inout GameFlow) -> Void) {
        var next = flow
        update(&next)
        withAnimation(next.step.entersWithFade ? .easeInOut(duration: 0.35) : nil) {
            flow = next
        }
        if next.step == .title { audio.startMusic() }
    }
}

private extension GameFlow.Step {
    /// As outras entradas são cortes secos, porque a cena anterior termina
    /// exatamente na mesma imagem.
    var entersWithFade: Bool {
        switch self {
        case .title, .outcome, .walk, .leave, .ending: true
        default: false
        }
    }
}
