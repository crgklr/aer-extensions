#!/bin/bash
# Installs the packages from dist/ in a fresh container, as a person would, and
# runs checks.py: both, then each one alone, then neither. Runs on the host.
#
#   test/packages.sh fedora44|debian13|ubuntu26.04
set -uo pipefail
cd "$(dirname "$0")/.."
distro=${1:?which distro}
case $distro in
    fedora44) install="dnf install -y -q" remove="dnf remove -y -q" pattern="fc44.noarch.rpm" ;;
    *) install="apt-get install -y -qq" remove="apt-get purge -y -qq" pattern="~${distro}_all.deb" ;;
esac
name=aer-ext-pkgtest
podman run -d --rm --name $name --memory 2g --userns=keep-id -v "$PWD":/ext:z --user root \
    "aer-ext-test:$distro" sleep infinity >/dev/null
trap 'podman stop -t 1 $name >/dev/null' EXIT
as_root() { podman exec -u root -e DEBIAN_FRONTEND=noninteractive $name bash -c "$1"; }
checks() { podman exec -u tester -w /home/tester -e INSTALL=packages -e EXT="$1" -e SHOT="pkg-$distro-${1// /-}" $name /ext/test/run.sh checks.py 60 | grep -E '^(FAIL|RESULT|Files exit)|aer-ext'; }

bad=0
as_root "command -v apt-get >/dev/null && apt-get update -qq; $install /ext/dist/nautilus-*$pattern" || bad=1
as_root "ls -l /usr/share/nautilus-python/extensions"
echo "== both"; checks "pillars split" || bad=1
as_root "$remove nautilus-split" || bad=1
echo "== pillars only"; checks pillars || bad=1
as_root "$install /ext/dist/nautilus-split*$pattern && $remove nautilus-pillars" || bad=1
echo "== split only"; checks split || bad=1
as_root "$remove nautilus-aer-engine; ls -A /usr/share/nautilus-python/extensions" || bad=1
echo "== removed"; checks "" || bad=1
[ $bad = 0 ] && echo "PACKAGES OK: $distro" || echo "PACKAGES FAILED: $distro"
exit $bad
