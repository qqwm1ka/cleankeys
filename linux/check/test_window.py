"""Проверка окна с подставным помощником и снимки всех состояний. Снимки кладёт в папку из переменной SNAPSHOT."""

import os
import pathlib
import sys
import tempfile
import unittest

LINUX = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LINUX))
import cairo  # noqa: E402
import cleankeys as app  # noqa: E402
from gi.repository import GLib, Gtk  # noqa: E402


def wait(condition, seconds=5):
    """Крутит главный цикл, пока условие не выполнится."""
    expired = []
    timer = GLib.timeout_add(int(seconds * 1000), lambda: expired.append(True) or True)
    ticker = GLib.timeout_add(10, lambda: True)
    while not condition() and not expired:
        Gtk.main_iteration()
    GLib.source_remove(timer)
    GLib.source_remove(ticker)
    return condition()


def pause(seconds):
    wait(lambda: False, seconds)


def fake(script):
    return app.KeyboardLock([sys.executable, "-c", script])


class Lock(unittest.TestCase):
    def test_lock_and_unlock(self):
        lock = fake("import sys; print('skipped Combo', flush=True); print('locked', flush=True); sys.stdin.read()")
        lock.lock()
        self.assertEqual(lock.phase, app.STARTING)
        self.assertTrue(wait(lambda: lock.phase == app.LOCKED))
        self.assertEqual(lock.skipped, ["Combo"])
        self.assertTrue(wait(lambda: lock.remaining < app.AUTO_UNLOCK_SECONDS))
        lock.unlock()
        self.assertTrue(wait(lambda: lock.phase == app.READY))
        lock.lock()
        self.assertTrue(wait(lambda: lock.phase == app.LOCKED))
        lock.unlock()
        self.assertTrue(wait(lambda: lock.phase == app.READY))

    def test_helper_finished_by_itself(self):
        lock = fake("print('locked', flush=True)")
        lock.lock()
        self.assertTrue(wait(lambda: lock.phase == app.READY))

    def test_access_denied(self):
        lock = fake("raise SystemExit(126)")
        lock.lock()
        self.assertTrue(wait(lambda: lock.phase == app.DENIED))

    def test_no_pkexec(self):
        lock = app.KeyboardLock(["/nonexistent/pkexec"])
        lock.lock()
        self.assertEqual(lock.phase, app.DENIED)

    def test_no_keyboards(self):
        lock = fake("print('empty')")
        lock.lock()
        self.assertTrue(wait(lambda: lock.phase == app.EMPTY and not lock._process))


class LanguageChoice(unittest.TestCase):
    def test_saved_and_loaded(self):
        with tempfile.TemporaryDirectory() as folder:
            original = app.Language.path
            app.Language.path = os.path.join(folder, "deep", "language")
            try:
                self.assertIn(app.Language.load(), app.STRINGS)
                for code in app.STRINGS:
                    app.Language.save(code)
                    self.assertEqual(app.Language.load(), code)
            finally:
                app.Language.path = original

    def test_same_keys_in_both_languages(self):
        self.assertEqual(app.STRINGS["en"].keys(), app.STRINGS["ru"].keys())


class Snapshots(unittest.TestCase):
    def test_all_states(self):
        folder = pathlib.Path(os.environ.get("SNAPSHOT") or tempfile.mkdtemp())
        folder.mkdir(parents=True, exist_ok=True)
        app.use_styles()
        settings = Gtk.Settings.get_default()
        # Встроенная тема. Если темы системы нет на диске, GTK молча берёт светлую, и тёмную не проверить.
        settings.set_property("gtk-theme-name", "Adwaita")
        settings.set_property("gtk-font-name", "Ubuntu 11")
        phases = [app.READY, app.DENIED, app.LOCKED]
        for language in app.STRINGS:
            sheet = None
            for row, dark in enumerate((False, True)):
                settings.set_property("gtk-application-prefer-dark-theme", dark)
                for column, phase in enumerate(phases):
                    window = Gtk.OffscreenWindow()
                    view = app.View()
                    view.show_state(phase, app.AUTO_UNLOCK_SECONDS, [], language)
                    window.add(view)
                    window.show_all()
                    pause(0.3)
                    size = view.get_allocated_width(), view.get_allocated_height()
                    self.assertEqual(size, (340, 420), f"{language} {phase}: текст не поместился")
                    text = view.get_style_context().get_color(Gtk.StateFlags.NORMAL)
                    self.assertEqual(text.green > 0.5, dark, "цвет текста не подходит к теме")
                    if not sheet:
                        scale = window.get_scale_factor()
                        sheet = cairo.ImageSurface(cairo.FORMAT_RGB24, 340 * len(phases) * scale, 840 * scale)
                        sheet.set_device_scale(scale, scale)
                        painter = cairo.Context(sheet)
                    painter.set_source_surface(window.get_surface(), column * 340, row * 420)
                    painter.paint()
                    window.destroy()
            sheet.write_to_png(str(folder / f"linux-{language}.png"))


if __name__ == "__main__":
    unittest.main()
