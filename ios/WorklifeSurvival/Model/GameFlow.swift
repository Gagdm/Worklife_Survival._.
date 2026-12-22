/// Ordem das telas do jogo.
///
/// Não depende de SwiftUI, por isso pode ser testada sozinha. O equivalente em
/// Python é o `flow.py`, e os dois devem continuar iguais.
struct GameFlow: Equatable {
    enum Step {
        case studio, academy, title, fall, premise
        case briefing, question, outcome, walk
        case leave, ending, credits
    }

    let chapterCount: Int
    private(set) var step = Step.studio
    private(set) var chapter = 0
    private(set) var choices: [Int] = []
    /// Meses em que a ordem das alternativas do roteiro aparece invertida.
    private var swapped: [Bool]

    /// Resposta do capítulo atual.
    var choice: Int? { choices.indices.contains(chapter) ? choices[chapter] : nil }

    init(chapterCount: Int) {
        self.chapterCount = chapterCount
        swapped = Self.shuffle(chapterCount, after: [])
    }

    /// Ordem das alternativas na tela: qual delas é a A e qual é a B.
    var order: [Int] { swapped[chapter] ? [1, 0] : [0, 1] }

    /// Cada mês tem o seu cara ou coroa, então um não dá pista do outro.
    /// Só não vale repetir a sequência da partida anterior.
    private static func shuffle(_ count: Int, after previous: [Bool]) -> [Bool] {
        var swapped = previous
        while swapped == previous {
            swapped = (0..<count).map { _ in Bool.random() }
        }
        return swapped
    }

    var canPause: Bool {
        switch step {
        case .studio, .academy, .title, .fall: false
        default: true
        }
    }

    /// Vai para o próximo passo. Na pergunta, só `choose` avança.
    mutating func advance() {
        switch step {
        case .studio: step = .academy
        case .academy: step = .title
        case .title: step = .fall
        case .fall: step = .premise
        case .premise: step = .briefing
        case .briefing: step = .question
        case .question: break
        case .outcome: step = chapter == chapterCount - 1 ? .leave : .walk
        case .walk:
            chapter += 1
            step = .briefing
        case .leave: step = .ending
        case .ending: step = .credits
        case .credits: goHome()
        }
    }

    mutating func choose(_ option: Int) {
        guard step == .question else { return }
        choices.append(option)
        step = .outcome
    }

    /// Volta à tela inicial, sem repetir as animações de abertura.
    mutating func goHome() {
        restart()
        step = .title
    }

    /// Começa outra partida na hora, a partir da chegada ao escritório.
    mutating func restart() {
        step = .premise
        chapter = 0
        choices = []
        swapped = Self.shuffle(chapterCount, after: swapped)
    }
}
