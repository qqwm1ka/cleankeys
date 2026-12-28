using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using Microsoft.Win32;

namespace CleanKeys
{
    /// <summary>
    /// Блокировка одним кликом, разблокировка удержанием: тряпка на тачпаде не снимет её случайно.
    /// </summary>
    public partial class MainWindow : Window
    {
        private const double HoldSeconds = 1.0;
        private const double HoldTolerance = 60;

        private readonly KeyboardLock _lock = new KeyboardLock();
        private readonly Stopwatch _hold = new Stopwatch();
        private Point _holdStart;

        private UiLanguage _language = Languages.Current;

        public MainWindow()
        {
            InitializeComponent();
            Apply(Palette.Current());
            ShowState(_lock.Phase, _lock.Remaining, _language);
            _lock.PropertyChanged += (_, __) => ShowState(_lock.Phase, _lock.Remaining, _language);
            SystemEvents.UserPreferenceChanged += OnPreferenceChanged;
        }

        /// <summary>Рисует окно в нужном состоянии. Отдельно от блокировки, чтобы проверка могла снять все виды.</summary>
        public void ShowState(Phase phase, int remaining, UiLanguage language)
        {
            bool locked = phase == Phase.Locked;
            Strings strings = Strings.For(language);
            MainButton.Tag = phase.ToString();
            KeyboardGlyph.Visibility = locked ? Visibility.Collapsed : Visibility.Visible;
            LockGlyph.Visibility = locked ? Visibility.Visible : Visibility.Collapsed;
            AutomationProperties.SetName(MainButton, locked ? strings.UnlockAction : strings.LockAction);
            TitleText.Text = strings.Title(phase);
            DetailText.Text = strings.Detail(phase);
            FooterText.Text = locked ? strings.Countdown(remaining) : "";
            LanguageButton.Content = strings.OtherLanguage;
            // Во время протирки ссылок нет: случайное касание тачпада открыло бы браузер.
            Links.Visibility = locked ? Visibility.Hidden : Visibility.Visible;
            Topmost = locked;
        }

        public void Apply(Palette palette)
        {
            Resources["Background"] = palette.Background;
            Resources["Text"] = palette.Text;
            Resources["SecondaryText"] = palette.SecondaryText;
            Resources["Button"] = palette.Button;
            Resources["ButtonHover"] = palette.ButtonHover;
            Resources["ButtonPressed"] = palette.ButtonPressed;
            Resources["Accent"] = palette.Accent;
            Resources["OnAccent"] = palette.OnAccent;
            Resources["Ring"] = palette.Ring;
            SetTitleBarDark(palette.IsDark);
        }

        protected override void OnSourceInitialized(EventArgs e)
        {
            base.OnSourceInitialized(e);
            Apply(Palette.Current());
        }

        protected override void OnClosed(EventArgs e)
        {
            SystemEvents.UserPreferenceChanged -= OnPreferenceChanged;
            CancelHold();
            _lock.Dispose();
            base.OnClosed(e);
        }

        private void OnPreferenceChanged(object sender, UserPreferenceChangedEventArgs e) =>
            Dispatcher.BeginInvoke(new Action(() => Apply(Palette.Current())));

        // Клик мышью сюда доходит только до блокировки, см. OnMouseDown. Экранный диктор может и включить обратно.
        private void OnClick(object sender, RoutedEventArgs e)
        {
            if (_lock.Phase == Phase.Locked) _lock.Unlock();
            else _lock.Lock();
        }

        private void OnLanguageClick(object sender, RoutedEventArgs e)
        {
            _language = _language == UiLanguage.Russian ? UiLanguage.English : UiLanguage.Russian;
            Languages.Current = _language;
            ShowState(_lock.Phase, _lock.Remaining, _language);
        }

        private void OnGitHubClick(object sender, RoutedEventArgs e) =>
            Process.Start(new ProcessStartInfo("https://github.com/qqwm1ka/cleankeys") { UseShellExecute = true });

        // Удержание

        private void OnMouseDown(object sender, MouseButtonEventArgs e)
        {
            if (_lock.Phase != Phase.Locked) return;
            e.Handled = true;
            _holdStart = e.GetPosition(MainButton);
            _hold.Restart();
            MainButton.CaptureMouse();
            CompositionTarget.Rendering += OnHoldFrame;
        }

        private void OnMouseMove(object sender, MouseEventArgs e)
        {
            if (_hold.IsRunning && (e.GetPosition(MainButton) - _holdStart).Length > HoldTolerance) CancelHold();
        }

        private void OnMouseUp(object sender, MouseButtonEventArgs e)
        {
            if (!_hold.IsRunning) return;
            e.Handled = true;
            CancelHold();
        }

        private void OnLostCapture(object sender, MouseEventArgs e) => CancelHold();

        private void OnHoldFrame(object? sender, EventArgs e)
        {
            double progress = _hold.Elapsed.TotalSeconds / HoldSeconds;
            if (progress >= 1)
            {
                CancelHold();
                _lock.Unlock();
                return;
            }
            HoldRing.Data = Arc(progress);
        }

        private void CancelHold()
        {
            if (!_hold.IsRunning) return;
            _hold.Reset();
            CompositionTarget.Rendering -= OnHoldFrame;
            HoldRing.Data = null;
            if (MainButton.IsMouseCaptured) MainButton.ReleaseMouseCapture();
        }

        /// <summary>Дуга по часовой стрелке от верхней точки. Полного круга не бывает: на нём блокировка снимается.</summary>
        private static Geometry Arc(double progress)
        {
            const double center = 81, radius = 78;
            double angle = 2 * Math.PI * Math.Min(progress, 0.999);
            var end = new Point(center + radius * Math.Sin(angle), center - radius * Math.Cos(angle));
            var figure = new PathFigure { StartPoint = new Point(center, center - radius), IsFilled = false };
            figure.Segments.Add(new ArcSegment(end, new Size(radius, radius), 0, progress > 0.5, SweepDirection.Clockwise, true));
            return new PathGeometry(new[] { figure });
        }

        private void SetTitleBarDark(bool dark)
        {
            IntPtr window = new WindowInteropHelper(this).Handle;
            if (window == IntPtr.Zero) return;
            const int useImmersiveDarkMode = 20;
            int value = dark ? 1 : 0;
            DwmSetWindowAttribute(window, useImmersiveDarkMode, ref value, sizeof(int));
        }

        [DllImport("dwmapi.dll")]
        private static extern int DwmSetWindowAttribute(IntPtr window, int attribute, ref int value, int size);
    }
}
