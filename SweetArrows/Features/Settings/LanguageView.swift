import SwiftUI

/// Settings > Language: the system language or one of the app's languages, each in its own name.
struct LanguageView: View {
    @Environment(AppModel.self) private var model

    private var languages: [(code: String, name: String)] {
        AppLanguage.supported
            .map { (code: $0, name: AppLanguage.nativeName($0)) }
            .sorted { $0.name.localizedStandardCompare($1.name) == .orderedAscending }
    }

    var body: some View {
        let language = model.language
        Form {
            Section {
                row(choice: nil, isSelected: language.choice == nil) {
                    Text("System language")
                }
            }
            Section {
                ForEach(languages, id: \.code) { item in
                    row(choice: item.code, isSelected: language.choice == item.code) {
                        VStack(alignment: .leading, spacing: 2) {
                            Text(verbatim: item.name)
                            if item.code != language.code {
                                Text(verbatim: language.name(of: item.code))
                                    .font(Theme.body(13))
                                    .foregroundStyle(Theme.ink.opacity(0.55))
                            }
                        }
                    }
                }
            }
        }
        .font(Theme.body())
        .scrollContentBackground(.hidden)
        .background(Theme.cream.ignoresSafeArea())
        .navigationTitle(Text("Language"))
        .navigationBarTitleDisplayMode(.inline)
    }

    private func row(choice: String?, isSelected: Bool, @ViewBuilder label: () -> some View) -> some View {
        Button {
            model.haptics.tap()
            model.language.select(choice)
        } label: {
            HStack {
                label()
                Spacer()
                if isSelected {
                    Image(systemName: "checkmark")
                        .font(.body.weight(.bold))
                        .foregroundStyle(Theme.heart)
                }
            }
            .contentShape(Rectangle())
        }
        .foregroundStyle(Theme.ink)
        .accessibilityIdentifier("language-\(choice ?? "system")")
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
}

#Preview {
    NavigationStack { LanguageView() }
        .environment(AppModel.preview())
}
