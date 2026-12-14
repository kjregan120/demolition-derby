#!/usr/bin/env bash
# Run Blender in the background for the car build scripts. Factory settings keep builds independent of
# personal preferences and add-ons. Set BLENDER to override the path.
if [ -z "$BLENDER" ]; then
  for c in "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" \
           "/Applications/Blender.app/Contents/MacOS/Blender" \
           "$(command -v blender)"; do
    [ -n "$c" ] && [ -x "$c" ] && BLENDER="$c" && break
  done
fi
[ -z "$BLENDER" ] && { echo "Blender not found: set BLENDER=/path/to/blender" >&2; exit 1; }
exec "$BLENDER" --factory-startup "$@"
