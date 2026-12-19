using HarmonyLib;

namespace ColdWarNaval {
// The mission loader passes a saved type to TryGetPrefab. Redirect the previous
// key at lookup time so the encyclopedia still contains only the CWSP definition.
[HarmonyPatch(typeof(Encyclopedia),"TryGetPrefab")]
internal static class LegacyOsaPrefab {
    static void Prefix(ref string __0){
        if(__0=="cwnp_9M33M")__0=Catalog.Osa;
    }
}
}
