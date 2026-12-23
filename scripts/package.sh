#!/bin/bash
# Builds the packages for one distro in a container, into dist/:
#
#   scripts/package.sh fedora44      three noarch .rpm files
#   scripts/package.sh debian13      three all-architecture .deb files
#   scripts/package.sh ubuntu26.04   the same, for Ubuntu
#
# The three are nautilus-pillars, nautilus-split and the engine they share.
# The version comes from VERSION. Needs podman.
set -euo pipefail
cd "$(dirname "$0")/.."

case ${1:-} in
    fedora44) image=registry.fedoraproject.org/fedora:44 build=rpm ;;
    debian13) image=docker.io/library/debian:trixie build=deb ;;
    ubuntu26.04) image=docker.io/library/ubuntu:26.04 build=deb ;;
    *) echo "Usage: scripts/package.sh fedora44|debian13|ubuntu26.04" >&2; exit 2 ;;
esac

mkdir -p dist
podman run --rm --security-opt label=disable -v "$PWD":/src:ro -v "$PWD/dist":/dist \
    "$image" bash "/src/packaging/build-$build.sh" "$1"
ls -l dist
