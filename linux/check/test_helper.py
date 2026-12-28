"""Проверка помощника. Часть с настоящим отключением нужна от root: она создаёт виртуальную клавиатуру."""

import os
import pathlib
import select
import subprocess
import sys
import time
import unittest
from contextlib import closing

LINUX = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LINUX))
import helper  # noqa: E402


def bits(*indexes):
    result = bytearray(helper.KEY_MAX // 8 + 1)
    for index in indexes:
        result[index // 8] |= 1 << index % 8
    return result


class Classify(unittest.TestCase):
    letters = helper.LETTERS

    def check(self, expected, keys=(), rel=(), abs_=()):
        self.assertEqual(helper.classify(bits(*keys), bits(*rel), bits(*abs_)), expected)

    def test_keyboard(self):
        self.check(helper.KEYBOARD, keys=[*self.letters, 116])

    def test_media_keys(self):
        self.check(helper.KEYBOARD, keys=[113, 114, 115])

    def test_mouse_with_media_keys(self):
        self.check(helper.OTHER, keys=[helper.BTN_LEFT, 114, 115], rel=[helper.REL_X])

    def test_touchpad(self):
        self.check(helper.OTHER, keys=[helper.BTN_LEFT, helper.BTN_TOUCH], abs_=[helper.ABS_X])

    def test_keyboard_with_touchpad(self):
        self.check(helper.COMBINED, keys=[*self.letters, helper.BTN_LEFT], rel=[helper.REL_X])

    def test_gamepad(self):
        self.check(helper.OTHER, keys=[helper.BTN_GAMEPAD], abs_=[helper.ABS_X])

    def test_power_button(self):
        self.check(helper.OTHER, keys=[116, 143])

    def test_lid(self):
        self.check(helper.OTHER)


@unittest.skipUnless(os.geteuid() == 0 and os.path.exists("/dev/uinput"), "нужен root и uinput")
class RealDevices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import evdev
        cls.e = e = evdev.ecodes
        cls.keyboard = evdev.UInput({e.EV_KEY: helper.LETTERS + [e.KEY_LEFTSHIFT]}, name="CleanKeys test keyboard")
        cls.mouse = evdev.UInput({e.EV_KEY: [e.BTN_LEFT], e.EV_REL: [e.REL_X, e.REL_Y]}, name="CleanKeys test mouse")
        time.sleep(1)  # udev создаёт узлы не сразу.
        cls.keyboard_events = evdev.InputDevice(cls.keyboard.device.path)
        cls.mouse_events = evdev.InputDevice(cls.mouse.device.path)

    @classmethod
    def tearDownClass(cls):
        for device in (cls.keyboard_events, cls.mouse_events, cls.keyboard, cls.mouse):
            device.close()

    def setUp(self):
        self.process = subprocess.Popen([LINUX / "helper.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.stop)

    def stop(self):
        self.process.stdin.close()
        self.process.wait(5)
        self.process.stdout.close()

    def seen(self, source, listener, kind, code):
        """Доходит ли нажатие от устройства до остальных программ."""
        source.write(kind, code, 1)
        source.syn()
        if kind == self.e.EV_KEY:
            source.write(kind, code, 0)
            source.syn()
        time.sleep(0.1)
        found = False
        while select.select([listener], [], [], 0)[0]:
            found |= any(event.type == kind for event in listener.read())
        return found

    def types(self):
        return self.seen(self.keyboard, self.keyboard_events, self.e.EV_KEY, self.e.KEY_A)

    def test_keys_off_and_back_on(self):
        self.assertEqual(self.process.stdout.readline(), "locked\n")
        self.assertFalse(self.types())
        self.assertTrue(self.seen(self.mouse, self.mouse_events, self.e.EV_REL, self.e.REL_X))
        self.process.stdin.close()
        self.assertEqual(self.process.wait(5), 0)
        self.assertTrue(self.types())

    def test_keys_back_on_after_crash(self):
        self.assertEqual(self.process.stdout.readline(), "locked\n")
        self.assertFalse(self.types())
        self.process.kill()
        self.process.wait(5)
        self.assertTrue(self.types())

    def test_new_keyboard_is_picked_up(self):
        import evdev
        self.assertEqual(self.process.stdout.readline(), "locked\n")
        with evdev.UInput({self.e.EV_KEY: helper.LETTERS}, name="CleanKeys late keyboard") as late:
            time.sleep(2.5)
            with closing(evdev.InputDevice(late.device.path)) as listener:
                self.assertFalse(self.seen(late, listener, self.e.EV_KEY, self.e.KEY_A))


@unittest.skipUnless(os.geteuid() == 0 and os.path.exists("/dev/uinput"), "нужен root и uinput")
class HeldKey(unittest.TestCase):
    def test_waits_until_the_key_is_released(self):
        import evdev
        e = evdev.ecodes
        with evdev.UInput({e.EV_KEY: helper.LETTERS}, name="CleanKeys held keyboard") as keyboard:
            time.sleep(1)
            with closing(evdev.InputDevice(keyboard.device.path)) as listener:
                keyboard.write(e.EV_KEY, e.KEY_A, 1)
                keyboard.syn()
                process = subprocess.Popen([LINUX / "helper.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
                try:
                    time.sleep(0.7)
                    keyboard.write(e.EV_KEY, e.KEY_A, 0)
                    keyboard.syn()
                    self.assertEqual(process.stdout.readline(), "locked\n")
                    values = []
                    while select.select([listener], [], [], 0)[0]:
                        values += [event.value for event in listener.read() if event.type == e.EV_KEY]
                    self.assertEqual(values, [1, 0])
                finally:
                    process.stdin.close()
                    process.wait(5)
                    process.stdout.close()


if __name__ == "__main__":
    unittest.main()
