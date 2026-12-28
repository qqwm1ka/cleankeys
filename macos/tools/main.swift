// Проверка логики, снимки окна и иконка. В само приложение не входит.
import SwiftUI

let out = URL(fileURLWithPath: CommandLine.arguments[1])

struct Icon: View {
    var body: some View {
        ZStack {
            RoundedRectangle(cornerRadius: 185, style: .continuous)
                .fill(LinearGradient(colors: [Color(red: 0.16, green: 0.72, blue: 0.74), Color(red: 0.03, green: 0.36, blue: 0.45)],
                                     startPoint: .top, endPoint: .bottom))
            VStack(spacing: 34) {
                ForEach(0..<2, id: \.self) { r in
                    HStack(spacing: 34) { ForEach(0..<3, id: \.self) { c in key(dim: r == 1 && c == 2) } }
                }
                HStack(spacing: 34) { key(dim: false); key(dim: false, width: 368) }
            }
        }
        .frame(width: 824, height: 824)
        .frame(width: 1024, height: 1024)
    }
    func key(dim: Bool, width: CGFloat = 167) -> some View {
        RoundedRectangle(cornerRadius: 38, style: .continuous)
            .fill(.white.opacity(dim ? 0.35 : 0.95)).frame(width: width, height: 150)
    }
}

@MainActor func png(_ view: some View, _ name: String, scale: CGFloat) {
    let r = ImageRenderer(content: view)
    r.scale = scale
    let rep = NSBitmapImageRep(cgImage: r.cgImage!)
    try! rep.representation(using: .png, properties: [:])!.write(to: out.appendingPathComponent(name))
}

@MainActor func run() {
    var failed = 0
    func check(_ what: String, _ ok: Bool) { print(ok ? "ok  " : "FAIL", what); if !ok { failed += 1 } }
    func sys(_ subtype: Int16) -> CGEvent {
        NSEvent.otherEvent(with: .systemDefined, location: .zero, modifierFlags: [], timestamp: 0, windowNumber: 0,
                           context: nil, subtype: subtype, data1: 0, data2: 0)!.cgEvent!
    }
    let down = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: true)!
    let up = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: false)!
    let click = CGEvent(mouseEventSource: nil, mouseType: .leftMouseDown, mouseCursorPosition: .zero, mouseButton: .left)!
    check("keyDown swallowed", KeyboardLock.swallows(.keyDown, down))
    check("keyUp swallowed", KeyboardLock.swallows(.keyUp, up))
    check("modifiers swallowed", KeyboardLock.swallows(.flagsChanged, down))
    check("media keys swallowed", KeyboardLock.swallows(KeyboardLock.systemDefined, sys(8)))
    check("mouse-related system event passes", !KeyboardLock.swallows(KeyboardLock.systemDefined, sys(7)))
    check("click passes", !KeyboardLock.swallows(.leftMouseDown, click))
    check("mask has no mouse events", KeyboardLock.mask == (1<<10 | 1<<11 | 1<<12 | 1<<14))

    png(Icon(), "icon.png", scale: 1)
    for language in [Language.en, .ru] {
        // Подставляем язык на время снимка, настройки на диск не пишутся.
        UserDefaults.standard.setVolatileDomain(["language": language.rawValue], forName: UserDefaults.argumentDomain)
        let states = HStack(spacing: 0) {
            ForEach([KeyboardLock.Phase.ready, .needsAccess, .locked], id: \.self) { p in
                let l = KeyboardLock(); let _ = (l.phase = p)
                ContentView(lock: l)
            }
        }
        png(VStack(spacing: 0) {
            states.background(Color(white: 0.96)).environment(\.colorScheme, .light)
            states.background(Color(white: 0.13)).environment(\.colorScheme, .dark)
        }, "macos-\(language.rawValue).png", scale: 1.5)
    }
    exit(failed == 0 ? 0 : 1)
}
MainActor.assumeIsolated { run() }
