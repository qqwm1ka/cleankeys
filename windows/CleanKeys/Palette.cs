using System.Windows;
using System.Windows.Media;
using Microsoft.Win32;

namespace CleanKeys
{
    /// <summary>Цвета окна для светлой, тёмной и контрастной темы Windows.</summary>
    public sealed class Palette
    {
        public Brush Background { get; private set; } = Brushes.White;
        public Brush Text { get; private set; } = Brushes.Black;
        public Brush SecondaryText { get; private set; } = Brushes.Black;
        public Brush Button { get; private set; } = Brushes.White;
        public Brush ButtonHover { get; private set; } = Brushes.White;
        public Brush ButtonPressed { get; private set; } = Brushes.White;
        public Brush Accent { get; private set; } = Brushes.Black;
        public Brush OnAccent { get; private set; } = Brushes.White;
        public Brush Ring { get; private set; } = Brushes.Black;
        public bool IsDark { get; private set; }

        public static Palette Current()
        {
            return SystemParameters.HighContrast ? HighContrast() : Themed(SystemUsesDarkApps());
        }

        public static Palette Themed(bool dark)
        {
            Color text = dark ? Rgb(0xF2F2F2) : Rgb(0x1A1A1A);
            return new Palette
            {
                IsDark = dark,
                Background = Solid(dark ? Rgb(0x202020) : Rgb(0xF5F5F5)),
                Text = Solid(text),
                SecondaryText = Solid(dark ? Rgb(0xA6A6A6) : Rgb(0x5F6368)),
                Button = Solid(text, 0.08),
                ButtonHover = Solid(text, 0.12),
                ButtonPressed = Solid(text, 0.18),
                Accent = Solid(Rgb(0x0D808F)),
                OnAccent = Brushes.White,
                Ring = Solid(dark ? Rgb(0x2BB3BC) : Rgb(0x0D808F)),
            };
        }

        private static Palette HighContrast()
        {
            return new Palette
            {
                Background = SystemColors.WindowBrush,
                Text = SystemColors.WindowTextBrush,
                SecondaryText = SystemColors.WindowTextBrush,
                Button = SystemColors.ControlBrush,
                ButtonHover = SystemColors.ControlBrush,
                ButtonPressed = SystemColors.ControlBrush,
                Accent = SystemColors.HighlightBrush,
                OnAccent = SystemColors.HighlightTextBrush,
                Ring = SystemColors.HighlightBrush,
            };
        }

        private static bool SystemUsesDarkApps()
        {
            object? value = Registry.GetValue(
                @"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "AppsUseLightTheme", 1);
            return value is int light && light == 0;
        }

        private static Color Rgb(int value) => Color.FromRgb((byte)(value >> 16), (byte)(value >> 8), (byte)value);

        private static Brush Solid(Color color, double opacity = 1)
        {
            var brush = new SolidColorBrush(color) { Opacity = opacity };
            brush.Freeze();
            return brush;
        }
    }
}
