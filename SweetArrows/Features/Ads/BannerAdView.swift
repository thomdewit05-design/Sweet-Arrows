import SwiftUI
import UIKit
#if canImport(GoogleMobileAds)
import GoogleMobileAds
#endif

/// Adaptive AdMob banner at the bottom of the home screen, the shop and (owner's choice) the game,
/// where it sits below the booster bar, never over the board or its buttons. Shows from the first run,
/// once the consent flow is done.
///
/// When Google has no ad, the banner tries again later (30 s, then longer, up to 2 minutes).
/// Until an ad has arrived it takes no room, unless `keepsRoom` is set: the game keeps the space so the
/// board doesn't jump when an ad comes in.
struct BannerAdView: View {
    let adUnitID: String
    var keepsRoom = false

    @State private var hasAd = false

    var body: some View {
        GeometryReader { proxy in
            BannerRepresentable(adUnitID: adUnitID, width: proxy.size.width) { hasAd = $0 }
        }
        .frame(height: hasAd || keepsRoom ? 60 : 0)
        .clipped()
        .background(Theme.cream.opacity(hasAd || keepsRoom ? 1 : 0))
        .accessibilityHidden(!hasAd)
    }
}

private struct BannerRepresentable: UIViewRepresentable {
    let adUnitID: String
    let width: CGFloat
    let onAdChange: (Bool) -> Void

    func makeCoordinator() -> BannerLoader { BannerLoader(onAdChange: onAdChange) }

    func makeUIView(context: Context) -> UIView {
        #if canImport(GoogleMobileAds)
        let banner = BannerView(adSize: currentOrientationAnchoredAdaptiveBanner(width: max(width, 320)))
        banner.adUnitID = adUnitID
        banner.rootViewController = UIApplication.topViewController()
        banner.delegate = context.coordinator
        context.coordinator.banner = banner
        context.coordinator.load()
        return banner
        #else
        return UIView()
        #endif
    }

    func updateUIView(_ uiView: UIView, context: Context) {
        context.coordinator.onAdChange = onAdChange
    }

    static func dismantleUIView(_ uiView: UIView, coordinator: BannerLoader) {
        coordinator.stop()
    }
}

/// Loads the banner and retries with a growing pause when no ad comes back.
@MainActor
final class BannerLoader: NSObject {
    var onAdChange: (Bool) -> Void
    #if canImport(GoogleMobileAds)
    weak var banner: BannerView?
    #endif
    private var failures = 0
    private var retry: Task<Void, Never>?

    init(onAdChange: @escaping (Bool) -> Void) {
        self.onAdChange = onAdChange
    }

    /// Pause before the next try after `failures` failed loads in a row: 30, 60, 120, 120… seconds.
    static func retryDelay(afterFailures failures: Int) -> Int {
        min(30 << max(min(failures, 3) - 1, 0), 120)
    }

    func load() {
        #if canImport(GoogleMobileAds)
        banner?.load(Request())
        #endif
    }

    func stop() {
        retry?.cancel()
        retry = nil
        #if canImport(GoogleMobileAds)
        banner?.delegate = nil
        #endif
    }

    fileprivate func received() {
        failures = 0
        onAdChange(true)
    }

    fileprivate func failed() {
        failures += 1
        retry?.cancel()
        let seconds = Self.retryDelay(afterFailures: failures)
        retry = Task { [weak self] in
            try? await Task.sleep(for: .seconds(seconds))
            guard !Task.isCancelled else { return }
            self?.load()
        }
    }
}

#if canImport(GoogleMobileAds)
extension BannerLoader: BannerViewDelegate {
    nonisolated func bannerViewDidReceiveAd(_ bannerView: BannerView) {
        Task { @MainActor [weak self] in self?.received() }
    }

    nonisolated func bannerView(_ bannerView: BannerView, didFailToReceiveAdWithError error: any Error) {
        Task { @MainActor [weak self] in self?.failed() }
    }
}
#endif
