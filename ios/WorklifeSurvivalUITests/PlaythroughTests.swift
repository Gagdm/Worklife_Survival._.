import XCTest

/// Joga a partida inteira e guarda uma imagem de cada tela no relatório.
@MainActor
final class PlaythroughTests: XCTestCase {
    private let app = XCUIApplication()

    override func setUp() async throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .landscapeLeft
        app.launch()
    }

    func testFullPlaythrough() {
        for _ in 1...14 { capture("abertura", after: 0.7) }

        let start = app.buttons["Start"]
        XCTAssertTrue(start.waitForExistence(timeout: 40), "titulo")
        capture("titulo", after: 1.5)
        app.buttons["Configurações"].tap()
        XCTAssertTrue(app.buttons["Créditos"].waitForExistence(timeout: 8), "configuracoes")
        capture("configuracoes", after: 0.5)
        app.buttons["Créditos"].tap()
        XCTAssertTrue(app.staticTexts["Bianca Duarte De Moraes Guerra"].waitForExistence(timeout: 8), "creditos")
        capture("creditos-equipe", after: 0.5)
        app.buttons["Fechar"].tap()
        start.tap()
        for _ in 1...3 { capture("queda", after: 0.3) }

        tapContinue(naming: "chegada", timeout: 15)
        for chapter in 1...4 {
            tapContinue(naming: "mes\(chapter)-situacao")
            let option = app.buttons["option-\(chapter % 2)"]
            XCTAssertTrue(option.waitForExistence(timeout: 8), "mes\(chapter)-pergunta")
            capture("mes\(chapter)-pergunta", after: 0.5)
            option.tap()
            tapContinue(naming: "mes\(chapter)-resultado", settle: 2)
            capture("mes\(chapter)-caminhada", after: 0.6)
        }
        tapContinue(naming: "fim", timeout: 12)

        app.buttons["Menu"].tap()
        XCTAssertTrue(app.buttons["Reiniciar"].waitForExistence(timeout: 5), "menu")
        capture("menu", after: 0.5)
        app.buttons["Continuar"].tap()

        let replay = app.buttons["Jogar de novo"]
        XCTAssertTrue(replay.waitForExistence(timeout: 8), "jogar de novo")
        capture("creditos", after: 0.5)
        replay.tap()
        XCTAssertTrue(start.waitForExistence(timeout: 8), "volta ao titulo")
    }

    /// Reiniciar recomeça na chegada, e Início leva à tela inicial, de onde dá para jogar.
    @MainActor
    func testPauseMenuLeavesTheGame() {
        let start = app.buttons["Start"]
        XCTAssertTrue(start.waitForExistence(timeout: 40))
        Thread.sleep(forTimeInterval: 1.5)
        start.tap()
        for exit in ["Reiniciar", "Início", "Reiniciar", "Início"] {
            for screen in ["pergunta", "resultado", "caminhada"] {
                tapContinue(naming: "chegada", timeout: 15)
                tapContinue(naming: "situacao")
                let option = app.buttons["option-0"]
                XCTAssertTrue(option.waitForExistence(timeout: 8))
                if screen != "pergunta" {
                    option.tap()
                    XCTAssertTrue(app.buttons["Continuar"].waitForExistence(timeout: 10))
                }
                if screen == "caminhada" { app.buttons["Continuar"].tap() }
                app.buttons["Menu"].tap()
                XCTAssertTrue(app.buttons[exit].waitForExistence(timeout: 5))
                capture("menu-\(screen)", after: 0.3)
                app.buttons[exit].tap()
                capture("\(exit)-\(screen)", after: 0.1)
                guard exit == "Início" else { continue }
                XCTAssertTrue(start.waitForExistence(timeout: 8), screen)
                start.tap()
            }
        }
        tapContinue(naming: "chegada-de-novo", timeout: 15)
    }

    private func tapContinue(naming name: String, timeout: TimeInterval = 10, settle: TimeInterval = 0.8) {
        let button = app.buttons["Continuar"]
        XCTAssertTrue(button.waitForExistence(timeout: timeout), name)
        // Na chegada o botão já existe enquanto ela cai, mas o balão só aparece depois.
        capture(name, after: name.hasPrefix("chegada") ? 2.5 : settle)
        button.tap()
    }

    private func capture(_ name: String, after delay: TimeInterval) {
        Thread.sleep(forTimeInterval: delay)
        let attachment = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
