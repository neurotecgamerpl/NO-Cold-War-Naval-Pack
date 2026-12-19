# Cold War Naval Pack v1.0.0

**First public release for Nuclear Option 0.35**

Add six Cold War ships to the mission editor in one plugin. The U.S. fleet includes USS Ticonderoga, USS Bunker Hill and USS Kidd. The Soviet fleet includes Prj. 1164 Atlant, Prj. 1144 Orlan and Prj. 956 Sarych.

## Changes since the last test build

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

## Installation

Install BepInEx 5 x64 and Cold War SAM Pack separately. Use CWSP 1.4.1 for the verified combination. Extract the `BepInEx` folder from `Cold_War_Naval_Pack_1.0.0_NO_0.35.zip` into the Nuclear Option folder. Replace any previous test DLL. Keep one copy of the plugin and use matching versions on the host and all clients.

The source archive includes C# code, artwork, tests and build instructions. The release passed offline checks. Live missions and multiplayer sessions still need testing.
