import XCTest

final class SweetArrowsUITests: XCTestCase {
    override func setUp() {
        continueAfterFailure = false
    }

    @MainActor
    func testPlayStartsTheEndlessGame() {
        let app = XCUIApplication()
        app.launchArguments = ["-uiTesting"]
        app.launch()

        let play = app.buttons["playButton"]
        XCTAssertTrue(play.waitForExistence(timeout: 5))
        play.tap()
        XCTAssertTrue(app.descendants(matching: .any)["score"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.buttons["Hint"].exists)
        XCTAssertTrue(app.buttons["Hammer"].exists)
        app.buttons["backButton"].tap()
        XCTAssertTrue(play.waitForExistence(timeout: 5))
    }

    /// Settings > Language switches the app's language at once and back to the system language.
    @MainActor
    func testLanguageCanBeChangedInSettings() {
        let app = XCUIApplication()
        app.launchArguments = ["-uiTesting", "-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()

        let settings = app.buttons["Settings"]
        XCTAssertTrue(settings.waitForExistence(timeout: 5))
        settings.tap()
        app.buttons["languageRow"].tap()
        XCTAssertTrue(app.navigationBars["Language"].waitForExistence(timeout: 5))
        // The list is lazy: rows further down only exist once scrolled into view.
        let dutch = app.buttons["language-nl"]
        for _ in 0..<8 where !dutch.isHittable { app.swipeUp() }
        dutch.tap()
        // Back to the top of the lazy list; its texts have switched to Dutch at once.
        let system = app.buttons["language-system"]
        for _ in 0..<8 where !system.isHittable { app.swipeDown() }
        // A button's texts are part of its label, not separate static texts.
        add(XCTAttachment(screenshot: app.screenshot()))
        XCTAssertTrue(system.label.contains("Systeemtaal"), "label: \(system.label)")
        system.tap()
        let english = NSPredicate(format: "label CONTAINS 'System language'")
        XCTAssertEqual(XCTWaiter.wait(for: [expectation(for: english, evaluatedWith: system)], timeout: 5), .completed,
                       "label: \(system.label)")
    }

    /// Screenshots of the main screens, attached to the test report (handy for checking layouts
    /// on different simulators and as a start for App Store screenshots).
    @MainActor
    func testScreenshotsOfMainScreens() {
        let app = XCUIApplication()
        app.launchArguments = ["-uiTesting"]
        app.launch()
        attach(app, "1-home")
        app.buttons["playButton"].tap()
        XCTAssertTrue(app.descendants(matching: .any)["score"].waitForExistence(timeout: 5))
        sleep(4)
        attach(app, "2-endless")
        app.buttons["backButton"].tap()
    }

    @MainActor
    private func attach(_ app: XCUIApplication, _ name: String) {
        let attachment = XCTAttachment(screenshot: app.screenshot())
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
