using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows.Threading;
using Microsoft.Win32;

namespace CleanKeys
{
    public enum Phase
    {
        Ready,
        Failed,
        Locked,
    }

    /// <summary>Блокировка клавиатуры с автоматическим включением. Мышь и тачпад не трогает.</summary>
    public sealed class KeyboardLock : INotifyPropertyChanged, IDisposable
    {
        public const int AutoUnlockSeconds = 300;

        private readonly DispatcherTimer _timer;
        private readonly Stopwatch _elapsed = new Stopwatch();
        private KeyboardHook? _hook;
        private Phase _phase;
        private int _remaining = AutoUnlockSeconds;

        public KeyboardLock()
        {
            _timer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(250) };
            _timer.Tick += (_, __) => Tick();
            SystemEvents.SessionSwitch += OnSessionSwitch;
            SystemEvents.PowerModeChanged += OnPowerModeChanged;
        }

        public event PropertyChangedEventHandler? PropertyChanged;

        public Phase Phase
        {
            get => _phase;
            private set
            {
                if (_phase == value) return;
                _phase = value;
                PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(nameof(Phase)));
            }
        }

        public int Remaining
        {
            get => _remaining;
            private set
            {
                if (_remaining == value) return;
                _remaining = value;
                PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(nameof(Remaining)));
            }
        }

        public void Lock()
        {
            if (Phase == Phase.Locked) return;
            _hook = KeyboardHook.TryStart(TimeSpan.FromSeconds(AutoUnlockSeconds));
            if (_hook == null)
            {
                Phase = Phase.Failed;
                return;
            }
            KeepScreenOn(true);
            Remaining = AutoUnlockSeconds;
            _elapsed.Restart();
            _timer.Start();
            Phase = Phase.Locked;
        }

        public void Unlock()
        {
            if (Phase != Phase.Locked) return;
            _timer.Stop();
            _hook?.Dispose();
            _hook = null;
            KeepScreenOn(false);
            Phase = Phase.Ready;
        }

        public void Dispose()
        {
            SystemEvents.SessionSwitch -= OnSessionSwitch;
            SystemEvents.PowerModeChanged -= OnPowerModeChanged;
            Unlock();
        }

        private void Tick()
        {
            Remaining = Math.Max(0, AutoUnlockSeconds - (int)_elapsed.Elapsed.TotalSeconds);
            if (Remaining == 0) Unlock();
        }

        // На экране входа клавиатура должна работать, иначе не ввести пароль.
        private void OnSessionSwitch(object sender, SessionSwitchEventArgs e) => UnlockFromAnyThread();

        private void OnPowerModeChanged(object sender, PowerModeChangedEventArgs e)
        {
            if (e.Mode != PowerModes.StatusChange) UnlockFromAnyThread();
        }

        private void UnlockFromAnyThread() => _timer.Dispatcher.BeginInvoke(new Action(Unlock));

        private static void KeepScreenOn(bool on)
        {
            const uint continuous = 0x80000000, systemRequired = 0x1, displayRequired = 0x2;
            SetThreadExecutionState(on ? continuous | systemRequired | displayRequired : continuous);
        }

        [DllImport("kernel32.dll")]
        private static extern uint SetThreadExecutionState(uint flags);
    }
}
