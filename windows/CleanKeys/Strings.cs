using System.Globalization;
using Microsoft.Win32;

namespace CleanKeys
{
    public enum UiLanguage
    {
        English,
        Russian,
    }

    /// <summary>Язык окна: выбранный пользователем, а до выбора язык Windows.</summary>
    public static class Languages
    {
        private const string Key = @"HKEY_CURRENT_USER\Software\CleanKeys";

        public static UiLanguage Current
        {
            get
            {
                string code = Registry.GetValue(Key, "Language", null) as string
                    ?? CultureInfo.CurrentUICulture.TwoLetterISOLanguageName;
                return code == "ru" ? UiLanguage.Russian : UiLanguage.English;
            }
            set => Registry.SetValue(Key, "Language", value == UiLanguage.Russian ? "ru" : "en");
        }
    }

    public abstract class Strings
    {
        private static readonly Strings English = new EnglishStrings();
        private static readonly Strings Russian = new RussianStrings();

        public static Strings For(UiLanguage language) => language == UiLanguage.Russian ? Russian : English;

        public abstract string OtherLanguage { get; }
        public abstract string LockAction { get; }
        public abstract string UnlockAction { get; }
        public abstract string Title(Phase phase);
        public abstract string Detail(Phase phase);
        public abstract string Countdown(int seconds);

        protected static string Clock(int seconds) => $"{seconds / 60}:{seconds % 60:00}";

        private sealed class EnglishStrings : Strings
        {
            public override string OtherLanguage => "Русский";
            public override string LockAction => "Turn the keyboard off";
            public override string UnlockAction => "Turn the keyboard on";
            public override string Countdown(int seconds) => $"Back on automatically in {Clock(seconds)}";

            public override string Title(Phase phase) => phase switch
            {
                Phase.Locked => "Ready to wipe",
                Phase.Failed => "That didn't work",
                _ => "Keyboard is on",
            };

            public override string Detail(Phase phase) => phase switch
            {
                Phase.Locked => "The keys are off. To turn them back on,\nhold the button with the mouse for a second",
                Phase.Failed => "Windows didn't let the keys be turned off.\nRestart the app and try again",
                _ => "Click the button and the keys\nwill stop responding",
            };
        }

        private sealed class RussianStrings : Strings
        {
            public override string OtherLanguage => "English";
            public override string LockAction => "Отключить клавиатуру";
            public override string UnlockAction => "Включить клавиатуру";
            public override string Countdown(int seconds) => $"Включатся сами через {Clock(seconds)}";

            public override string Title(Phase phase) => phase switch
            {
                Phase.Locked => "Можно протирать",
                Phase.Failed => "Не получилось",
                _ => "Клавиатура работает",
            };

            public override string Detail(Phase phase) => phase switch
            {
                Phase.Locked => "Клавиши отключены. Чтобы включить их,\nзажми кнопку мышью на секунду",
                Phase.Failed => "Windows не дала отключить клавиши.\nПерезапусти приложение и попробуй ещё раз",
                _ => "Нажми на кнопку, и клавиши\nперестанут реагировать",
            };
        }
    }
}
