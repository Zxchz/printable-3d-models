#!/usr/bin/env bash
# Installs what the checks need. Safe to run again. Usage: bash setup.sh [--no-slicer]
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
PIP="python3 -m pip install -q --disable-pip-version-check"
MODS="import trimesh,manifold3d,shapely,scipy,networkx,lxml,rtree,build123d,vtk,PIL"
if ! python3 -c "$MODS" 2>/dev/null; then
  PKGS="trimesh manifold3d shapely scipy networkx lxml rtree pillow build123d vtk"
  $PIP $PKGS 2>/dev/null || $PIP --break-system-packages $PKGS 2>/dev/null || $PIP --user $PKGS
fi
python3 -c "$MODS" && echo "python: ready" || { echo "python: MISSING PACKAGES"; exit 1; }
[ "${1:-}" = "--no-slicer" ] && exit 0

# Bambu Studio's own Linux build, run from the command line. Pinned and checksummed.
# To move to a newer version, change VER, FILE and SHA together (the SHA is on the GitHub release).
VER=v02.09.02.65
FILE=BambuStudio_ubuntu24.04-v02.09.02.65-20261208142859.AppImage
SHA=7a94fed5e851157dd6ec18877a7657dd6d6407284c592736d3144555ed5bc04c
DIR="${SLICER_DIR:-$HOME/.cache/printable-3d-models/slicer}"
APP="$DIR/squashfs-root/AppRun"
if [ -n "${BAMBU_STUDIO:-}" ]; then echo "slicer: using BAMBU_STUDIO=$BAMBU_STUDIO"; exit 0; fi
ARCH="$(uname -s)-$(uname -m)"
case "$ARCH" in Linux-x86_64|Linux-aarch64|Linux-arm64) ;; *) echo "slicer: SKIPPED (this download is for Linux). Set BAMBU_STUDIO to an installed copy."; exit 0;; esac
SUDO=""; [ "$(id -u)" != 0 ] && SUDO="sudo -n"
if [ ! -x "$APP" ]; then
  mkdir -p "$DIR" && cd "$DIR" || exit 1
  curl -fsSL -m 600 -o app.AppImage "https://github.com/bambulab/BambuStudio/releases/download/$VER/$FILE" \
    || { echo "slicer: UNAVAILABLE (download refused). Run the other checks and say that nothing was sliced."; exit 0; }
  echo "$SHA  app.AppImage" | sha256sum -c --quiet --strict - || { rm -f app.AppImage; echo "slicer: BAD CHECKSUM, removed"; exit 1; }
  chmod +x app.AppImage
  if [ "$ARCH" = Linux-x86_64 ]; then ./app.AppImage --appimage-extract >/dev/null 2>&1
  else # an ARM machine can't run the file to unpack it, so find the squashfs image inside
    command -v unsquashfs >/dev/null || { $SUDO apt-get update -qq; $SUDO apt-get install -y -qq squashfs-tools; } >/dev/null 2>&1
    for OFF in $(grep -abo hsqs app.AppImage | cut -d: -f1); do
      unsquashfs -q -n -f -o "$OFF" -d squashfs-root app.AppImage >/dev/null 2>&1; [ -x "$APP" ] && break
    done
  fi
  rm -f app.AppImage
fi
if [ "$ARCH" != Linux-x86_64 ]; then # Bambu has no ARM Linux build, so run the x86-64 one under qemu. Slower, same result.
  RUN="$DIR/run.sh"; ROOT="$DIR/x86root"
  if ! "$RUN" --help 2>/dev/null | grep -q BambuStudio; then
    { $SUDO apt-get update -qq; $SUDO apt-get install -y -qq qemu-user-static; } >/dev/null 2>&1
    bash "$HERE/x86_libraries.sh" "$ROOT" >/dev/null 2>&1
    B="$DIR/squashfs-root/bin"
    printf '#!/bin/bash\nexport LC_ALL=C\nexec qemu-x86_64-static -L "%s" -E LD_LIBRARY_PATH="%s" "%s/bambu-studio" "$@"\n' "$ROOT" "$B:$ROOT/usr/lib/x86_64-linux-gnu" "$B" > "$RUN"; chmod +x "$RUN"
  fi
  "$RUN" --help 2>/dev/null | grep -q BambuStudio && echo "slicer: ready (emulated, so allow a minute or more per part)" \
    || echo "slicer: WON'T START under emulation. Run the other checks and say that nothing was sliced."
  exit 0
fi
if ! "$APP" --help 2>/dev/null | grep -q BambuStudio; then
  $SUDO apt-get update -qq >/dev/null 2>&1
  $SUDO apt-get install -y -qq libwebkit2gtk-4.1-0 libgl1 libegl1 libglu1-mesa >/dev/null 2>&1
fi
"$APP" --help 2>/dev/null | grep -q BambuStudio && echo "slicer: ready" \
  || echo "slicer: WON'T START. Run the other checks and say that nothing was sliced."
