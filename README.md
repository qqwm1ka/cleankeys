<div align="center">

<img src="assets/icon.svg" width="112" alt="CleanKeys icon">

# CleanKeys

**Turns the keyboard off while you clean it.**
Works on macOS, Windows and Linux.

[![release](https://img.shields.io/github/v/release/qqwm1ka/cleankeys?color=0d808f)](https://github.com/qqwm1ka/cleankeys/releases/latest)
[![build](https://img.shields.io/github/actions/workflow/status/qqwm1ka/cleankeys/build.yml?branch=main&label=build)](https://github.com/qqwm1ka/cleankeys/actions/workflows/build.yml)
[![license](https://img.shields.io/github/license/qqwm1ka/cleankeys?color=555)](LICENSE)

English | [Русский](README.ru.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/macos-en-dark.png">
  <img src="assets/screens/macos-en-light.png" width="700" alt="CleanKeys window: the keyboard is on, then the keys are off and it can be wiped">
</picture>

</div>

Wiping a laptop keyboard usually ends with a dozen open windows and a message full of random letters. CleanKeys switches the keys off with one click, so you can wipe them without shutting the computer down.

## Download

| System | File | Requirements |
|---|---|---|
| **macOS** | [CleanKeys-macos.dmg](https://github.com/qqwm1ka/cleankeys/releases/latest/download/CleanKeys-macos.dmg) | macOS 14 or later, Apple Silicon or Intel |
| **Windows** | [CleanKeys.exe](https://github.com/qqwm1ka/cleankeys/releases/latest/download/CleanKeys.exe) | Windows 10 (1903 or later) or 11, nothing to install |
| **Debian, Ubuntu, Mint** | [CleanKeys-linux.deb](https://github.com/qqwm1ka/cleankeys/releases/latest/download/CleanKeys-linux.deb) | X11 or Wayland |
| **Fedora** | [CleanKeys-linux.rpm](https://github.com/qqwm1ka/cleankeys/releases/latest/download/CleanKeys-linux.rpm) | X11 or Wayland |
| **Arch** | [CleanKeys-linux.pkg.tar.zst](https://github.com/qqwm1ka/cleankeys/releases/latest/download/CleanKeys-linux.pkg.tar.zst) | X11 or Wayland |

The app is free and isn't signed with a paid developer certificate, so macOS and Windows ask for confirmation the first time.

<details>
<summary><b>First launch on macOS</b></summary>

1. Open the DMG and drag CleanKeys to Applications.
2. Open the app. macOS says it can't check the developer: close the message.
3. Go to System Settings, Privacy & Security, scroll down and click **Open Anyway**.
4. Click the round button in the app. macOS asks for access: turn CleanKeys on in the **Accessibility** section. Without it no app can block keys.

After updating to a new version, remove CleanKeys from the Accessibility list and add it again: macOS ties the permission to a specific build.
</details>

<details>
<summary><b>First launch on Windows</b></summary>

If SmartScreen shows a blue window, click **More info**, then **Run anyway**. Administrator rights aren't needed.
</details>

<details>
<summary><b>Installing on Linux</b></summary>

Run the command for your system in the folder with the downloaded file:

```bash
sudo apt install ./CleanKeys-linux.deb
```

```bash
sudo dnf install ./CleanKeys-linux.rpm
```

```bash
sudo pacman -U CleanKeys-linux.pkg.tar.zst
```

CleanKeys then appears in the application menu.
</details>

## How to use it

1. Click the round button. The keys stop responding, including media keys.
2. Wipe the keyboard. The mouse and touchpad keep working.
3. Hold the button for a second to turn the keys back on. A quick click won't do it, so a cloth on the touchpad doesn't unlock anything by accident.

If you forget, the keys come back on their own after five minutes. They also come back if the screen locks, the computer goes to sleep or the app quits, so you can't get stuck without a keyboard.

The app speaks English and Russian. It follows the system language, and you can switch it at the bottom of the window.

It looks and works the same everywhere:

| Windows | Linux |
|---|---|
| <picture>  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/windows-en-dark.png">  <img src="assets/screens/windows-en-light.png" width="420" alt="CleanKeys on Windows"></picture> | <picture>  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/linux-en-dark.png">  <img src="assets/screens/linux-en-light.png" width="420" alt="CleanKeys on Linux"></picture> |

## What stays on

- **Power button**, on every system.
- **Windows:** Ctrl+Alt+Del and possibly Win+L, which Windows handles itself. Brightness keys on some laptops are wired past the system.
- **Linux:** keyboards with a built-in touchpad that show up as a single device. Turning one off would take the touchpad with it, so the app leaves it alone and tells you.

## Privacy and safety

CleanKeys doesn't go online, doesn't record keystrokes and doesn't look at what was pressed. It only tells the system to drop keyboard events.

| System | How the keys are turned off | Rights |
|---|---|---|
| macOS | event tap that drops keyboard events | Accessibility permission |
| Windows | low-level keyboard hook in its own thread | regular user |
| Linux | exclusive grab of keyboard devices in the kernel (`EVIOCGRAB`), so it works on Wayland too | a [small helper](linux/helper.py) runs as root through polkit |

On Linux the package lets the person sitting at the computer start this helper without a password. All it can do is turn the keyboard off for up to five minutes.

## Building from source

The version number lives in [VERSION](VERSION), and finished files go to `dist`.

**macOS**, needs the Xcode command line tools:

```bash
macos/build.sh --dmg
```

**Windows**, needs the .NET SDK 8 or later (it also builds on macOS and Linux):

```bash
dotnet build windows/CleanKeys -c Release
```

**Linux**, runs without building; the packages are made with [nfpm](https://nfpm.goreleaser.com):

```bash
python3 linux/cleankeys.py
```

```bash
VERSION=$(cat VERSION) nfpm package -f linux/nfpm.yaml -p deb -t dist/CleanKeys-linux.deb
```

| Folder | Contents |
|---|---|
| [macos](macos) | Swift and SwiftUI |
| [windows](windows) | C# and WPF, .NET Framework 4.8 |
| [linux](linux) | Python and GTK 3 |

Every push is built and tested on all three systems. On Windows and Linux the tests press virtual keys and check that they don't get through while the keyboard is off.

## License

[MIT](LICENSE). Found a bug or have an idea? [Open an issue](https://github.com/qqwm1ka/cleankeys/issues).
