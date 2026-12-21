import Testing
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
    }
}

struct StoryTests {
    @Test func scriptIsBundledAndComplete() throws {
        let story = try Story.load()
        #expect(story.chapters.map(\.id) == ["project", "product", "marketing", "business"])
        for chapter in story.chapters {
            #expect(chapter.options.count == 2)
            #expect(chapter.options.filter(\.correct).count == 1)
            let image = SharedAssets.url("images/backgrounds/\(chapter.background).png")
            #expect((try? image.checkResourceIsReachable()) == true)
        }
    }

    @Test func outcomeFollowsTheChoice() throws {
        let chapter = try #require(try Story.load().chapters.first)
        #expect(chapter.outcome(for: 0).headline == chapter.wrong.headline)
        #expect(chapter.outcome(for: 1).headline == chapter.correct.headline)
    }
}
