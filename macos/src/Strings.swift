import Foundation

/// Язык окна: выбранный пользователем, а до выбора язык системы.
enum Language: String {
    case en, ru

    static let system: Language = Locale.preferredLanguages.first?.hasPrefix("ru") == true ? .ru : .en

    var other: Language { self == .ru ? .en : .ru }
    var name: String { self == .ru ? "Русский" : "English" }
    func callAsFunction(_ en: String, _ ru: String) -> String { self == .ru ? ru : en }
}
