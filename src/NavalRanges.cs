namespace ColdWarNaval {
// NO weapon cards and the independent Unity controllers must agree.
// Distances use the ship's origin, both for selection and the final check.
// A missile already present in a saved mission is not a new launch.
internal static class NavalRanges {
    internal static float Minimum(string key){
        switch(key){
            case Catalog.Harpoon: return 2000f;
            case Catalog.Moskit: return 8000f;
            case Catalog.Bazalt:
            case Catalog.Granit:
            case Catalog.TomB: return 10000f;
            case Catalog.TomC: return 15000f;
            default: return 0f;
        }
    }
    internal static bool PastMinimum(string key,float distanceSquared){
        float min=Minimum(key);
        return distanceSquared>=min*min;
    }
    internal static bool InBand(string key,float distanceSquared,float max){
        return PastMinimum(key,distanceSquared) && distanceSquared<=max*max;
    }
}
}
