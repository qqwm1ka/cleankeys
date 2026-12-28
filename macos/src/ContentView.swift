import SwiftUI

struct ContentView: View {
    @ObservedObject var lock: KeyboardLock
    @AppStorage("language") private var language = Language.system
    @State private var holding = false

    private static let accent = Color(red: 0.05, green: 0.50, blue: 0.56)
    private let holdTime = 1.0
    private var locked: Bool { lock.phase == .locked }

    var body: some View {
        VStack(spacing: 0) {
            mainButton
                .padding(.top, 58)
            Text(title)
                .font(.system(size: 22, weight: .semibold))
                .padding(.top, 28)
            Text(detail)
                .font(.system(size: 13))
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .lineSpacing(2)
                .fixedSize(horizontal: false, vertical: true)
                .frame(height: 54, alignment: .top)
                .padding(.top, 8)
            footer
                .frame(height: 28)
                .padding(.top, 14)
            Spacer(minLength: 0)
            links
                .padding(.bottom, 14)
        }
        .padding(.horizontal, 32)
        .frame(width: 340, height: 420)
    }

    private var mainButton: some View {
        ZStack {
            Circle().fill(locked ? Self.accent : Color.primary.opacity(0.08))
            Circle()
                .trim(from: 0, to: holding ? 1 : 0)
                .stroke(Self.accent, style: StrokeStyle(lineWidth: 5, lineCap: .round))
                .rotationEffect(.degrees(-90))
                .padding(-9)
                .animation(holding ? .linear(duration: holdTime) : .easeOut(duration: 0.15), value: holding)
            Image(systemName: locked ? "lock.fill" : "keyboard")
                .font(.system(size: 50, weight: .regular))
                .foregroundStyle(locked ? Color.white : Color.primary)
        }
        .frame(width: 144, height: 144)
        .contentShape(Circle())
        .modifier(PressModifier(locked: locked, holdTime: holdTime, holding: $holding,
                                lock: lock.lock, unlock: lock.unlock))
        .accessibilityElement()
        .accessibilityAddTraits(.isButton)
        .accessibilityLabel(locked ? language("Turn the keyboard on", "Включить клавиатуру")
                                   : language("Turn the keyboard off", "Отключить клавиатуру"))
        .accessibilityAction { locked ? lock.unlock() : lock.lock() }
    }

    private var title: String {
        switch lock.phase {
        case .ready: language("Keyboard is on", "Клавиатура работает")
        case .needsAccess: language("Access needed", "Нужен доступ")
        case .locked: language("Ready to wipe", "Можно протирать")
        }
    }

    private var detail: String {
        switch lock.phase {
        case .ready: language("Click the button and the keys\nwill stop responding",
                              "Нажми на кнопку, и клавиши\nперестанут реагировать")
        case .needsAccess: language("Turn CleanKeys on in Accessibility,\notherwise macOS won't let it block the keys",
                                    "Включи CleanKeys в разделе «Универсальный доступ», иначе macOS не даст отключить клавиши")
        case .locked: language("The keys are off. To turn them back on,\nhold the button with the mouse for a second",
                               "Клавиши отключены. Чтобы включить их,\nзажми кнопку мышью на секунду")
        }
    }

    private var clock: String { "\(lock.remaining / 60):" + String(format: "%02d", lock.remaining % 60) }

    /// Во время протирки ссылок нет: случайное касание трекпада открыло бы браузер.
    private var links: some View {
        HStack(spacing: 20) {
            Button(language.other.name) { language = language.other }
            Button("GitHub") { NSWorkspace.shared.open(URL(string: "https://github.com/qqwm1ka/cleankeys")!) }
                .help("github.com/qqwm1ka/cleankeys")
        }
        .buttonStyle(LinkStyle())
        .opacity(locked ? 0 : 1)
        .disabled(locked)
        .accessibilityHidden(locked)
    }

    @ViewBuilder private var footer: some View {
        switch lock.phase {
        case .ready:
            EmptyView()
        case .needsAccess:
            Button(language("Open Settings", "Открыть настройки"), action: lock.openAccessSettings)
        case .locked:
            Text(language("Back on automatically in", "Включатся сами через") + " \(clock)")
                .font(.system(size: 12))
                .monospacedDigit()
                .foregroundStyle(.secondary)
        }
    }
}

private struct LinkStyle: ButtonStyle {
    @State private var hovering = false

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.system(size: 12))
            .underline(hovering)
            .foregroundStyle(hovering ? .primary : .secondary)
            .frame(minHeight: 28)
            .contentShape(Rectangle())
            .onHover { hovering = $0 }
    }
}

/// Блокировка одним кликом, разблокировка удержанием: тряпка на трекпаде не снимет её случайно.
private struct PressModifier: ViewModifier {
    let locked: Bool
    let holdTime: Double
    @Binding var holding: Bool
    let lock: () -> Void
    let unlock: () -> Void

    func body(content: Content) -> some View {
        if locked {
            content.onLongPressGesture(minimumDuration: holdTime, maximumDistance: 60) {
                holding = false
                unlock()
            } onPressingChanged: { holding = $0 }
        } else {
            content.onTapGesture(perform: lock)
        }
    }
}
