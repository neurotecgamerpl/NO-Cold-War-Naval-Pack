using System;

namespace ColdWarNaval
{
    internal enum KiddRound { None, Rim, Harpoon }

    // Per spawned ship. The game's weapon stations own all ammunition, including
    // save/load and resupply. This class only chooses which station may use a rail.
    internal sealed class KiddMagazineState
    {
        internal const int RimPerMagazine = 18;
        internal const int HarpoonPerMagazine = 6;
        internal const float IdleSeconds = 60f;

        private readonly int[] rim = { RimPerMagazine, RimPerMagazine };
        private readonly int[] harpoon = { HarpoonPerMagazine, HarpoonPerMagazine };
        private readonly KiddRound[] loaded = { KiddRound.Harpoon, KiddRound.Rim };
        private readonly KiddRound[] requested = { KiddRound.Harpoon, KiddRound.Rim };
        private readonly float[] readyAt = new float[2];
        private readonly float changeSeconds;
        private float lastSurfaceContact;
        private int preferredHarpoonStation;

        internal KiddMagazineState(float now, float reloadSeconds)
        {
            if (!(reloadSeconds > 0f) || float.IsInfinity(reloadSeconds))
                throw new ArgumentOutOfRangeException("reloadSeconds");
            changeSeconds = 2f * reloadSeconds;
            readyAt[0] = readyAt[1] = lastSurfaceContact = now;
        }

        internal void Update(float now, bool hasSurfaceTarget, bool hasSurfaceTargetBeyond100km,
                             int foreRim, int aftRim, int foreHarpoon, int aftHarpoon)
        {
            rim[0] = Math.Max(0, Math.Min(foreRim, RimPerMagazine));
            rim[1] = Math.Max(0, Math.Min(aftRim, RimPerMagazine));
            harpoon[0] = Math.Max(0, Math.Min(foreHarpoon, HarpoonPerMagazine));
            harpoon[1] = Math.Max(0, Math.Min(aftHarpoon, HarpoonPerMagazine));
            Update(now, hasSurfaceTarget, hasSurfaceTargetBeyond100km);
        }

        internal void Update(float now, bool hasSurfaceTarget, bool hasSurfaceTargetBeyond100km)
        {
            if (hasSurfaceTarget) lastSurfaceContact = now;
            int other = 1 - preferredHarpoonStation;
            if (harpoon[preferredHarpoonStation] == 0 && harpoon[other] > 0)
                preferredHarpoonStation = other;

            bool idle = !hasSurfaceTarget && now - lastSurfaceContact >= IdleSeconds;
            bool bothHarpoon = hasSurfaceTarget && hasSurfaceTargetBeyond100km;
            for (int station = 0; station < 2; ++station)
            {
                bool wantsHarpoon = !idle && harpoon[station] > 0 &&
                                    (bothHarpoon || station == preferredHarpoonStation);
                KiddRound next = wantsHarpoon ? KiddRound.Harpoon : KiddRound.Rim;

                // Finish an unload/load cycle already in progress before starting
                // another. Repeated AI updates must neither shorten nor extend it.
                if (now < readyAt[station]) continue;
                loaded[station] = requested[station];
                if (loaded[station] != next)
                {
                    requested[station] = next;
                    readyAt[station] = now + changeSeconds;
                }
            }
        }

        internal KiddRound Loaded(int station) { return loaded[station]; }
        internal KiddRound Requested(int station) { return requested[station]; }
        internal float SwitchRemaining(int station, float now) { return Math.Max(0f, readyAt[station] - now); }

        internal KiddRound Selected(int station, float now)
        {
            return now < readyAt[station] ? KiddRound.None : requested[station];
        }

        internal int Remaining(int station, KiddRound kind)
        {
            if (kind == KiddRound.Rim) return rim[station];
            if (kind == KiddRound.Harpoon) return harpoon[station];
            return 0;
        }

        internal bool CanFire(int station, KiddRound kind, float now)
        {
            return Remaining(station, kind) > 0 && Selected(station, now) == kind;
        }
    }
}
