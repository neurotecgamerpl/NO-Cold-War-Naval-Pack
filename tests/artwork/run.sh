#!/usr/bin/env bash
# Requires Mono C# compiler and runtime. Optional MCS and MONO overrides.
set -euo pipefail
cd "$(dirname "$0")"
base=../..
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
resources=()
for f in "$base"/assets/{atlant,atlant-twin,sarych}.mesh.gz "$base"/assets/{atlant-hull,atlant-walk,plating,deck,fracture,sarych-*}.png
do
    resources+=("-resource:$f,${f##*/}")
done
"${MCS:-mcs}" -langversion:7.2 -optimize+ -out:"$temp/Headless.exe" "${resources[@]}" \
    -resource:"$base"/assets/atlant.mesh.gz,base.mesh.gz \
    "$base"/src/{Artwork,TexturedArt}.cs Stubs.cs Headless.cs
for mode in headless material
do
    for first in atlant sarych
    do
        "${MONO:-mono}" "$temp/Headless.exe" "$mode" "$first"
    done
done
