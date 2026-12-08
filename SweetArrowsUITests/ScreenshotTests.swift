import XCTest

/// App Store screenshots in Dutch and English, from the demo account (see Demo.swift).
/// Only runs when the screenshots workflow sets SCREENSHOTS; the PNGs are written to
/// ~/appstore-shots on the Mac that runs the simulator.
final class ScreenshotTests: XCTestCase {
    private var folder: URL!

    override func setUpWithError() throws {
        continueAfterFailure = true
        let environment = ProcessInfo.processInfo.environment
        guard environment["SCREENSHOTS"] != nil, let home = environment["SIMULATOR_HOST_HOME"] else {
            throw XCTSkip("Screenshots are only made by the screenshots workflow.")
        }
        folder = URL(fileURLWithPath: home).appendingPathComponent("appstore-shots")
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    }

    /// Every language of the App Store page, with the region used for numbers and dates.
    private static let locales: [String: String] = [
        "en": "en_US", "nl": "nl_NL", "de": "de_DE", "fr": "fr_FR", "es": "es_ES", "it": "it_IT",
        "pt-BR": "pt_BR", "pl": "pl_PL", "tr": "tr_TR", "ru": "ru_RU", "ja": "ja_JP", "ko": "ko_KR",
        "zh-Hans": "zh_CN", "zh-Hant": "zh_TW", "ar": "ar_SA", "hi": "hi_IN", "id": "id_ID",
        "th": "th_TH", "vi": "vi_VN", "uk": "uk_UA", "cs": "cs_CZ", "sk": "sk_SK", "hr": "hr_HR", "ro": "ro_RO",
        "sv": "sv_SE", "da": "da_DK", "nb": "nb_NO", "fi": "fi_FI", "hu": "hu_HU", "el": "el_GR", "he": "he_IL",
        "ms": "ms_MY", "ca": "ca_ES", "pt-PT": "pt_PT",
    ]

    /// The workflow picks the languages with SCREENSHOT_LANGUAGES ("de fr ja"); all of them when unset.
    private var languages: [String] {
        let wanted = ProcessInfo.processInfo.environment["SCREENSHOT_LANGUAGES"]?
            .split(separator: " ").map(String.init) ?? []
        return wanted.isEmpty ? Self.locales.keys.sorted() : wanted
    }

    @MainActor
    func testAppStoreScreenshots() {
        for language in languages {
            shootMainScreens(language)
            shootResult(language)
            shootGift(language)
        }
    }

    @MainActor
    private func launch(_ language: String, extra: [String] = []) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = [
            "-uiTesting", "-demo", "-AppleLanguages", "(\(language))",
            "-AppleLocale", Self.locales[language] ?? "en_US",
        ] + extra
        app.launch()
        return app
    }

    @MainActor
    private func shootMainScreens(_ language: String) {
        let app = launch(language)
        let play = app.buttons["playButton"]
        XCTAssertTrue(play.waitForExistence(timeout: 10))
        sleep(3)
        save("\(language)-2-home")

        app.buttons["shopButton"].tap()
        sleep(2)
        save("\(language)-4-shop")
        app.navigationBars.buttons.element(boundBy: 0).tap()
        XCTAssertTrue(play.waitForExistence(timeout: 5))
        sleep(1)

        play.tap()
        XCTAssertTrue(app.descendants(matching: .any)["score"].waitForExistence(timeout: 10))
        sleep(2)
        // In the demo the showcase move happens on this tap; catch the celebration right after it.
        app.descendants(matching: .any)["board"].coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        // Three frames are enough to catch the combo; frame 01 goes on the App Store.
        for frame in 0..<3 {
            usleep(150_000)
            save("\(language)-1-game-\(String(format: "%02d", frame))")
        }
        app.terminate()
    }

    @MainActor
    private func shootResult(_ language: String) {
        let app = launch(language, extra: ["-demoResult"])
        app.buttons["playButton"].tap()
        XCTAssertTrue(app.descendants(matching: .any)["resultScore"].waitForExistence(timeout: 10))
        sleep(4)
        save("\(language)-3-result")
        app.terminate()
    }

    @MainActor
    private func shootGift(_ language: String) {
        let app = launch(language, extra: ["-demoGift"])
        XCTAssertTrue(app.buttons["claimDailyReward"].waitForExistence(timeout: 10))
        sleep(2)
        save("\(language)-5-gift")
        app.terminate()
    }

    @MainActor
    private func save(_ name: String) {
        let data = XCUIScreen.main.screenshot().pngRepresentation
        // iPad shots get their own names, so one run can make both sets.
        let file = UIDevice.current.userInterfaceIdiom == .pad ? "ipad-\(name)" : name
        try? data.write(to: folder.appendingPathComponent("\(file).png"))
        let attachment = XCTAttachment(data: data, uniformTypeIdentifier: "public.png")
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
