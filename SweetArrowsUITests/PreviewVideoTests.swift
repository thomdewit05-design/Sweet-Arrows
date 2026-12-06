import XCTest

/// Plays the demo game by itself for the App Store preview video (see Demo.swift, `-demoAutoplay`).
/// Only runs when the preview-video workflow sets PREVIEW_VIDEO; the workflow records the simulator
/// screen meanwhile and reads the tap log from the app's Documents folder.
final class PreviewVideoTests: XCTestCase {
    override func setUpWithError() throws {
        guard ProcessInfo.processInfo.environment["PREVIEW_VIDEO"] != nil else {
            throw XCTSkip("The preview video is only recorded by the preview-video workflow.")
        }
    }

    @MainActor
    func testAutoplayRun() {
        let app = XCUIApplication()
        app.launchArguments = [
            "-uiTesting", "-demo", "-demoAutoplay", "-AppleLanguages", "(en)", "-AppleLocale", "en_US",
        ]
        app.launch()
        let play = app.buttons["playButton"]
        XCTAssertTrue(play.waitForExistence(timeout: 10))
        sleep(2)
        play.tap()
        XCTAssertTrue(app.descendants(matching: .any)["score"].waitForExistence(timeout: 10))
        // Four minutes of play: the video tools cut the best moments from it.
        sleep(240)
        app.terminate()
    }
}
