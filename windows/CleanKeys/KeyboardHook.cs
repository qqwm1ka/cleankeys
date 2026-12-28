using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;

namespace CleanKeys
{
    /// <summary>
    /// Низкоуровневый перехват клавиатуры. Живёт в отдельном потоке: если окно чем-то занято,
    /// Windows всё равно быстро получает ответ и не снимает перехват за медлительность.
    /// Содержимое нажатий никуда не передаётся и не сохраняется.
    /// </summary>
    internal sealed class KeyboardHook : IDisposable
    {
        private readonly TimeSpan _limit;
        private readonly Stopwatch _elapsed = Stopwatch.StartNew();
        private readonly ManualResetEventSlim _started = new ManualResetEventSlim();
        private readonly Thread _thread;
        private readonly HookProc _callback;
        private KeyFilter _filter = new KeyFilter(Array.Empty<uint>());
        private uint _threadId;
        private IntPtr _hook;

        private KeyboardHook(TimeSpan limit)
        {
            _limit = limit;
            _callback = OnKey; // Ссылка в поле, чтобы сборщик мусора не убрал делегат, пока он нужен системе.
            _thread = new Thread(Run) { IsBackground = true, Name = "Keyboard hook", Priority = ThreadPriority.Highest };
        }

        /// <summary>Возвращает null, если Windows не дала поставить перехват.</summary>
        public static KeyboardHook? TryStart(TimeSpan limit)
        {
            var hook = new KeyboardHook(limit);
            hook._thread.Start();
            hook._started.Wait();
            if (hook._hook != IntPtr.Zero) return hook;
            hook.Dispose();
            return null;
        }

        public void Dispose()
        {
            if (_thread.IsAlive) PostThreadMessage(_threadId, WM_QUIT, IntPtr.Zero, IntPtr.Zero);
            _thread.Join();
            _started.Dispose();
        }

        private void Run()
        {
            _threadId = GetCurrentThreadId();
            PeekMessage(out _, IntPtr.Zero, 0, 0, 0); // Создаёт очередь сообщений, без неё WM_QUIT потеряется.
            _filter = new KeyFilter(HeldKeys());
            _hook = SetWindowsHookEx(WH_KEYBOARD_LL, _callback, GetModuleHandle(null), 0);
            bool active = _hook != IntPtr.Zero;
            _started.Set();
            if (!active) return;

            while (GetMessage(out _, IntPtr.Zero, 0, 0) > 0) { }
            UnhookWindowsHookEx(_hook);
        }

        private IntPtr OnKey(int code, IntPtr message, ref KeyInfo info)
        {
            // Страховка: даже если окно зависло, после срока клавиши снова работают.
            if (code < 0 || _elapsed.Elapsed > _limit) return CallNextHookEx(IntPtr.Zero, code, message, ref info);
            bool isUp = (info.Flags & LLKHF_UP) != 0;
            return _filter.Swallows(info.Key, isUp)
                ? new IntPtr(1)
                : CallNextHookEx(IntPtr.Zero, code, message, ref info);
        }

        private static List<uint> HeldKeys()
        {
            var held = new List<uint>();
            for (int key = FirstKeyboardKey; key < 0xFF; key++)
                if ((GetAsyncKeyState(key) & 0x8000) != 0) held.Add((uint)key);
            return held;
        }

        private const int WH_KEYBOARD_LL = 13;
        private const uint WM_QUIT = 0x0012;
        private const uint LLKHF_UP = 0x80;
        private const int FirstKeyboardKey = 0x08; // Коды меньше заняты кнопками мыши.

        [StructLayout(LayoutKind.Sequential)]
        private struct KeyInfo
        {
            public uint Key;
            public uint ScanCode;
            public uint Flags;
            public uint Time;
            public UIntPtr ExtraInfo;
        }

        [StructLayout(LayoutKind.Sequential)]
        private struct Message
        {
            public IntPtr Window;
            public uint Id;
            public UIntPtr WParam;
            public IntPtr LParam;
            public uint Time;
            public int X;
            public int Y;
            public uint Private;
        }

        private delegate IntPtr HookProc(int code, IntPtr message, ref KeyInfo info);

        [DllImport("user32.dll", SetLastError = true)]
        private static extern IntPtr SetWindowsHookEx(int kind, HookProc callback, IntPtr module, uint threadId);

        [DllImport("user32.dll")]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool UnhookWindowsHookEx(IntPtr hook);

        [DllImport("user32.dll")]
        private static extern IntPtr CallNextHookEx(IntPtr hook, int code, IntPtr message, ref KeyInfo info);

        [DllImport("user32.dll", EntryPoint = "GetMessageW")]
        private static extern int GetMessage(out Message message, IntPtr window, uint min, uint max);

        [DllImport("user32.dll", EntryPoint = "PeekMessageW")]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool PeekMessage(out Message message, IntPtr window, uint min, uint max, uint remove);

        [DllImport("user32.dll", EntryPoint = "PostThreadMessageW")]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool PostThreadMessage(uint threadId, uint message, IntPtr wParam, IntPtr lParam);

        [DllImport("user32.dll")]
        private static extern short GetAsyncKeyState(int key);

        [DllImport("kernel32.dll")]
        private static extern uint GetCurrentThreadId();

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, EntryPoint = "GetModuleHandleW")]
        private static extern IntPtr GetModuleHandle(string? name);
    }
}
