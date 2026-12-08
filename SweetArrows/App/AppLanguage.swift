import Foundation
import Observation
import SwiftUI

/// The app's language: the system's (the default) or one the player picks in Settings.
///
/// A choice applies at once: SwiftUI looks up its texts in the locale of the environment (set in RootView),
/// SpriteKit texts come from `string(_:)`. It is also stored as the app's "AppleLanguages", the same setting
/// as iOS Settings > Sweet Arrows > Language, so from the next launch iOS itself (alerts, consent,
/// Game Center) uses it too.
@MainActor
@Observable
final class AppLanguage {
    static let shared = AppLanguage()

    /// Every language the app is translated into (CFBundleLocalizations in project.yml).
    static let supported = [
        "en", "nl", "de", "fr", "es", "pt-BR", "tr", "id", "zh-Hans", "zh-Hant", "ja", "ko", "ru", "ar", "hi",
        "it", "pl", "vi", "th", "uk", "cs", "sk", "hr", "ro", "sv", "da", "nb", "fi", "hu", "el", "he", "ms",
        "ca", "pt-PT",
    ]

    /// The player's choice; nil follows the system language.
    private(set) var choice: String?
    /// The language the app shows now.
    private(set) var code: String
    private var bundle: Bundle

    /// UI tests start the app with their own languages and must not leave a choice behind.
    private let persists: Bool

    init(persists: Bool = !ProcessInfo.processInfo.arguments.contains("-uiTesting")) {
        self.persists = persists
        choice = persists ? Self.storedChoice() : nil
        let current = Bundle.main.preferredLocalizations.first ?? "en"
        code = current
        bundle = Self.bundle(for: current)
    }

    /// The chosen language with the player's own region, so numbers keep their usual format.
    var locale: Locale {
        var components = Locale.Components(locale: .current)
        components.languageComponents = Locale.Language.Components(identifier: code)
        return Locale(components: components)
    }

    var layoutDirection: LayoutDirection {
        Locale.Language(identifier: code).characterDirection == .rightToLeft ? .rightToLeft : .leftToRight
    }

    func select(_ newChoice: String?) {
        choice = newChoice
        if persists {
            if let newChoice {
                UserDefaults.standard.set([newChoice], forKey: "AppleLanguages")
            } else {
                UserDefaults.standard.removeObject(forKey: "AppleLanguages")
            }
        }
        code = newChoice ?? Self.systemLanguage()
        bundle = Self.bundle(for: code)
    }

    /// A text from the string catalog in the app's language (for SpriteKit; SwiftUI does this itself).
    func string(_ key: String) -> String {
        bundle.localizedString(forKey: key, value: key, table: nil)
    }

    /// The language's name in that language, e.g. "Deutsch" or "日本語".
    static func nativeName(_ code: String) -> String {
        let locale = Locale(identifier: code)
        let name = locale.localizedString(forIdentifier: code) ?? code
        return name.prefix(1).uppercased(with: locale) + name.dropFirst()
    }

    /// The name of a language in the language the app shows now.
    func name(of code: String) -> String {
        locale.localizedString(forIdentifier: code) ?? code
    }

    private static func storedChoice() -> String? {
        guard let id = Bundle.main.bundleIdentifier,
              let list = UserDefaults.standard.persistentDomain(forName: id)?["AppleLanguages"] as? [String],
              let first = list.first
        else { return nil }
        return Bundle.preferredLocalizations(from: supported, forPreferences: [first]).first
    }

    private static func systemLanguage() -> String {
        let global = UserDefaults.standard.persistentDomain(forName: UserDefaults.globalDomain)?["AppleLanguages"]
        let preferences = global as? [String] ?? Locale.preferredLanguages
        return Bundle.preferredLocalizations(from: supported, forPreferences: preferences).first ?? "en"
    }

    private static func bundle(for code: String) -> Bundle {
        Bundle.main.path(forResource: code, ofType: "lproj").flatMap { Bundle(path: $0) } ?? .main
    }
}
