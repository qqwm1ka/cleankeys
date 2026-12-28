import AppKit
import IOKit.hidsystem

/// Глотает все события клавиатуры, пока включена блокировка. Мышь и трекпад не трогает.
final class KeyboardLock: ObservableObject {
    enum Phase { case ready, needsAccess, locked }

    static let autoUnlockSeconds = 300

    @Published var phase: Phase = .ready
    @Published var remaining = KeyboardLock.autoUnlockSeconds

    private var tap: CFMachPort?
    private var source: CFRunLoopSource?
    private var timer: Timer?
    private var activity: NSObjectProtocol?
    private var capsWasOn = false
    private var observing = false

    // MARK: Что именно глушим

    static let systemDefined = CGEventType(rawValue: 14)!
    static let mask: CGEventMask = [CGEventType.keyDown, .keyUp, .flagsChanged, systemDefined]
        .reduce(0) { $0 | (1 << CGEventMask($1.rawValue)) }

    static func swallows(_ type: CGEventType, _ event: CGEvent) -> Bool {
        switch type {
        case .keyDown, .keyUp, .flagsChanged:
            return true
        case systemDefined:
            // Подтип 8: громкость, яркость, плеер. Остальные подтипы нужны мыши и системе.
            return NSEvent(cgEvent: event)?.subtype.rawValue == 8
        default:
            return false
        }
    }

    // MARK: Управление

    func lock() {
        guard phase != .locked else { return }
        guard AXIsProcessTrusted() else {
            let key = kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String
            _ = AXIsProcessTrustedWithOptions([key: true] as CFDictionary)
            waitForAccess()
            return
        }
        guard startTap() else { waitForAccess(); return }

        observeScreenLock()
        capsWasOn = Self.capsLock
        activity = ProcessInfo.processInfo.beginActivity(
            options: [.userInitiated, .idleDisplaySleepDisabled], reason: "Keyboard cleaning")
        remaining = Self.autoUnlockSeconds
        phase = .locked
        every(1) { [weak self] in
            guard let self else { return }
            self.remaining -= 1
            if self.remaining <= 0 { self.unlock() }
        }
    }

    func unlock() {
        guard phase == .locked else { return }
        timer?.invalidate()
        timer = nil
        stopTap()
        if Self.capsLock != capsWasOn { Self.capsLock = capsWasOn }
        if let activity { ProcessInfo.processInfo.endActivity(activity) }
        activity = nil
        phase = .ready
    }

    func openAccessSettings() {
        NSWorkspace.shared.open(URL(string:
            "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility")!)
    }

    private func waitForAccess() {
        phase = .needsAccess
        every(1) { [weak self] in
            guard let self, AXIsProcessTrusted() else { return }
            self.timer?.invalidate()
            self.timer = nil
            self.phase = .ready
        }
    }

    private func every(_ seconds: TimeInterval, _ block: @escaping () -> Void) {
        timer?.invalidate()
        let t = Timer(timeInterval: seconds, repeats: true) { _ in block() }
        RunLoop.main.add(t, forMode: .common)
        timer = t
    }

    // MARK: Перехват

    private func startTap() -> Bool {
        let callback: CGEventTapCallBack = { _, type, event, refcon in
            let me = Unmanaged<KeyboardLock>.fromOpaque(refcon!).takeUnretainedValue()
            if type == .tapDisabledByTimeout || type == .tapDisabledByUserInput {
                me.tapWasDisabled()
                return Unmanaged.passUnretained(event)
            }
            return KeyboardLock.swallows(type, event) ? nil : Unmanaged.passUnretained(event)
        }
        guard let port = CGEvent.tapCreate(
            tap: .cghidEventTap, place: .headInsertEventTap, options: .defaultTap,
            eventsOfInterest: Self.mask, callback: callback,
            userInfo: Unmanaged.passUnretained(self).toOpaque())
        else { return false }
        let src = CFMachPortCreateRunLoopSource(nil, port, 0)
        CFRunLoopAddSource(CFRunLoopGetMain(), src, .commonModes)
        CGEvent.tapEnable(tap: port, enable: true)
        tap = port
        source = src
        return true
    }

    private func stopTap() {
        if let tap {
            CGEvent.tapEnable(tap: tap, enable: false)
            CFMachPortInvalidate(tap)
        }
        if let source { CFRunLoopRemoveSource(CFRunLoopGetMain(), source, .commonModes) }
        tap = nil
        source = nil
    }

    private func tapWasDisabled() {
        if AXIsProcessTrusted(), let tap {
            CGEvent.tapEnable(tap: tap, enable: true)
        } else {
            DispatchQueue.main.async { self.unlock() }
        }
    }

    /// На экране блокировки клавиатура должна работать, иначе не ввести пароль.
    private func observeScreenLock() {
        guard !observing else { return }
        observing = true
        let ws = NSWorkspace.shared.notificationCenter
        for name in [NSWorkspace.willSleepNotification, NSWorkspace.screensDidSleepNotification,
                     NSWorkspace.sessionDidResignActiveNotification] {
            ws.addObserver(forName: name, object: nil, queue: .main) { [weak self] _ in self?.unlock() }
        }
        DistributedNotificationCenter.default().addObserver(
            forName: .init("com.apple.screenIsLocked"), object: nil, queue: .main) { [weak self] _ in self?.unlock() }
    }

    // MARK: Caps Lock

    /// Caps Lock переключается ниже перехвата, поэтому после протирки возвращаем как было.
    private static var capsLock: Bool {
        get { withHID { c in var on = false; IOHIDGetModifierLockState(c, Int32(kIOHIDCapsLockState), &on); return on } ?? false }
        set { _ = withHID { c in IOHIDSetModifierLockState(c, Int32(kIOHIDCapsLockState), newValue) } }
    }

    private static func withHID<T>(_ body: (io_connect_t) -> T) -> T? {
        let service = IOServiceGetMatchingService(kIOMainPortDefault, IOServiceMatching(kIOHIDSystemClass))
        guard service != 0 else { return nil }
        defer { IOObjectRelease(service) }
        var connect: io_connect_t = 0
        guard IOServiceOpen(service, mach_task_self_, UInt32(kIOHIDParamConnectType), &connect) == KERN_SUCCESS
        else { return nil }
        defer { IOServiceClose(connect) }
        return body(connect)
    }
}
