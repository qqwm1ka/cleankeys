<div align="center">

<img src="assets/icon.svg" width="112" alt="Значок CleanKeys">

# CleanKeys

**Отключает клавиатуру, пока ты её протираешь.**
Работает на macOS, Windows и Linux.

[![release](https://img.shields.io/github/v/release/qqwm1ka/cleankeys?color=0d808f)](https://github.com/qqwm1ka/cleankeys/releases/latest)
[![build](https://img.shields.io/github/actions/workflow/status/qqwm1ka/cleankeys/build.yml?branch=main&label=build)](https://github.com/qqwm1ka/cleankeys/actions/workflows/build.yml)
[![license](https://img.shields.io/github/license/qqwm1ka/cleankeys?color=555)](LICENSE)

[English](README.md) | Русский

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/macos-ru-dark.png">
  <img src="assets/screens/macos-ru-light.png" width="700" alt="Окно CleanKeys: клавиатура работает, затем клавиши отключены и её можно протирать">
</picture>

</div>

Протереть клавиатуру ноутбука обычно значит открыть десяток лишних окон и отправить кому-нибудь набор букв. CleanKeys отключает клавиши одним кликом, и выключать компьютер ради чистки не нужно.

## Скачать

| Система | Файл | Что нужно |
|---|---|---|
| **macOS** | [CleanKeys-macos.dmg](https://github.com/qqwm1ka/cleankeys/releases/latest/download/CleanKeys-macos.dmg) | macOS 14 и новее, Apple Silicon или Intel |
| **Windows** | [CleanKeys.exe](https://github.com/qqwm1ka/cleankeys/releases/latest/download/CleanKeys.exe) | Windows 10 (1903 и новее) или 11, установка не нужна |
| **Debian, Ubuntu, Mint** | [CleanKeys-linux.deb](https://github.com/qqwm1ka/cleankeys/releases/latest/download/CleanKeys-linux.deb) | X11 или Wayland |
| **Fedora** | [CleanKeys-linux.rpm](https://github.com/qqwm1ka/cleankeys/releases/latest/download/CleanKeys-linux.rpm) | X11 или Wayland |
| **Arch** | [CleanKeys-linux.pkg.tar.zst](https://github.com/qqwm1ka/cleankeys/releases/latest/download/CleanKeys-linux.pkg.tar.zst) | X11 или Wayland |

Приложение бесплатное и не подписано платным сертификатом разработчика, поэтому при первом запуске macOS и Windows попросят подтверждение.

<details>
<summary><b>Первый запуск на macOS</b></summary>

1. Открой DMG и перетащи CleanKeys в «Программы».
2. Запусти приложение. macOS скажет, что не может проверить разработчика: закрой это сообщение.
3. Зайди в «Системные настройки», раздел «Конфиденциальность и безопасность», прокрути вниз и нажми **«Всё равно открыть»**.
4. Нажми круглую кнопку в приложении. macOS попросит доступ: включи CleanKeys в разделе **«Универсальный доступ»**. Без него ни одно приложение не может отключить клавиши.

После обновления удали CleanKeys из списка «Универсальный доступ» и добавь заново: macOS выдаёт разрешение конкретной сборке.
</details>

<details>
<summary><b>Первый запуск на Windows</b></summary>

Если SmartScreen покажет синее окно, нажми **«Подробнее»**, затем **«Выполнить в любом случае»**. Права администратора не нужны.
</details>

<details>
<summary><b>Установка на Linux</b></summary>

Выполни команду для своей системы в папке со скачанным файлом:

```bash
sudo apt install ./CleanKeys-linux.deb
```

```bash
sudo dnf install ./CleanKeys-linux.rpm
```

```bash
sudo pacman -U CleanKeys-linux.pkg.tar.zst
```

После этого CleanKeys появится в меню приложений.
</details>

## Как пользоваться

1. Нажми круглую кнопку. Клавиши перестанут реагировать, вместе с громкостью и плеером.
2. Протирай. Мышь и тачпад продолжают работать.
3. Чтобы включить клавиши, зажми кнопку на секунду. Короткий клик не сработает, поэтому тряпка на тачпаде случайно ничего не включит.

Если забудешь, через пять минут клавиши включатся сами. Они включатся и тогда, когда заблокируется экран, компьютер уйдёт в сон или приложение закроется, так что остаться без клавиатуры нельзя.

Приложение на русском и английском. Язык берётся из системы, переключить его можно внизу окна.

Везде выглядит и работает одинаково:

| Windows | Linux |
|---|---|
| <picture>  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/windows-ru-dark.png">  <img src="assets/screens/windows-ru-light.png" width="420" alt="CleanKeys на Windows"></picture> | <picture>  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/linux-ru-dark.png">  <img src="assets/screens/linux-ru-light.png" width="420" alt="CleanKeys на Linux"></picture> |

## Что остаётся включённым

- **Кнопка питания** на всех системах.
- **Windows:** Ctrl+Alt+Del и, возможно, Win+L: их обрабатывает сама Windows. На некоторых ноутбуках яркость тоже идёт мимо системы.
- **Linux:** клавиатуры со встроенным тачпадом, которые система видит как одно устройство. Вместе с клавишами отключился бы и тачпад, поэтому приложение такую не трогает и пишет об этом.

## Приватность и безопасность

CleanKeys не выходит в интернет, не записывает нажатия и не смотрит, что нажато. Он только просит систему отбрасывать события клавиатуры.

| Система | Как отключаются клавиши | Права |
|---|---|---|
| macOS | перехват, который отбрасывает события клавиатуры | «Универсальный доступ» |
| Windows | низкоуровневый перехват клавиатуры в отдельном потоке | обычный пользователь |
| Linux | монопольный захват клавиатур в ядре (`EVIOCGRAB`), поэтому работает и на Wayland | [маленький помощник](linux/helper.py) с правами root через polkit |

На Linux пакет разрешает тому, кто сидит за компьютером, запускать помощника без пароля. Умеет он только одно: отключить клавиатуру не больше чем на пять минут.

## Сборка из исходников

Номер версии лежит в файле [VERSION](VERSION), готовые файлы появляются в папке `dist`.

**macOS**, нужны инструменты командной строки Xcode:

```bash
macos/build.sh --dmg
```

**Windows**, нужен .NET SDK 8 или новее (собирается и на macOS, и на Linux):

```bash
dotnet build windows/CleanKeys -c Release
```

**Linux**, запускается без сборки, пакеты делает [nfpm](https://nfpm.goreleaser.com):

```bash
python3 linux/cleankeys.py
```

```bash
VERSION=$(cat VERSION) nfpm package -f linux/nfpm.yaml -p deb -t dist/CleanKeys-linux.deb
```

| Папка | Что внутри |
|---|---|
| [macos](macos) | Swift и SwiftUI |
| [windows](windows) | C# и WPF, .NET Framework 4.8 |
| [linux](linux) | Python и GTK 3 |

Каждый пуш собирается и проверяется на всех трёх системах. На Windows и Linux проверка нажимает виртуальные клавиши и смотрит, что при отключённой клавиатуре они никуда не доходят.

## Лицензия

[MIT](LICENSE). Нашёл ошибку или есть идея? [Создай issue](https://github.com/qqwm1ka/cleankeys/issues).
