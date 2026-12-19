using System;
using ColdWarNaval;

internal static class KiddMagazineTests
{
    private const float Reload = 8f;
    private const KiddRound Rim = KiddRound.Rim;
    private const KiddRound Harpoon = KiddRound.Harpoon;
    private const KiddRound None = KiddRound.None;

    private static void Check(bool good, string description)
    {
        if (!good) throw new Exception(description);
    }

    private static void Modes(KiddMagazineState state, float now, KiddRound forward, KiddRound aft)
    {
        Check(state.Selected(0, now) == forward, "forward mode at " + now);
        Check(state.Selected(1, now) == aft, "aft mode at " + now);
    }

    private static void IdleAndReacquisition()
    {
        var state = new KiddMagazineState(100f, Reload);
        state.Update(159.99f, false, false, 18, 18, 6, 6);
        Modes(state, 159.99f, Harpoon, Rim);
        state.Update(160f, false, false);
        Modes(state, 160f, None, Rim);
        Check(state.Loaded(0) == Harpoon && state.Requested(0) == Rim, "unload and load direction");
        Check(state.SwitchRemaining(0, 160f) == 2f * Reload, "two reload periods");
        Check(!state.CanFire(0, Rim, 175.99f) && !state.CanFire(0, Harpoon, 175.99f), "blocked until switch completes");
        state.Update(176f, false, false);
        Modes(state, 176f, Rim, Rim);
        Check(state.Loaded(0) == Rim && state.SwitchRemaining(0, 176f) == 0f, "switch complete");
        state.Update(177f, true, false);
        Modes(state, 177f, None, Rim);
        state.Update(193f, true, false);
        Modes(state, 193f, Harpoon, Rim);
        state.Update(252.99f, false, false);
        Modes(state, 252.99f, Harpoon, Rim);
        state.Update(253f, false, false);
        Modes(state, 253f, None, Rim);
    }

    private static void FarContactAndRoleSwap()
    {
        var state = new KiddMagazineState(0f, Reload);
        state.Update(0f, true, false, 18, 18, 6, 6);
        Modes(state, 0f, Harpoon, Rim);
        state.Update(1f, true, true);
        Modes(state, 1f, Harpoon, None);
        state.Update(17f, true, true);
        Modes(state, 17f, Harpoon, Harpoon);
        state.Update(18f, true, false);
        Modes(state, 18f, Harpoon, None);
        state.Update(34f, true, false);
        Modes(state, 34f, Harpoon, Rim);
        state.Update(35f, true, false, 17, 15, 0, 4);
        Modes(state, 35f, None, None);
        state.Update(51f, true, false, 17, 15, 0, 4);
        Modes(state, 51f, Rim, Harpoon);
        Check(!state.CanFire(0, Harpoon, 51f) && state.CanFire(1, Harpoon, 51f), "independent Harpoon magazines");
        state.Update(52f, true, true, 17, 15, 0, 4);
        Modes(state, 52f, Rim, Harpoon);
        state.Update(53f, true, true, 17, 15, 3, 4);
        state.Update(69f, true, true);
        Modes(state, 69f, Harpoon, Harpoon);
        state.Update(70f, true, false);
        state.Update(86f, true, false);
        Modes(state, 86f, Rim, Harpoon);
    }

    private static void ChangeDuringSwitch()
    {
        var state = new KiddMagazineState(0f, Reload);
        state.Update(0f, true, true, 18, 18, 6, 6);
        state.Update(2f, true, false);
        Modes(state, 2f, Harpoon, None);
        Check(state.SwitchRemaining(1, 2f) == 14f && state.Requested(1) == Harpoon, "cycle finishes despite range change");
        state.Update(16f, true, false);
        Modes(state, 16f, Harpoon, None);
        Check(state.Loaded(1) == Harpoon && state.Requested(1) == Rim, "new full reverse cycle");
        state.Update(31.99f, true, false);
        Modes(state, 31.99f, Harpoon, None);
        state.Update(32f, true, false);
        Modes(state, 32f, Harpoon, Rim);
    }

    private static void NativeInventoryIsAuthoritative()
    {
        var state = new KiddMagazineState(100f, Reload);
        state.Update(100f, true, false, 0, 3, 0, 1);
        state.Update(116f, true, false, 0, 3, 0, 1);
        Modes(state, 116f, Rim, Harpoon);
        Check(!state.CanFire(0, Rim, 116f), "spent native magazine after load");
        Check(state.CanFire(1, Harpoon, 116f) && state.CanFire(1, Harpoon, 116f), "permission checks are side-effect free");
        Check(state.Remaining(1, Harpoon) == 1, "same-frame duplicate poll does not consume stock");
        state.Update(117f, true, true, 0, 3, 0, 0);
        state.Update(133f, true, true, 0, 3, 0, 0);
        Modes(state, 133f, Rim, Rim);
        Check(!state.CanFire(1, Harpoon, 133f) && state.CanFire(1, Rim, 133f), "empty Harpoon slots fall back to Rim");
        state.Update(134f, true, false, 40, -1, 20, -1);
        Check(state.Remaining(0, Rim) == 18 && state.Remaining(1, Rim) == 0, "Rim capacity clamp");
        Check(state.Remaining(0, Harpoon) == 6 && state.Remaining(1, Harpoon) == 0, "Harpoon capacity clamp");
        Check(!state.CanFire(0, None, 134f), "None can never fire");
    }

    public static void Main()
    {
        IdleAndReacquisition();
        FarContactAndRoleSwap();
        ChangeDuringSwitch();
        NativeInventoryIsAuthoritative();
        Console.WriteLine("PASS: Kidd magazine stocks, idle timeout, mixed and dual modes, role swap, switch duration, restored ammo and resupply.");
    }
}
