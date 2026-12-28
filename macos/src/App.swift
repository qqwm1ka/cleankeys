import SwiftUI

@main
struct CleanKeysApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) private var delegate

    var body: some Scene {
        Window("CleanKeys", id: "main") {
            ContentView(lock: delegate.lock)
                .onReceive(delegate.lock.$phase) { phase in
                    // Пока клавиши отключены, окно с кнопкой держим поверх остальных.
                    NSApp.windows.first { $0.canBecomeMain }?.level = phase == .locked ? .floating : .normal
                }
        }
        .windowStyle(.hiddenTitleBar)
        .windowResizability(.contentSize)
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    let lock = KeyboardLock()
    func applicationShouldTerminateAfterLastWindowClosed(_ app: NSApplication) -> Bool { true }
    func applicationWillTerminate(_ note: Notification) { lock.unlock() }
}
