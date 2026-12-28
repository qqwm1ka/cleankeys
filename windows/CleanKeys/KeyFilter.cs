using System.Collections.Generic;

namespace CleanKeys
{
    /// <summary>
    /// Решает, какие события клавиатуры глушить. Глушим всё, кроме отпускания клавиш,
    /// которые были зажаты ещё до блокировки: иначе система считала бы их нажатыми и дальше.
    /// </summary>
    public sealed class KeyFilter
    {
        private readonly HashSet<uint> _heldBefore;

        public KeyFilter(IEnumerable<uint> heldKeys)
        {
            _heldBefore = new HashSet<uint>(heldKeys);
        }

        public bool Swallows(uint key, bool isUp)
        {
            return !isUp || !_heldBefore.Remove(key);
        }
    }
}
