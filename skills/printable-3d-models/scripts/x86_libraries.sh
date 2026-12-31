#!/usr/bin/env bash
# x86-64 libraries in a folder of their own, so that an ARM machine can run the x86-64 slicer under qemu.
# Used by setup.sh. Usage: bash x86_libraries.sh FOLDER (about 550 MB)
set -u
ROOT="$1"; A="$ROOT/.apt"; mkdir -p "$A/lists/partial" "$A/cache/archives/partial" "$A/etc" ; : > "$A/status"
. /etc/os-release; C=${VERSION_CODENAME:-noble}
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] http://archive.ubuntu.com/ubuntu $C main universe" > "$A/sources.list"
O="-o APT::Architecture=amd64 -o APT::Architectures=amd64 -o Dir::State::lists=$A/lists -o Dir::State::status=$A/status -o Dir::Cache=$A/cache -o Dir::Etc::sourcelist=$A/sources.list -o Dir::Etc::sourceparts=- -o Dir::Etc::parts=- -o APT::Install-Recommends=false -o APT::Sandbox::User=root"
apt-get $O update -qq && apt-get $O install -y -qq --download-only libc6 libstdc++6 libwebkit2gtk-4.1-0 libgl1 libegl1 libglu1-mesa libosmesa6 libgtk-3-0t64 zlib1g || exit 1
for d in "$A"/cache/archives/*.deb; do dpkg-deb -x "$d" "$ROOT"; done; rm -rf "$A"
for l in lib lib64 bin sbin; do [ -e "$ROOT/$l" ] || ln -s "usr/$l" "$ROOT/$l"; done
