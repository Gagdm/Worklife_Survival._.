import Foundation

/// Roteiro do jogo, lido de `shared/content/story.json`.
/// A versão Python usa o mesmo arquivo.
struct Story: Decodable {
    struct Message: Decodable {
        let eyebrow: String?
        let headline: String
        let body: [String]
    }

    /// Como a adinha recebe o resultado final.
    enum Reaction: String, Decodable {
        case dizzy, awkward, shrug, proud, party
    }

    struct Ending: Decodable {
        let reaction: Reaction
        let message: Message

        private enum CodingKeys: CodingKey { case reaction }

        init(from decoder: Decoder) throws {
            reaction = try decoder.container(keyedBy: CodingKeys.self).decode(Reaction.self, forKey: .reaction)
            message = try Message(from: decoder)
        }
    }

    struct Option: Decodable {
        let text: String
        let correct: Bool
    }

    struct Case: Decodable {
        let name: String
        let facts: [String]
    }

    struct Outcome: Decodable {
        let headline: String
        let message: String
        let contrast: String?
        let intro: String
        let conclusion: String?
    }

    struct Chapter: Decodable, Identifiable {
        let id: String
        let month: String
        let topic: String
        let background: String
        let accent: String
        let tint: String
        let headline: String
        let body: [String]
        let options: [Option]
        let `case`: Case
        let correct: Outcome
        let wrong: Outcome

        func outcome(for choice: Int) -> Outcome {
            options[choice].correct ? correct : wrong
        }
    }

    struct Studio: Decodable {
        let before: String
        let after: String
        let name: String
    }

    struct Academy: Decodable {
        let name: String
        let years: String
    }

    struct Labels: Decodable {
        let start: String
        let `continue`: String
        let replay: String
        let `case`: String
        let learned: String
        let menu: String
        let back: String
        let restart: String
        let home: String
        let mute: String
        let unmute: String
        let skip: String
        let score: String
        let settings: String
        let credits: String
        let close: String
    }

    let title: String
    let studio: Studio
    let academy: Academy
    let premise: Message
    let question: String
    let lesson: String
    let chapters: [Chapter]
    let endings: [Ending] // um para cada quantidade de acertos
    let credits: Message
    let creditsWithMistakes: Message
    let team: [String] // quem fez o jogo, na tela de créditos
    let challenge: String // desafio da Academy em que o jogo nasceu
    let ui: Labels

    static func load() throws -> Story {
        let data = try Data(contentsOf: SharedAssets.url("content/story.json"))
        return try JSONDecoder().decode(Story.self, from: data)
    }
}
