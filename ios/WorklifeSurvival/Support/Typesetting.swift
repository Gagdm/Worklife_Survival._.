import SwiftUI

extension String {
    /// Prende com espaços fixos as palavras que não podem ficar sozinhas: as de
    /// uma letra no fim da linha e as últimas do parágrafo.
    var typeset: String {
        var words = split(separator: " ").map(String.init)
        guard var line = words.popLast() else { return self }
        while line.count < 12, let word = words.popLast() {
            line = word + "\u{00A0}" + line
        }
        for word in words.reversed() {
            let isLoose = word.count == 1 && word.first?.isLetter == true
            line = word + (isLoose ? "\u{00A0}" : " ") + line
        }
        return line
    }
}

/// Estreita o texto até o limite em que ele ganharia uma linha, para que todas
/// as linhas tenham quase o mesmo comprimento.
struct BalancedLines: Layout {
    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        guard let text = subviews.first else { return .zero }
        guard let width = proposal.width, width.isFinite, width > 0 else {
            return text.sizeThatFits(proposal)
        }
        let full = text.sizeThatFits(ProposedViewSize(width: width, height: nil))
        // Sem altura para o texto inteiro, é ele quem decide como encolher.
        if let height = proposal.height, height < full.height {
            return text.sizeThatFits(proposal)
        }
        var (tooNarrow, fits) = (full.width / 2, full.width)
        while fits - tooNarrow > 3 {
            let middle = (tooNarrow + fits) / 2
            let size = text.sizeThatFits(ProposedViewSize(width: middle, height: nil))
            if size.height > full.height + 1 { tooNarrow = middle } else { fits = middle }
        }
        return CGSize(width: fits.rounded(.up), height: full.height)
    }

    func placeSubviews(
        in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()
    ) {
        subviews.first?.place(at: bounds.origin, proposal: ProposedViewSize(bounds.size))
    }
}
