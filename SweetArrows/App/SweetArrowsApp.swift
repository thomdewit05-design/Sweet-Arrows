import SwiftUI

@main
struct SweetArrowsApp: App {
    @State private var model = AppModel.live()
    @State private var backgroundedAt: Date?
    @Environment(\.scenePhase) private var scenePhase

    var body: some Scene {
        WindowGroup {
            RootView()
                .environment(model)
                .task {
                    model.audio.resume()  // the app is on screen now, so iOS lets the music start
                    model.analytics.log(.sessionStart)
                    model.gameCenter.authenticate()
                    await model.startConsentAndAds()
                }
                .onChange(of: scenePhase) { _, phase in
                    switch phase {
                    case .background:
                        backgroundedAt = Date()
                    case .active:
                        model.audio.resume()
                        if let away = backgroundedAt { model.ads.maybeShowAppOpen(awaySince: away) }
                        backgroundedAt = nil
                    default:
                        break
                    }
                }
        }
    }
}

/// Navigation root: Home, with the game, Shop and Settings pushed on top.
struct RootView: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        @Bindable var model = model
        NavigationStack(path: $model.path) {
            HomeView()
                .navigationDestination(for: Route.self) { route in
                    switch route {
                    case .endless: EndlessView()
                    case .shop: ShopView()
                    case .settings: SettingsView()
                    case .dailyReward: DailyRewardView()
                    }
                }
        }
        .tint(Theme.heart)
        // The language picked in Settings applies at once: texts, numbers and reading direction.
        .environment(\.locale, model.language.locale)
        .environment(\.layoutDirection, model.language.layoutDirection)
    }
}
