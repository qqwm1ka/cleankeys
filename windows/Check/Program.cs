using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

namespace CleanKeys.Check
{
    internal static class Program
    {
        private const double Width = 340, Height = 420;
        private static int _failed;

        [STAThread]
        private static int Main(string[] args)
        {
            Console.OutputEncoding = System.Text.Encoding.UTF8;
            CheckFilter();
            CheckRealKeyboard();
            CheckWindow(args.Length > 0 ? args[0] : ".");
            return _failed == 0 ? 0 : 1;
        }

        private static void Check(string what, bool ok)
        {
            Console.WriteLine((ok ? "ok   " : "FAIL ") + what);
            if (!ok) _failed++;
        }

        private static void CheckFilter()
        {
            const uint a = 0x41, shift = 0xA0;
            var filter = new KeyFilter(new[] { shift });
            Check("press swallowed", filter.Swallows(a, isUp: false));
            Check("release swallowed", filter.Swallows(a, isUp: true));
            Check("repeat of a held key swallowed", filter.Swallows(shift, isUp: false));
            Check("first release of a held key passes", !filter.Swallows(shift, isUp: true));
            Check("later release of the same key swallowed", filter.Swallows(shift, isUp: true));
        }

        /// <summary>
        /// Свидетель ставится раньше блокировки, поэтому получает событие, только если блокировка его пропустила.
        /// </summary>
        private static void CheckRealKeyboard()
        {
            using (var witness = new Witness())
            using (var keyboard = new KeyboardLock())
            {
                Check("keys work before locking", witness.Tap() == 2);
                keyboard.Lock();
                Check("locked", keyboard.Phase == Phase.Locked);
                Check("letter blocked", witness.Tap() == 0);
                Check("Windows key blocked", witness.Tap(0x5B) == 0);
                Check("Caps Lock blocked", witness.Tap(0x14) == 0);
                Check("volume key blocked", witness.Tap(0xAE) == 0);
                keyboard.Unlock();
                Check("unlocked", keyboard.Phase == Phase.Ready);
                Check("keys work after unlocking", witness.Tap() == 2);
                keyboard.Lock();
                Check("can be locked again", witness.Tap() == 0);
            }
        }

        private static void CheckWindow(string folder)
        {
            Directory.CreateDirectory(folder);
            var window = new MainWindow();
            var body = (FrameworkElement)window.Content;
            window.Content = null; // Снимаем содержимое без рамки окна.
            body.Resources = window.Resources;
            foreach (UiLanguage language in new[] { UiLanguage.English, UiLanguage.Russian })
            {
                string name = language == UiLanguage.Russian ? "windows-ru.png" : "windows-en.png";
                SaveStates(window, body, language, Path.Combine(folder, name));
                Check("window rendered: " + name, true);
            }
            window.Close();
        }

        private static void SaveStates(MainWindow window, FrameworkElement body, UiLanguage language, string path)
        {
            const double scale = 1.5;
            var phases = new[] { Phase.Ready, Phase.Failed, Phase.Locked };
            var sheet = new DrawingVisual();
            using (DrawingContext context = sheet.RenderOpen())
            {
                for (int row = 0; row < 2; row++)
                for (int column = 0; column < phases.Length; column++)
                {
                    window.Apply(Palette.Themed(dark: row == 1));
                    window.ShowState(phases[column], KeyboardLock.AutoUnlockSeconds, language);
                    context.DrawImage(Render(body, scale), new Rect(column * Width, row * Height, Width, Height));
                }
            }
            var picture = new RenderTargetBitmap(
                (int)(Width * phases.Length * scale), (int)(Height * 2 * scale), 96 * scale, 96 * scale, PixelFormats.Pbgra32);
            picture.Render(sheet);
            var encoder = new PngBitmapEncoder();
            encoder.Frames.Add(BitmapFrame.Create(picture));
            using (FileStream file = File.Create(path)) encoder.Save(file);
        }

        private static BitmapSource Render(FrameworkElement element, double scale)
        {
            element.Measure(new Size(Width, Height));
            element.Arrange(new Rect(0, 0, Width, Height));
            element.UpdateLayout();
            element.Dispatcher.Invoke(() => { }, DispatcherPriority.Loaded);
            var picture = new RenderTargetBitmap((int)(Width * scale), (int)(Height * scale), 96 * scale, 96 * scale, PixelFormats.Pbgra32);
            picture.Render(element);
            return picture;
        }

        private sealed class Witness : IDisposable
        {
            private readonly HookProc _callback;
            private readonly IntPtr _hook;
            private int _seen;

            public Witness()
            {
                _callback = (code, message, info) =>
                {
                    _seen++;
                    return new IntPtr(1); // Дальше тестовые нажатия не пускаем.
                };
                _hook = SetWindowsHookEx(13, _callback, GetModuleHandle(null), 0);
                Check("test hook installed", _hook != IntPtr.Zero);
            }

            /// <summary>Нажимает и отпускает клавишу, возвращает число событий, дошедших до свидетеля.</summary>
            public int Tap(byte key = 0x41)
            {
                _seen = 0;
                keybd_event(key, 0, 0, UIntPtr.Zero);
                keybd_event(key, 0, 2, UIntPtr.Zero);
                Pump(TimeSpan.FromMilliseconds(300));
                return _seen;
            }

            public void Dispose() => UnhookWindowsHookEx(_hook);

            private static void Pump(TimeSpan time)
            {
                var frame = new DispatcherFrame();
                var timer = new DispatcherTimer { Interval = time };
                timer.Tick += (_, __) => { timer.Stop(); frame.Continue = false; };
                timer.Start();
                Dispatcher.PushFrame(frame);
            }

            private delegate IntPtr HookProc(int code, IntPtr message, IntPtr info);

            [DllImport("user32.dll")]
            private static extern IntPtr SetWindowsHookEx(int kind, HookProc callback, IntPtr module, uint threadId);

            [DllImport("user32.dll")]
            private static extern bool UnhookWindowsHookEx(IntPtr hook);

            [DllImport("user32.dll")]
            private static extern void keybd_event(byte key, byte scan, uint flags, UIntPtr extra);

            [DllImport("kernel32.dll", CharSet = CharSet.Unicode, EntryPoint = "GetModuleHandleW")]
            private static extern IntPtr GetModuleHandle(string? name);
        }
    }
}
