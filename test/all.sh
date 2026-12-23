#!/bin/bash
# Builds the test image for one distro and runs every combination off your
# desktop. Runs on the host. Screenshots land in test/out/.
#
#   test/all.sh fedora44|debian13|ubuntu26.04|arch
set -uo pipefail
cd "$(dirname "$0")/.."
distro=${1:?which distro}
image=localhost/aer-ext-test:$distro
podman image exists "$image" || podman build -t "$image" -f "test/Containerfile.$distro" test || exit 1
mkdir -p test/out
bad=0
try() {  # try <name> [VAR=value...] -- command...
    local name=$1 env=() log
    shift
    while [ "$1" != -- ]; do env+=(-e "$1"); shift; done
    shift
    log="test/out/$distro-$name.log"
    if podman run --rm --userns=keep-id --memory 2g -v "$PWD":/ext:z -e SHOT="$distro-$name" \
        "${env[@]}" "$image" "$@" >"$log" 2>&1; then
        echo "PASS $distro $name: $(grep '^RESULT' "$log")"
    else
        echo "FAIL $distro $name, see $log"
        grep -E '^(RESULT|FAIL)' "$log"
        bad=1
    fi
}
podman run --rm --userns=keep-id "$image" bash -c 'nautilus --version'
try installer -- /ext/test/installer.sh
try both EXT="pillars split" -- /ext/test/run.sh checks.py 60
try pillars EXT=pillars -- /ext/test/run.sh checks.py 60
try split EXT=split -- /ext/test/run.sh checks.py 60
try old EXT="pillars split" OLD=1 -- /ext/test/run.sh checks.py 60
try web EXT="pillars split" INSTALL=web -- /ext/test/run.sh checks.py 60
exit $bad
