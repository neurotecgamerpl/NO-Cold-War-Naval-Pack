#!/usr/bin/env bash
# Build the isolated controller suite without the game or Unity.
set -euo pipefail
cd "$(dirname "$0")/.."
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
"${MCS:-mcs}" -langversion:7.2 -main:Run -out:"$temp/ControllerTests.exe" \
  -resource:assets/p500-hatch.wav,p500-hatch.wav -resource:assets/fort-launch.wav,fort-launch.wav \
  src/{Cruiser,BazaltDisplay,NativeStation,NativeMount,LiveLoadout,SurfaceSalvos,NavalAudio,OsaMount,GameMotors,DeckGunClearance,Ak100Card,NavalCannon,FortContact,MissionCruiseTarget,BazaltLaser,LegacyOsaPrefab,Ticonderoga,KiddMagazineState,KiddGameplay,Mark26Animation,GamePace,BunkerDeck,TomahawkPlayback,Cg52Balance,SarychRail,SarychVisuals,SarychController,MoskitPlayback,FleetSpeed,NavalRanges}.cs tests/*.cs
"${MONO:-mono}" "$temp/ControllerTests.exe"
