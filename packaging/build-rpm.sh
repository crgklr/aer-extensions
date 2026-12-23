#!/bin/bash
# Runs inside the Fedora container started by scripts/package.sh.
set -euo pipefail
command -v rpmbuild >/dev/null || dnf install -y -q --setopt=install_weak_deps=False rpm-build
top=$(mktemp -d)
rpmbuild -bb --quiet --define "_topdir $top" --define "source_dir /src" \
    --define "app_version $(cat /src/VERSION)" /src/packaging/aer-extensions.spec
cp "$top"/RPMS/noarch/*.rpm /dist/
