import Observation
import SwiftUI

/// Estado do jogo compartilhado entre as telas.
@MainActor
@Observable
final class GameModel {
    let story: Story
    let audio = AudioPlayer()
    private(set) var flow: GameFlow
    /// Quando o passo atual começou.
    private(set) var stepBegan = Date.now
    private(set) var isPaused = false
    /// Muda quando a partida é abandonada, para todas as cenas recomeçarem do zero.
    private(set) var round = 0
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
        if flow.step == .credits { return goHome() }
        change { $0.advance() }
    }

    func choose(_ option: Int) {
        change { $0.choose(option) }
    }

    func restart() {
        leave { $0.restart() }
    }

    func goHome() {
        leave { $0.goHome() }
    }

    func setPaused(_ paused: Bool) {
        guard flow.canPause || !paused else { return }
        withAnimation(.easeOut(duration: 0.2)) { isPaused = paused }
    }

    func setSettings(shown: Bool) {
        guard flow.step == .title || !shown else { return }
        withAnimation(.easeOut(duration: 0.2)) { showsSettings = shown }
    }

    /// Abandona a partida. A cena antiga sai na hora: se sumisse aos poucos,
    /// mostraria a primeira mensagem do jogo, porque os meses já voltaram ao começo.
    private func leave(_ update: (inout GameFlow) -> Void) {
        change(leaving: true, update)
    }

    private func change(leaving: Bool = false, _ update: (inout GameFlow) -> Void) {
        var next = flow
        update(&next)
        stepBegan = .now
        withAnimation(!leaving && next.step.entersWithFade ? .easeInOut(duration: 0.35) : nil) {
            // Tudo na mesma atualização. Em duas, o SwiftUI criava a cena antiga outra vez,
            // só para trocá-la em seguida, e às vezes ela ficava na tela.
            if leaving {
                isPaused = false
                round += 1
            }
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
