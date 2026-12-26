#!/bin/sh
# tools/kart/track.sh <id> [--draft] [--stats] [--plan=file]
cd "$(dirname "$0")/../.." && "../_tools/blender-5.2.6-windows-x64/blender.exe" -b --factory-startup --python tools/kart/blender/build_track.py -- "$@" 2>&1 | grep -v "^Blender\|^$\|^Fra:\|Saved\|Time:\|OptiX\|quit"
