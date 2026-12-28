#!/usr/bin/python3 -I
"""Отключает клавиатуры на уровне ядра, пока открыт стандартный ввод.

Запускается от root через pkexec, поэтому намеренно маленький: только стандартная
библиотека, без аргументов и без настроек. Нажатия не читает и никуда не передаёт.
Клавиши включаются обратно, когда закрыт стандартный ввод, когда программа завершилась
по любой причине или когда прошло LIMIT секунд.

В стандартный вывод пишет строки:
  locked                 клавиатуры отключены
  skipped <название>     клавиатура совмещена с тачпадом или мышью, её не трогаем
  empty                  клавиатур не нашлось
"""

import errno
import fcntl
import glob
import os
import select
import signal
import sys
import time

LIMIT = 300
# Сколько ждать, пока отпустят клавиши. Без этого система не узнала бы, что клавишу отпустили.
RELEASE_WAIT = 2.0

EV_KEY, EV_REL, EV_ABS = 1, 2, 3
REL_X = ABS_X = 0
KEY_MAX = 0x2FF
BTN_LEFT, BTN_JOYSTICK, BTN_GAMEPAD = 0x110, 0x120, 0x130
BTN_TOOL_PEN, BTN_TOOL_FINGER, BTN_TOUCH = 0x140, 0x145, 0x14A
# Питание, сон и пробуждение остаются: у кнопки питания компьютера своё устройство.
POWER_KEYS = {116, 142, 143, 205}
LETTERS = [*range(16, 26), *range(30, 39), *range(44, 51)]
KEYBOARD_KEYS = [k for k in [*range(1, 0x100), *range(0x160, 0x2C0)] if k not in POWER_KEYS]

KEYBOARD, COMBINED, OTHER = "keyboard", "combined", "other"


def _read_request(number, size):
    return 2 << 30 | size << 16 | ord("E") << 8 | number


EVIOCGRAB = 1 << 30 | 4 << 16 | ord("E") << 8 | 0x90


def _query(fd, number, size):
    buffer = bytearray(size)
    fcntl.ioctl(fd, _read_request(number, size), buffer)
    return buffer


def _bits(fd, number, highest):
    return _query(fd, number, highest // 8 + 1)


def has(bits, index):
    return index // 8 < len(bits) and bool(bits[index // 8] >> index % 8 & 1)


def classify(keys, rel, abs_):
    """Что это за устройство, судя по наборам его клавиш и осей."""
    pointer = has(rel, REL_X) and has(keys, BTN_LEFT) or has(abs_, ABS_X) and any(
        has(keys, b) for b in (BTN_LEFT, BTN_TOOL_PEN, BTN_TOOL_FINGER, BTN_TOUCH))
    gamepad = has(keys, BTN_JOYSTICK) or has(keys, BTN_GAMEPAD)
    if pointer or gamepad:
        return COMBINED if all(has(keys, k) for k in LETTERS) else OTHER
    return KEYBOARD if any(has(keys, k) for k in KEYBOARD_KEYS) else OTHER


class Device:
    def __init__(self, path):
        self.fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
        self.opened = time.monotonic()
        self.grabbed = False
        self.settled = False  # Попытка забрать уже была, ждать больше нечего.
        try:
            self.kind = classify(
                _bits(self.fd, 0x20 + EV_KEY, KEY_MAX),
                _bits(self.fd, 0x20 + EV_REL, 0x0F),
                _bits(self.fd, 0x20 + EV_ABS, 0x3F))
            name = _query(self.fd, 0x06, 256).split(b"\0")[0].decode("utf-8", "replace")
            self.name = " ".join(name.split())
        except OSError:
            self.close()
            raise

    def grab(self):
        """Забирает устройство себе. Бросает OSError, если его отключили от компьютера."""
        held = any(_bits(self.fd, 0x18, KEY_MAX))  # Заодно проверяет, что устройство ещё на месте.
        if self.grabbed or held and time.monotonic() - self.opened < RELEASE_WAIT:
            return
        self.settled = True
        try:
            fcntl.ioctl(self.fd, EVIOCGRAB, 1)
            self.grabbed = True
        except OSError as error:
            # Занято программой переназначения клавиш. Её виртуальная клавиатура тоже в списке и отключится.
            if error.errno != errno.EBUSY:
                raise

    def close(self):
        os.close(self.fd)


class Keyboards:
    def __init__(self):
        self.devices = {}

    def update(self):
        """Подхватывает новые устройства и забывает отключённые."""
        for path in glob.glob("/dev/input/event*"):
            if path not in self.devices:
                try:
                    self.devices[path] = Device(path)
                except OSError:
                    continue
        for path, device in list(self.devices.items()):
            if device.kind != KEYBOARD:
                if not os.path.exists(path):
                    self.forget(path)
                continue
            try:
                device.grab()
            except OSError:
                self.forget(path)

    def forget(self, path):
        self.devices.pop(path).close()

    def of(self, kind):
        return [d for d in self.devices.values() if d.kind == kind]


def say(line):
    try:
        os.write(1, (line + "\n").encode())
    except OSError:
        sys.exit(0)


def clock():
    return time.clock_gettime(time.CLOCK_BOOTTIME)  # Идёт и во сне.


def main():
    # Последняя страховка: завершение процесса освобождает клавиатуры в любом случае.
    signal.alarm(LIMIT + 10)
    keyboards = Keyboards()
    deadline = clock() + LIMIT
    announced = False
    while clock() < deadline:
        keyboards.update()
        found = keyboards.of(KEYBOARD)
        if not announced and all(d.settled for d in found):
            announced = True
            for device in keyboards.of(COMBINED):
                say("skipped " + device.name)
            if not found:
                say("empty")
                return
            say("locked")
            deadline = clock() + LIMIT
        if select.select([0], [], [], 1 if announced else 0.05)[0]:
            return  # Окно попросило включить клавиши или закрылось.


if __name__ == "__main__":
    main()
