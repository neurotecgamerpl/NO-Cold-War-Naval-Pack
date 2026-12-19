# Building and testing Cold War Naval Pack

## Release build

Use the **.NET 8 SDK**, a Nuclear Option 0.35 installation and BepInEx 5 x64. Version 1.0.0 was built with SDK 8.0.428 and BepInEx 5.4.23.2. The project reads the game assemblies from `NuclearOption_Data/Managed` or `Nuclear Option_Data/Managed` and the loader assemblies from `BepInEx/core`. Cold War SAM Pack is a runtime dependency. Its DLL is required for the optional dependency check.

Run from the folder containing `ColdWarNavalPack.csproj`. You can pass `-p:GameDir` as shown in the README or use the environment variable below.

```powershell
$env:NUCLEAR_OPTION_DIR = "C:/Program Files (x86)/Steam/steamapps/common/Nuclear Option"
dotnet build ColdWarNavalPack.csproj -c Release
```

The output is `bin/Release/netstandard2.1/ColdWarNavalPack.dll`. The project compiles `src/*.cs` and embeds `assets/*` using each file's original name. Keep the 59 resources in that directory intact. The SDK excludes the test doubles and tools from the game plugin.

## Optional checks

Run the following from the source root. The C# scripts use Bash and Mono 6.12. To choose another installation, set `MCS` and `MONO` to absolute paths to the compiler and runtime.

```bash
bash tests/run.sh
bash tests/artwork/run.sh
```

The first command runs the controllers against a mock clock and engine objects. The second loads the artwork in both orders with rendering enabled and disabled. To run the geometry checks, install Python 3.10 or later with NumPy, Pillow and SciPy. One test uses Blender 4.3.

```bash
for test in tests/*.py
do
    if [ "$test" = "tests/sarych_hood_bvh.py" ]; then
        blender -b --factory-startup --python-exit-code 1 --python "$test" || exit 1
    else
        python3 "$test" || exit 1
    fi
done
```

For optional binary checks, compile each C# tool in `tools/` separately using Mono.Cecil 0.11.1. The checks read assembly metadata without launching the game. Pass these arguments in order.

| Utility | Arguments |
| --- | --- |
| `VerifyPack` | Plugin DLL, assets directory, game Managed directory, BepInEx core directory |
| `CheckLinks` | Assembly-CSharp.dll, plugin DLL, S75GroundBattery.dll, BepInEx core directory |
| `VerifyKidd` and `VerifyOrlan` | Plugin DLL, Assembly-CSharp.dll |

Check in-game audio, ship movement, editor placement and host/client synchronization in a live mission. Offline checks cannot verify these.

## Optional artwork rebuild

The included assets are ready for compilation. Work in a separate copy when regenerating them. Run scripts from the source root. Install DejaVu Sans Bold if the texture generator cannot locate its font. Build the CG-47 before Kidd, and build both Atlant and Sarych before the shared overlay.

| Model | Python scripts in `tools/`, in order |
| --- | --- |
| Ticonderoga | `ticonderoga.py` |
| Bunker Hill | `bunker_ship.py`, `bunker_rounds.py` |
| Kidd | `kidd.py` |
| Orlan | `orlan.py` |
| Atlant | `art.py`, `paint.py`, `damage.py`, `fracture.py` |
| Sarych | `sarych.py`, `moskit.py` |
| Shared Atlant and Sarych artwork | `atlant_twin.py` |

The optional Blender exporters and preview helpers live in `tools/`. Some comparison scripts expect separate reference files. No reference archives, game DLLs or BepInEx binaries are included.

## Package a release

From a clean source checkout with Python 3.10 or later, set the game path as above and run `python tools/package.py`. It builds the release, writes the install and source archives to `dist/`, checks all packed files and prints their SHA-256 checksums. The source archive has the repository files at its root. Extract it before committing them to GitHub. Attach the install archive to the corresponding GitHub release.
