# Release history

## 1.0.0 · First public release

- Updated maximum ship speeds in the encyclopedia and the game simulation for all six ships.
- Corrected the Mk 45 models and visual effects. CG-52 now uses the 62-caliber model. CG-47 and DDG-993 use the 54-caliber model.
- Limited Mk 45 engagement of missile objects to 5 km. Other target classes retain their existing ranges.
- Restricted RGM-84D to ships on both CG-47 and DDG-993, including the shared mounts on Kidd.
- Updated both 9M38 animations on Sarych to use 70°/s maximum rotation and 130°/s² acceleration. They now use the game's launch audio in place of the extra Fort sound.

| Game entry | Minimum range |
| --- | ---: |
| RGM-84D | 2 km |
| P-270 | 8 km |
| P-500, P-700, RGM-109B | 10 km |
| RGM-109C | 15 km |

## Internal test builds

These builds predate the first public release. Their version numbers belong to the development series.

### 1.4.5

- Detailed the forecastle and stern with twin windlasses, individually modelled chain links, mooring fairleads, line reels and fittings.
- Added life-raft stowage, launch fittings and lifebuoys along the sides, and folding safety nets along the flight deck.
- Rebuilt the uptake silhouettes to follow the supplied reference, with two banks of six dark exhaust outlets and a smaller pipe in each bank. Detailed the bridge, foremast dome, yards and hangar galleries.
- Repainted the two hull sides separately and applied deck markings to the raised flight deck. Its outlined landing area, circle, diagonal guides and tie-downs follow the deck surface.
- The game model contains 113,560 visible triangles and 24 hull collision sections. The inspection GLB and render use the same geometry.

### 1.4.4

- Added USS Kidd DDG-993 as a separate editor and mission unit with a new scaled model, twin Mk 45 guns and two Phalanx mounts.
- Added two independent 24-round Mk 26 magazines to Kidd, each with 18 RIM-66H and 6 RGM-84D, plus eight deck-mounted RGM-84D.
- Limited Kidd to two active RIM-66H and implemented per-mount game ammunition selection, role swaps and a 16-second ammunition change.

### 1.4.3

- Set both Mk 45 mounts on CG-47 and CG-52 to 20 RPM each. The game component and its display card use a 3-second interval.
- Merged the revised AK-130 artworks on Atlant and Sarych, including their shared paint and articulated parts.
- Integrated Orlan R02's independent 50 RPM AK-100 game stations and updated range cards alongside the Ticonderoga and Bunker Hill changes.

### 1.4.2

- Replaced both Sarych AK-130 exteriors with a rounded asymmetric shell, raised glazed cabin, swept cheeks, inset centre shield, oval side hatches and stepped lower skirt.
- Added a double-curved front rail, short hose loops, collar bands, steps, lifting eyes and small painted markings. Retained open ends and the ship's grey palette.
- Preserved ship keys, game behaviour, all 165 art pivots and the shared atlas. The other four ships retain their original meshes.
- Added coverage of the two axes of motion, matching fore and aft geometry, normals, texture coordinates and unchanged geometry outside the six visual nodes.

### 1.4.1

- Rebuilt both Sarych AK-130 covers with parallel clearances and an articulated centre shield.
- Moved each 9M38 display under a new arm. Added paired animated doors and a lift from below for each independent 12-second reload. Late snapshots restore the animation phase.
- Separated six green antenna faces. Each follows one occupied Sarych slot and returns to rest when released. Clients receive visual angles only.
- Removed the flags and replaced all four Sarych hull markings with 753. Mission keys and the CWSP 1.4.0 dependency are unchanged.
- Added visual regression tests, an optional 3D animation export and a short offline preview.

### 1.4.0

- Added Prj. 956 Sarych as a fifth ship, using the TICO-R02 and CG-52 1.3.2 baseline.
- Added a new hull with 24 damage panels, two AK-130 and four AK-630 game stations, eight P-270 covers and two 24-round 9M38 magazines.
- Linked both 9M38 stations to the existing CWSP 1.4.0 definition. The 12-second cooldown is per station. The contact budget is three per side across the ship.
- Added the original P-270 Moskit mesh, artwork, 2.35 Mach map profile, 10 to 7 m waterline animation and 200 kg TNT game value.
- Added test coverage of the ship inventory, per-side limits, timing, visual events, saved inventory, shifting map origin and GLB exports.

### 1.3.2 with TICO-R02

- The CG-47 RGM-84D now has a 3 m floor above the local map sea plane while powered. Remote replicas keep their network transforms.
- Mk 45 has a separate range on each ship. CG-47 uses 100 m to 23 km and CG-52 retains 100 m to 36 km. The native proximity option applies to aircraft and missiles. Land and sea selections clear the air reference.
- Both CG-52 Tomahawk variants start at 40 HP, including pooled instances. Each uses a lighter armor profile. Each distinct registered CWSP 5V55R hit costs approximately 20 HP. Duplicate game callbacks from the same event count once.
- A direct RGM-109C contact consumes the remaining HP on the HGR-H game building through the server damage API. Normal area damage, indestructibility, standard hangars and RGM-109B's ship-only rule remain unchanged.
- The package retains all four ships and the 1.3.1 models. Install only the new CWNP DLL.

### 1.3.1

- Both RGM-109 game objects retain the native Nuclear Option prefab startup. CG-52 no longer attaches the P-500 movement script to these two objects. The registration log includes the selected prefab name.
- Both variants now use original geometry, UVs and two new 2048 × 1024 paint maps. Each has 4,872 triangles and separate visual wing pivots. The generator is independent of the reference files.
- Tests cover the Unity object lifecycle, pooled reuse, replicas and the two visual pivots. The reported looping in a live mission still needs in-game confirmation.

### 1.3.0

- USS Bunker Hill CG-52 joins the mission editor as `cwnp_CG52`. Atlant, Orlan and Ticonderoga are included in the same plugin.
- The CG-52 uses a new aft deck and hangar, hull markings, custom paint, 24 damage panels and 122 independent VLS covers.
- Each bank holds 45 boosted RIM-66H, six RGM-109C and ten RGM-109B. The two Mk 45 and two Phalanx mounts share the CG-47 setup. CG-47 retains its original rail variant and TICO-R01.
- The B variant accepts ships. The C variant accepts ground vehicles and buildings. Both use a 460 km map limit, a Mach 0.75 speed cap, a 30 m overwater cruise setting and 450 kg TNT equivalent in the game.
- The VLS Standard keeps the native booster where available. Other templates use the pack's alternate launch animation and initial speed curve.
