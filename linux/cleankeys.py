#!/usr/bin/python3
"""CleanKeys: отключает клавиатуру, пока её протирают. Окно для Linux."""

import math
import os
import sys

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gio, GLib, GObject, Gtk  # noqa: E402

APP_ID = "dev.qqwm1ka.cleankeys"
REPOSITORY = "https://github.com/qqwm1ka/cleankeys"
HELPER = os.path.join(os.path.dirname(os.path.realpath(__file__)), "helper.py")
AUTO_UNLOCK_SECONDS = 300
HOLD_SECONDS = 1.0
HOLD_TOLERANCE = 60

READY, STARTING, DENIED, EMPTY, LOCKED = "ready", "starting", "denied", "empty", "locked"

STRINGS = {
    "en": {
        "other": "Русский",
        "lock": "Turn the keyboard off",
        "unlock": "Turn the keyboard on",
        "countdown": "Back on automatically in {}",
        "skipped": "Still on: {}",
        READY: ("Keyboard is on", "Click the button and the keys\nwill stop responding"),
        STARTING: ("One moment", "Turning the keys off"),
        DENIED: ("Access needed", "Linux didn't let the keys be turned off.\nClick the button and confirm the request"),
        EMPTY: ("No keyboard found", "Connect a keyboard and try again"),
        LOCKED: ("Ready to wipe", "The keys are off. To turn them back on,\nhold the button with the mouse for a second"),
    },
    "ru": {
        "other": "English",
        "lock": "Отключить клавиатуру",
        "unlock": "Включить клавиатуру",
        "countdown": "Включатся сами через {}",
        "skipped": "Осталось включено: {}",
        READY: ("Клавиатура работает", "Нажми на кнопку, и клавиши\nперестанут реагировать"),
        STARTING: ("Секунду", "Отключаю клавиши"),
        DENIED: ("Нужен доступ", "Linux не дал отключить клавиши.\nНажми на кнопку и подтверди запрос"),
        EMPTY: ("Клавиатура не нашлась", "Подключи клавиатуру и попробуй ещё раз"),
        LOCKED: ("Можно протирать", "Клавиши отключены. Чтобы включить их,\nзажми кнопку мышью на секунду"),
    },
}

CSS = b"""
.ck-title { font-size: 22px; font-weight: 600; }
.ck-detail { font-size: 13px; opacity: 0.72; }
.ck-small { font-size: 12px; opacity: 0.72; }
.ck-link { font-size: 12px; opacity: 0.72; font-weight: normal; padding: 5px 10px; min-height: 18px; }
.ck-link:hover { opacity: 1; }
"""


class Language:
    """Выбранный пользователем язык, а до выбора язык системы."""

    path = os.path.join(GLib.get_user_config_dir(), "cleankeys", "language")

    @classmethod
    def load(cls):
        try:
            with open(cls.path, encoding="utf-8") as file:
                saved = file.read().strip()
        except OSError:
            saved = ""
        if saved in STRINGS:
            return saved
        return "ru" if GLib.get_language_names()[0].startswith("ru") else "en"

    @classmethod
    def save(cls, code):
        try:
            os.makedirs(os.path.dirname(cls.path), exist_ok=True)
            with open(cls.path, "w", encoding="utf-8") as file:
                file.write(code + "\n")
        except OSError as error:
            print(f"cleankeys: {error}", file=sys.stderr)


class KeyboardLock(GObject.Object):
    """Держит запущенным помощника с правами root: пока он работает, клавиши отключены."""

    __gsignals__ = {"changed": (GObject.SignalFlags.RUN_FIRST, None, ())}

    def __init__(self, command=("pkexec", "--disable-internal-agent", HELPER)):
        super().__init__()
        self.phase = READY
        self.remaining = AUTO_UNLOCK_SECONDS
        self.skipped = []
        self._command = list(command)
        self._process = None
        self._stopping = False
        self._timer = 0
        self._started = 0

    def lock(self):
        if self._process:
            return
        self.skipped = []
        self._stopping = False
        flags = Gio.SubprocessFlags.STDIN_PIPE | Gio.SubprocessFlags.STDOUT_PIPE
        try:
            self._process = Gio.Subprocess.new(self._command, flags)
        except GLib.Error as error:
            print(f"cleankeys: {error.message}", file=sys.stderr)
            self._set(DENIED)
            return
        self._set(STARTING)
        self._read(Gio.DataInputStream.new(self._process.get_stdout_pipe()))

    def unlock(self):
        """Закрытый ввод говорит помощнику закончить. Состояние меняется, когда он вышел."""
        if self._process and not self._stopping:
            self._stopping = True
            self._process.get_stdin_pipe().close(None)

    def _read(self, output):
        output.read_line_async(GLib.PRIORITY_DEFAULT, None, self._on_line)

    def _on_line(self, output, result):
        try:
            line, _ = output.read_line_finish_utf8(result)
        except GLib.Error:
            line = None
        if line is None:
            self._on_exit()
            return
        if line.startswith("skipped "):
            self.skipped.append(line[len("skipped "):])
        elif line == "locked":
            self._started = GLib.get_monotonic_time()
            self.remaining = AUTO_UNLOCK_SECONDS
            self._timer = GLib.timeout_add(250, self._tick)
            self._set(LOCKED)
        elif line == "empty":
            self._set(EMPTY)
        self._read(output)

    def _on_exit(self):
        self._process = None
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0
        if self.phase == STARTING and not self._stopping:
            self._set(DENIED)
        elif self.phase != EMPTY:
            self._set(READY)

    def _tick(self):
        passed = (GLib.get_monotonic_time() - self._started) // 1_000_000
        remaining = max(0, AUTO_UNLOCK_SECONDS - passed)
        if remaining != self.remaining:
            self.remaining = remaining
            self.emit("changed")
        return True

    def _set(self, phase):
        self.phase = phase
        self.emit("changed")


class LockButton(Gtk.Button):
    """Отключает клавиши одним кликом, включает удержанием: тряпка на тачпаде не снимет блокировку случайно."""

    SIZE = 162  # Круг 144 и по 9 с каждой стороны под кольцо удержания.

    def __init__(self):
        super().__init__(halign=Gtk.Align.CENTER)
        self.set_size_request(self.SIZE, self.SIZE)
        self.locked = False
        self.on_hold = lambda: None
        self._hold_started = 0
        self._tick = 0
        self._gesture = Gtk.GestureDrag(widget=self, button=Gdk.BUTTON_PRIMARY)
        self._gesture.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        self._gesture.connect("drag-begin", self._on_press)
        self._gesture.connect("drag-update", self._on_move)
        self._gesture.connect("drag-end", lambda *_: self._cancel())
        self._gesture.connect("cancel", lambda *_: self._cancel())

    def _on_press(self, gesture, _x, _y):
        if not self.locked:
            gesture.set_state(Gtk.EventSequenceState.DENIED)  # Обычный клик, им займётся сама кнопка.
            return
        gesture.set_state(Gtk.EventSequenceState.CLAIMED)
        self._hold_started = GLib.get_monotonic_time()
        self._tick = self.add_tick_callback(self._on_frame)

    def _on_move(self, _gesture, dx, dy):
        if math.hypot(dx, dy) > HOLD_TOLERANCE:
            self._cancel()

    def _on_frame(self, *_):
        if self._progress() < 1:
            self.queue_draw()
            return True
        self._tick = 0
        self.queue_draw()
        self.on_hold()
        return False

    def _cancel(self):
        if self._tick:
            self.remove_tick_callback(self._tick)
            self._tick = 0
            self.queue_draw()

    def _progress(self):
        return (GLib.get_monotonic_time() - self._hold_started) / 1e6 / HOLD_SECONDS

    def do_draw(self, cr):
        state = self.get_state_flags()
        text = self.get_style_context().get_color(state)
        dark = text.red + text.green + text.blue > 1.5
        ring = (0.17, 0.70, 0.74) if dark else (0.05, 0.50, 0.56)
        cr.translate(self.get_allocated_width() / 2, self.get_allocated_height() / 2)

        if self.locked:
            cr.set_source_rgb(0.05, 0.50, 0.56)
        else:
            pressed, hover = state & Gtk.StateFlags.ACTIVE, state & Gtk.StateFlags.PRELIGHT
            cr.set_source_rgba(text.red, text.green, text.blue, 0.18 if pressed else 0.12 if hover else 0.08)
        cr.arc(0, 0, 72, 0, 2 * math.pi)
        cr.fill()

        cr.set_source_rgb(*ring)
        if self._tick:
            cr.set_line_width(5)
            cr.set_line_cap(1)  # Скруглённые концы.
            cr.arc(0, 0, 78, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(self._progress(), 1))
            cr.stroke()
        elif self.has_visible_focus():
            cr.set_line_width(3)
            cr.arc(0, 0, 78, 0, 2 * math.pi)
            cr.stroke()

        if self.locked:
            cr.set_source_rgb(1, 1, 1)
            self._draw_padlock(cr)
        else:
            cr.set_source_rgb(text.red, text.green, text.blue)
            self._draw_keyboard(cr)
        return True

    @staticmethod
    def _rounded(cr, x, y, width, height, radius):
        cr.new_sub_path()
        for corner_x, corner_y, turn in ((x + width - radius, y + radius, -1), (x + width - radius, y + height - radius, 0),
                                         (x + radius, y + height - radius, 1), (x + radius, y + radius, 2)):
            cr.arc(corner_x, corner_y, radius, turn * math.pi / 2, (turn + 1) * math.pi / 2)
        cr.close_path()

    def _draw_keyboard(self, cr):
        self._rounded(cr, -28.5, -17.5, 57, 35, 5)
        cr.set_line_width(4)
        cr.stroke()
        for y in (-10.2, -2.2):
            for column in range(6):
                self._rounded(cr, -22.2 + 8 * column, y, 4.4, 4.4, 1)
        self._rounded(cr, -22.2, 5.8, 4.4, 4.4, 1)
        self._rounded(cr, -14.2, 5.8, 28.4, 4.4, 1)
        self._rounded(cr, 17.8, 5.8, 4.4, 4.4, 1)
        cr.fill()

    def _draw_padlock(self, cr):
        cr.set_line_width(4.5)
        cr.move_to(-10, -4)
        cr.line_to(-10, -12)
        cr.arc(0, -12, 10, math.pi, 2 * math.pi)
        cr.line_to(10, -4)
        cr.stroke()
        self._rounded(cr, -16.5, -5, 33, 29, 4.5)
        cr.fill()


class View(Gtk.Box):
    """Содержимое окна. Ничего не знает о блокировке, только показывает переданное состояние."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.set_size_request(340, 420)
        self.button = LockButton()
        self.button.set_margin_top(40)
        self.title = self._label("ck-title", 19)
        self.detail = self._label("ck-detail", 8)
        self.detail.set_size_request(-1, 54)
        self.footer = self._label("ck-small", 14)
        self.language = self._link("")
        self.github = self._link("GitHub")
        self.github.set_tooltip_text(REPOSITORY.partition("://")[2])
        self.links = Gtk.Box(halign=Gtk.Align.CENTER, margin_bottom=8)
        self.links.add(self.language)
        self.links.add(self.github)
        for child in (self.button, self.title, self.detail, self.footer):
            self.pack_start(child, False, False, 0)
        self.pack_end(self.links, False, False, 0)

    @staticmethod
    def _label(style, margin):
        label = Gtk.Label(justify=Gtk.Justification.CENTER, yalign=0, margin_top=margin, wrap=True, max_width_chars=44)
        label.set_margin_start(16)
        label.set_margin_end(16)
        label.get_style_context().add_class(style)
        return label

    @staticmethod
    def _link(text):
        button = Gtk.Button(label=text, relief=Gtk.ReliefStyle.NONE)
        button.get_style_context().add_class("ck-link")
        return button

    def show_state(self, phase, remaining, skipped, language):
        strings = STRINGS[language]
        locked = phase == LOCKED
        title, detail = strings[phase]
        if locked and skipped:
            detail += "\n" + strings["skipped"].format(", ".join(skipped))
        self.button.locked = locked
        self.button.set_sensitive(phase != STARTING)
        self.button.get_accessible().set_name(strings["unlock" if locked else "lock"])
        self.button.queue_draw()
        self.title.set_text(title)
        self.detail.set_text(detail)
        self.footer.set_text(strings["countdown"].format(f"{remaining // 60}:{remaining % 60:02}") if locked else "")
        self.language.set_label(strings["other"])
        # Во время протирки ссылок нет: случайное касание тачпада открыло бы браузер.
        self.links.set_opacity(0 if locked else 1)
        self.links.set_sensitive(not locked)


class Window(Gtk.ApplicationWindow):
    def __init__(self, app, lock):
        super().__init__(application=app, title="CleanKeys", resizable=False, icon_name=APP_ID,
                         window_position=Gtk.WindowPosition.CENTER)
        self.set_titlebar(Gtk.HeaderBar(title="CleanKeys", show_close_button=True))
        self._lock = lock
        self._language = Language.load()
        self._inhibitor = 0
        self.view = View()
        self.view.button.connect("clicked", self._on_click)
        self.view.button.on_hold = lock.unlock
        self.view.language.connect("clicked", self._on_language)
        self.view.github.connect("clicked", lambda _: Gtk.show_uri_on_window(self, REPOSITORY, Gdk.CURRENT_TIME))
        self.add(self.view)
        lock.connect("changed", lambda _: self._update())
        self._update()

    def _on_click(self, _button):
        # При блокировке мышь сюда не доходит, её забирает удержание. Остаётся экранный диктор.
        if self._lock.phase == LOCKED:
            self._lock.unlock()
        else:
            self._lock.lock()

    def _on_language(self, _button):
        self._language = "en" if self._language == "ru" else "ru"
        Language.save(self._language)
        self._update()

    def _update(self):
        lock = self._lock
        locked = lock.phase == LOCKED
        self.view.show_state(lock.phase, lock.remaining, lock.skipped, self._language)
        self.set_keep_above(locked)
        app = self.get_application()
        if locked and not self._inhibitor:
            self._inhibitor = app.inhibit(self, Gtk.ApplicationInhibitFlags.IDLE, "Keyboard cleaning")
        elif not locked and self._inhibitor:
            app.uninhibit(self._inhibitor)
            self._inhibitor = 0


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)
        self._lock = KeyboardLock()
        self._window = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        use_styles()
        follow_dark_mode()
        self._unlock_when_screen_locks()

    def do_activate(self):
        if not self._window:
            self._window = Window(self, self._lock)
            self._window.show_all()
        self._window.present()

    def do_shutdown(self):
        self._lock.unlock()
        Gtk.Application.do_shutdown(self)

    def _unlock_when_screen_locks(self):
        """На экране блокировки клавиатура должна работать, иначе не ввести пароль."""
        login = "org.freedesktop.login1"
        subscriptions = [
            (Gio.BusType.SYSTEM, login, login + ".Manager", "PrepareForSleep", lambda _: True),
            (Gio.BusType.SYSTEM, login, login + ".Session", "Lock", lambda _: True),
            (Gio.BusType.SYSTEM, login, "org.freedesktop.DBus.Properties", "PropertiesChanged",
             lambda values: values[1].get("LockedHint")),
        ]
        for desktop in ("gnome", "freedesktop", "cinnamon", "mate", "xfce"):
            name = f"org.{desktop}.ScreenSaver"
            subscriptions.append((Gio.BusType.SESSION, None, name, "ActiveChanged", lambda values: values[0]))
        for bus_type, sender, interface, signal, matters in subscriptions:
            try:
                bus = Gio.bus_get_sync(bus_type, None)
            except GLib.Error:
                continue
            bus.signal_subscribe(
                sender, interface, signal, None, None, Gio.DBusSignalFlags.NONE,
                lambda *args, matters=matters: matters(args[5].unpack()) and self._lock.unlock())


def use_styles():
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


def follow_dark_mode():
    """GTK 3 сам не смотрит на общую настройку тёмной темы GNOME."""
    source = Gio.SettingsSchemaSource.get_default()
    schema = source and source.lookup("org.gnome.desktop.interface", True)
    if not schema or not schema.has_key("color-scheme"):
        return
    settings = Gio.Settings.new("org.gnome.desktop.interface")

    def apply(*_):
        dark = settings.get_string("color-scheme") == "prefer-dark"
        Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", dark)

    settings.connect("changed::color-scheme", apply)
    follow_dark_mode.settings = settings  # Иначе подписка исчезнет вместе с объектом.
    apply()


def main():
    GLib.set_prgname(APP_ID)
    GLib.set_application_name("CleanKeys")
    return App().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
