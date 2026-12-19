using System;
using System.Collections.Generic;
using System.Linq;
using Mirage;
using UnityEngine;
using Object = UnityEngine.Object;

namespace ColdWarNaval {
internal static partial class Catalog {
    internal const string Kidd = "cwnp_DDG993";
    private const float KiddLength = 171.6024f, KiddBeam = 16.764f;

    private static void RegisterKidd(Encyclopedia catalog) {
        if (catalog.ships.Any(s => s && s.jsonKey == Kidd)) return;
        var allocated = new List<Object>();
        GameObject vault = null;
        ShipDefinition definition = null;
        try {
            var donor = StockShip(catalog, KiddLength);
            var standard = catalog.missiles.FirstOrDefault(m => m && m.jsonKey == Standard && m.unitPrefab);
            var harpoon = catalog.missiles.FirstOrDefault(m => m && m.jsonKey == Harpoon && m.unitPrefab);
            if (!donor || !standard || !harpoon)
                throw new InvalidOperationException("DDG-993 requires a native hull and both CG-47 game rounds.");
            vault = new GameObject("DDG-993 template");
            vault.SetActive(false);
            Object.DontDestroyOnLoad(vault);
            var occupied = new HashSet<int>(Resources.FindObjectsOfTypeAll<NetworkIdentity>().Select(n => n.PrefabHash));
            definition = Clone(donor, Kidd, "USS Kidd DDG-993", vault.transform, occupied, allocated);
            FitKidd(definition, donor, standard, harpoon, catalog, allocated);
            catalog.ships.Add(definition);
            Plugin.Log.LogInfo("Registered USS Kidd DDG-993 | 2 x Mk 26 (18 RIM + 6 Harpoon each), 8 deck Harpoons, 2 x Mk 45, 2 x Phalanx");
        } catch (Exception ex) {
            if (definition) catalog.ships.Remove(definition);
            if (vault) Object.Destroy(vault);
            foreach (var item in allocated) if (item) Object.Destroy(item);
            Plugin.Log.LogError("DDG-993 registration failed. " + ex);
        }
    }

    private static void FitKidd(ShipDefinition def, ShipDefinition donor, MissileDefinition standard,
                                MissileDefinition harpoon, Encyclopedia catalog, List<Object> allocated) {
        var ship = def.unitPrefab.GetComponent<Ship>();
        def.code = "DDG-993";
        def.shipType = ShipType.DDG;
        def.description = "Kidd-class guided missile destroyer. Two Mk 26 magazines each carry 18 RIM-66H and 6 RGM-84D. Eight additional Harpoons are deck-mounted. Two fire-control channels, two Mk 45 guns and two Phalanx CIWS.";
        def.length = KiddLength;
        def.width = KiddBeam;
        var datum = Artwork.PointAt(ship.transform, "DDG-993 waterline", Vector3.up * PrepareHull(ship), Quaternion.identity);
        var art = Artwork.Install(datum, "kidd.mesh.gz");
        var bounds = new Bounds();
        bool first = true;
        foreach (var entry in art) {
            if (entry.Key.StartsWith("Plate collider ", StringComparison.Ordinal)) continue;
            var node = entry.Value;
            var local = Artwork.Convert(node.GetComponent<MeshFilter>().sharedMesh.bounds,
                                        datum.worldToLocalMatrix * node.localToWorldMatrix);
            if (first) { bounds = local; first = false; }
            else bounds.Encapsulate(local);
        }
        def.height = bounds.size.y;
        Artwork.BindCompartments(ship, art);

        var ctrl = ship.gameObject.AddComponent<Ticonderoga>();
        ctrl.ship = ship;
        ctrl.scanners = new[] { art["Air search"], art["Navigation low"] };
        ctrl.screws = new[] { art["Screw port"], art["Screw starboard"] };
        ctrl.dishes = new Transform[2];
        for (int i = 0; i < 2; i++) {
            var yaw = art["Dish base " + i];
            art["Dish " + i].SetParent(yaw, true);
            ctrl.dishes[i] = yaw;
        }
        var radars = ship.GetComponentsInChildren<Radar>(true);
        var sensor = radars.OrderByDescending(r => r.RadarParameters.maxRange).First();
        foreach (var other in radars) if (other != sensor) Object.DestroyImmediate(other);
        var antenna = ctrl.scanners[0];
        var scanner = Artwork.PointAt(antenna.parent, "DDG-993 scanner", antenna.localPosition, antenna.localRotation);
        Fields.Set(sensor, "attachedUnit", ship);
        Fields.Set(sensor, "scanner", scanner);
        Fields.Set(sensor, "part", antenna.GetComponentInParent<ShipPart>(true));
        Fields.Empty(sensor, "rotators");
        Fields.Set(sensor, "radarCone", 0f);
        var parameters = sensor.RadarParameters;
        parameters.maxRange = Mathf.Max(parameters.maxRange, TicoRoster.MaxMapRange);
        sensor.RadarParameters = parameters;
        sensor.activated = true;
        ship.radar = ctrl.sensor = sensor;

        var template = StationTemplate(donor, catalog);
        var turrets = new Turret[9];
        ctrl.axles = new Transform[4];
        ctrl.railFrames = new Transform[2];
        ctrl.displays = new Transform[4];
        ctrl.harpoonDisplays = new Transform[4];
        ctrl.doors = new Transform[4];
        for (int i = 0; i < 2; i++)
            InstallKiddRail(i, ship, datum, art, ctrl, turrets, template, standard, harpoon);
        turrets[2] = InstallKiddDeckBank(ship, datum, art, template, sensor, harpoon);
        // A stock cruise donor can have a shorter map acquisition radius. Give only
        // this ship's launch stations the pack's existing map envelope.
        var harpoonCard = Object.Instantiate(harpoon.unitPrefab.GetComponent<Missile>().GetWeaponInfo());
        allocated.Add(harpoonCard);
        var limits = harpoonCard.targetRequirements;
        limits.minRange = NavalRanges.Minimum(Harpoon);
        limits.maxRange = Mathf.Max(limits.maxRange, TicoRoster.MaxMapRange);
        harpoonCard.targetRequirements = limits;
        foreach (int i in new[] { 2, 7, 8 }) {
            var launcher = turrets[i].GetComponent<MissileLauncher>();
            launcher.info = harpoonCard;
            turrets[i].GetWeaponStations()[0].WeaponInfo = harpoonCard;
        }
        var guns = ShipWeapons.InstallGuns(ship, art, donor, catalog, sensor, template, allocated, true);
        Array.Copy(guns, 0, turrets, 3, guns.Length);
        for (int i = 0; i < turrets.Length; i++)
            turrets[i].GetComponent<NativeMount>().displayOrder = i;
        ctrl.mounts = turrets;
    }

    private static Transform KiddFoundation(Transform datum, Transform artwork, string name, Quaternion restHeading) {
        var frame = Artwork.PointAt(datum, name, datum.InverseTransformPoint(artwork.position), restHeading);
        frame.SetParent(artwork.GetComponentInParent<ShipPart>(true).transform, true);
        return frame;
    }

    private static void InstallKiddRail(int index, Ship ship, Transform datum, Dictionary<string, Transform> art,
                                        Ticonderoga ctrl, Turret[] mounts, Turret template,
                                        MissileDefinition standard, MissileDefinition harpoon) {
        var housing = art["Rail pedestal " + index];
        var arms = art["Rail pair " + index];
        var part = housing.GetComponentInParent<ShipPart>(true);
        var heading = Quaternion.Euler(0, index == 0 ? 0f : 180f, 0);
        var foundation = KiddFoundation(datum, housing, "Mk 26 foundation " + index, heading);
        var visibleYaw = Artwork.PointAt(foundation, "Mk 26 train " + index, Vector3.zero, Quaternion.identity);
        var pivot = foundation.InverseTransformPoint(arms.position);
        var rest = Quaternion.Euler(-90f, 0, 0);
        var visiblePitch = Artwork.PointAt(visibleYaw, "Mk 26 arms " + index, pivot, rest);
        housing.SetParent(visibleYaw, true);
        arms.SetParent(visiblePitch, true);
        ctrl.railFrames[index] = visiblePitch;

        var offsets = new Vector3[2];
        for (int rail = 0; rail < 2; rail++) {
            int displayIndex = 2 * index + rail;
            string suffix = index + " " + rail;
            var standardProp = art["Standard display " + suffix];
            offsets[rail] = visiblePitch.InverseTransformPoint(standardProp.position);
            var seat = Artwork.PointAt(visiblePitch, "Mk 26 seat " + rail, offsets[rail], Quaternion.identity);
            standardProp.SetParent(seat, true);
            standardProp.localPosition = Vector3.zero;
            ctrl.displays[displayIndex] = standardProp;
            var harpoonProp = Artwork.PointAt(seat, "Harpoon display " + suffix, Vector3.zero, Quaternion.identity);
            if (!GameManager.IsHeadless) Artwork.Install(harpoonProp, "harpoon.mesh.gz");
            bool startsWithHarpoon = index == 0;
            harpoonProp.gameObject.SetActive(startsWithHarpoon);
            standardProp.gameObject.SetActive(!startsWithHarpoon);
            ctrl.harpoonDisplays[displayIndex] = harpoonProp;
            var door = art["Rail door " + suffix];
            var guide = Artwork.PointAt(datum, "Mk 26 door track " + suffix,
                                        datum.InverseTransformPoint(door.position), Quaternion.identity);
            guide.SetParent(part.transform, true);
            door.SetParent(guide, true);
            door.localPosition = Vector3.zero;
            ctrl.doors[displayIndex] = door;
        }

        // Separate native stations keep the two counts in NO's save and replication data.
        // Each has private socket objects because MissileLauncher toggles their active flags.
        for (int kind = 0; kind < 2; kind++) {
            bool isHarpoon = kind == 1;
            var round = isHarpoon ? harpoon : standard;
            var ring = Artwork.PointAt(foundation, round.code + " train " + index, Vector3.zero, Quaternion.identity);
            var native = Artwork.PointAt(ring, round.code + " pitch", pivot, rest);
            ctrl.axles[2 * kind + index] = native;
            var ports = new Transform[2];
            for (int j = 0; j < 2; j++)
                ports[j] = Artwork.PointAt(native, round.code + " socket " + j, offsets[j], Quaternion.identity);
            int capacity = isHarpoon ? KiddMagazineState.HarpoonPerMagazine : KiddMagazineState.RimPerMagazine;
            mounts[isHarpoon ? 7 + index : index] = AddMagazine(ship, round, ring, native, ports, capacity,
                                                                 template, ctrl.sensor, part, false);
        }
    }

    private static Turret InstallKiddDeckBank(Ship ship, Transform datum, Dictionary<string, Transform> art,
                                              Turret template, Radar radar, MissileDefinition harpoon) {
        var first = art["Canister 0"];
        var bank = KiddFoundation(datum, first, "DDG-993 deck Harpoons", Quaternion.identity);
        var axis = Artwork.PointAt(bank, "Fixed deck mounting", Vector3.zero, Quaternion.identity);
        var sockets = new Transform[TicoRoster.Canisters];
        for (int i = 0; i < sockets.Length; i++) {
            // The authored node's pivot is the upper cap of the tube.
            var tube = art["Canister " + i];
            var direction = new Vector3(i < 4 ? .819f : -.819f, .574f, 0f);
            var port = Artwork.PointAt(datum, "Deck Harpoon socket " + i, datum.InverseTransformPoint(tube.position),
                                       Quaternion.LookRotation(direction));
            port.SetParent(tube, true);
            sockets[i] = port;
        }
        return AddMagazine(ship, harpoon, bank, axis, sockets, sockets.Length, template, radar,
                           first.GetComponentInParent<ShipPart>(true), true);
    }
}
}
