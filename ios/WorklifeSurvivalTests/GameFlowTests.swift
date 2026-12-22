import SwiftUI
import Testing
import UIKit
@testable import WorklifeSurvival

struct GameFlowTests {
    private func flow(at step: GameFlow.Step, chapters: Int = 4) -> GameFlow {
        var flow = GameFlow(chapterCount: chapters)
        for _ in 0..<20 where flow.step != step { flow.advance() }
        return flow
    }

    @Test func openingOrder() {
        var flow = GameFlow(chapterCount: 4)
        var seen = [flow.step]
        while flow.step != .question {
            flow.advance()
            seen.append(flow.step)
        }
        #expect(seen == [.studio, .academy, .title, .fall, .premise, .briefing, .question])
    }

    @Test func questionWaitsForAnAnswer() {
        var flow = flow(at: .question)
        flow.advance()
        #expect(flow.step == .question)
        flow.choose(1)
        #expect(flow.step == .outcome)
        #expect(flow.choice == 1)
    }

    @Test func goesThroughEveryChapterAndEnds() {
        var flow = flow(at: .question)
        for chapter in 0..<4 {
            #expect(flow.chapter == chapter)
            flow.choose(0)
            flow.advance()
            #expect(flow.step == (chapter == 3 ? .leave : .walk))
            if chapter < 3 { for _ in 0..<2 { flow.advance() } }
        }
        flow.advance()
        #expect(flow.step == .ending)
        flow.advance()
        flow.advance()
        #expect(flow.step == .title)
        #expect(flow.chapter == 0)
        #expect(flow.choices.isEmpty)
    }

    @Test func remembersEveryChoice() {
        var flow = GameFlow(chapterCount: 4)
        for option in [1, 0, 0, 1] {
            while flow.step != .question { flow.advance() }
            flow.choose(option)
        }
        #expect(flow.choices == [1, 0, 0, 1])
    }
}

struct StoryTests {
    @Test func scriptIsBundledAndComplete() throws {
        let story = try Story.load()
        #expect(story.chapters.map(\.id) == ["project", "product", "marketing", "business"])
        for chapter in story.chapters {
            #expect(chapter.options.count == 2)
            #expect(chapter.options.filter(\.correct).count == 1)
            let image = SharedAssets.url("images/backgrounds/\(chapter.background).webp")
            #expect((try? image.checkResourceIsReachable()) == true)
        }
    }

    @Test func hasAnEndingForEveryScore() throws {
        let story = try Story.load()
        #expect(story.endings.map(\.reaction) == [.dizzy, .awkward, .shrug, .proud, .party])
        for pose in ["cheer", "awkward", "shrug", "dizzy"] {
            let image = SharedAssets.url("images/adinha/\(pose).webp")
            #expect((try? image.checkResourceIsReachable()) == true)
        }
    }

    @Test func outcomeFollowsTheChoice() throws {
        let chapter = try #require(try Story.load().chapters.first)
        #expect(chapter.outcome(for: 0).headline == chapter.wrong.headline)
        #expect(chapter.outcome(for: 1).headline == chapter.correct.headline)
    }
}

struct WalkTests {
    /// No apoio, o pé recua exatamente o que o corpo avança.
    @Test func plantedFootDoesNotSlide() {
        let step = 0.01
        for phase in stride(from: 0, to: Footstep.stance - step, by: step) {
            let before = Footstep.position(phase: phase, stride: 1).advance
            let after = Footstep.position(phase: phase + step, stride: 1).advance
            #expect(abs((before - after) / 390 - Footstep.cycle * step) < 1e-9)
        }
    }

    @Test func gaitCoversTheDistance() {
        let gait = Gait(distance: 800, duration: 3.5, cycle: 200, start: 0.5)
        #expect(gait.at(0).distance == 0)
        #expect(abs(gait.at(10).distance - 800) < 1e-6)
    }
}

struct EyelidTests {
    /// Fecha e abre aos poucos: nenhum quadro salta mais que um terço do caminho.
    @Test func blinkIsGradual() {
        let frames = (0..<660).map { Eyelid.blink(at: Double($0) / 60) }
        #expect(frames.max() == 1)
        #expect(zip(frames, frames.dropFirst()).allSatisfy { abs($0 - $1) < 0.34 })
    }
}

struct SceneryTests {
    @Test func fruitIsBundled() {
        #expect(!Fruit.shared.sprout.leaf.path.isEmpty)
        #expect(Fruit.shared.apple.marks.count == 2)
    }


    /// Joga uma partida e diz em quais meses a ordem do roteiro apareceu invertida.
    private func play(_ flow: inout GameFlow) -> [Bool] {
        var swapped: [Bool] = []
        while flow.step != .leave {
            if flow.step == .question {
                #expect(flow.order.sorted() == [0, 1])
                swapped.append(flow.order == [1, 0])
                flow.choose(0)
            } else {
                flow.advance()
            }
        }
        return swapped
    }

    @Test func pauseMenuExits() {
        // Reiniciar começa outra partida na hora; Início volta à tela inicial.
        var flow = GameFlow(chapterCount: 4)
        while flow.step != .question { flow.advance() }
        flow.choose(1)
        flow.restart()
        #expect(flow.step == .premise && flow.chapter == 0 && flow.choices.isEmpty)
        flow.goHome()
        #expect(flow.step == .title && flow.choices.isEmpty)
    }

    @Test func everyOptionOrderCanHappen() {
        // São 16 sequências em quatro meses, e nenhuma se repete na partida seguinte.
        var flow = GameFlow(chapterCount: 4)
        var seen: Set<[Bool]> = []
        var previous: [Bool] = []
        for _ in 0..<1000 {
            let current = play(&flow)
            #expect(current != previous)
            seen.insert(current)
            previous = current
            flow.restart()
        }
        #expect(seen.count == 16)
    }

    /// Aparelhos deitados, do iPhone SE ao iPad de 13 polegadas, com a área segura de cada um.
    @Test(arguments: [
        (667.0, 375.0, 0.0), (852, 393, 59), (874, 402, 62), (956, 440, 62), (1133, 744, 0), (1210, 834, 0), (1376, 1032, 0),
    ])
    func titleFitsBesideTheSettingsButton(width: Double, height: Double, side: Double) {
        SharedAssets.registerFonts()
        let insets = EdgeInsets(top: 0, leading: side, bottom: 20, trailing: side)
        let stage = Stage(size: CGSize(width: width, height: height), insets: insets)
        let zoom = max(width / Stage.world.width, height / Stage.world.height)
        let sign = Sign("Worklife Survival", size: 118 * zoom, fitting: stage.titleWidth)
        let button = stage.controlInset.width + Theme.buttonHeight * stage.interface
        #expect((width - sign.width - sign.size * 0.11) / 2 > button + 10)
        #expect(sign.size > 40)
    }

    @Test func cityHasLayersFromFarToNear() {
        let depths = Scenery.shared.city.map(\.depth)
        #expect(depths.count > 5)
        #expect(depths == depths.sorted())
        #expect(Scenery.shared.garden.depth > depths.last!)
    }

    @Test func displayFontIsBundled() {
        SharedAssets.registerFonts()
        #expect(UIFont(name: "TitanOne", size: 20) != nil)
    }
}
