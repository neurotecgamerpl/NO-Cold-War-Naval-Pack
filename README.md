# Cold War Naval Pack

![USS Ticonderoga and Prj. 1144 Orlan at sea, rendered from the mod's models](docs/fleet.jpg)

**Version 1.0.0** · Nuclear Option 0.35 · BepInEx 5 x64

Cold War Naval Pack adds six Cold War ships to the **Ships** category in the Nuclear Option mission editor. Each has a custom hull, animated deck equipment and a damage model with separate hull sections. One plugin contains the models, textures and audio for the entire fleet.

## Ships

| United States | Soviet Union |
| --- | --- |
| USS Ticonderoga CG-47 | Prj. 1164 Atlant |
| USS Bunker Hill CG-52 | Prj. 1144 Orlan |
| USS Kidd DDG-993 | Prj. 956 Sarych |

## Requirements

- **Nuclear Option 0.35** for Windows.
- **[BepInEx 5 x64](https://github.com/BepInEx/BepInEx/releases/tag/v5.4.23.2)**. This release was built with 5.4.23.2.
- **Cold War SAM Pack (CWSP) 1.4.0 or 1.4.1**, installed separately. Use **1.4.1** to match the verified build. CWNP relies on CWSP for shared game definitions. Older versions can leave Sarych missing from the editor.

Blueprinter is optional. For multiplayer, all players and the host should use matching versions of both packs.

## Install or update

1. Close the game. Install BepInEx and CWSP in the Nuclear Option game folder.
2. In **Releases**, download `Cold_War_Naval_Pack_1.0.0_NO_0.35.zip`. The archive ending in `_Source.zip` is for developers.
3. Extract the `BepInEx` folder into the game folder, next to the game executable. When updating, replace the previous DLL. Keep only one copy of `ColdWarNavalPack.dll` under `BepInEx/plugins`.
4. Launch the game and open **Mission Editor → Ships**. Look for the six names above.

The two plugins should be at these paths relative to the game folder.

- `BepInEx/plugins/ColdWarSAMPack/S75GroundBattery.dll`
- `BepInEx/plugins/ColdWarNavalPack/ColdWarNavalPack.dll`

If a ship is missing, check `BepInEx/LogOutput.log` for `Cold War Naval Pack 1.0.0`, the CWSP version and any `registration failed` messages. For a bug report, include both mod versions, the ship name, the steps to reproduce it and the relevant log lines. Mention whether you were the host or a client.

To uninstall, remove the `ColdWarNavalPack` plugin folder. Missions that use these ships require the mod.

## Build from source

Install the **.NET 8 SDK**. Open PowerShell in the extracted source directory and set the game path to your installation.

```powershell
$game = "C:/Program Files (x86)/Steam/steamapps/common/Nuclear Option"
dotnet build ColdWarNavalPack.csproj -c Release -p:GameDir="$game"
```

Copy `bin/Release/netstandard2.1/ColdWarNavalPack.dll` to `BepInEx/plugins/ColdWarNavalPack/`. The project reads the game and BepInEx libraries from your installation. It includes the finished artwork, so a normal build needs neither Blender nor the Unity editor.

[Build and tests](BUILD.md) · [Release history](CHANGELOG.md) · [Ship speed references](docs/SHIP_SPEEDS.md)
