#!/bin/bash
# Runs inside a test container: installs the extensions, then runs one test
# script inside Files under Xvfb.
#
#   run.sh <script in test/> [seconds]
#
#   EXT="pillars split"   which to install, and what checks.py expects to find
#   INSTALL=script        script: install.sh, web: install.sh through curl from
#                         a local server, packages: they are already installed
#   OLD=1                 put the older nautilus-panes in place as well
EXT=${EXT-pillars split}
export AER_TEST=/ext/test/$1 EXT
dest=~/.local/share/nautilus-python/extensions
mkdir -p "$dest" /ext/test/out
[ -z "$OLD" ] || cp "${OLD_FILE:-/ext/test/old/nautilus_panes.py}" "$dest/nautilus_panes.py"
case ${INSTALL:-script} in
    script) /ext/install.sh $EXT --no-deps || exit 1 ;;
    web)
        (cd /ext && exec python3 -m http.server 8000 --bind 127.0.0.1) >/dev/null 2>&1 &
        sleep 1
        curl -fsS http://127.0.0.1:8000/install.sh |
            AER_EXTENSIONS_URL=http://127.0.0.1:8000 bash -s -- $EXT --no-deps || exit 1 ;;
esac
cp /ext/test/driver.py "$dest/aer_test_driver.py"
ls "$dest"

# Ordinary sample folders.
mkdir -p ~/Documents/Projects/Alpha/src ~/Documents/Projects/Beta ~/Documents/Letters ~/Pictures ~/Music ~/Empty
for f in a b c; do echo "hello $f" > ~/Documents/Projects/Alpha/$f.txt; done
echo "main" > ~/Documents/Projects/Alpha/src/main.c
echo "note" > ~/Documents/notes.txt
convert -size 640x400 gradient:skyblue-seagreen ~/Pictures/hills.png 2>/dev/null ||
    magick -size 640x400 gradient:skyblue-seagreen ~/Pictures/hills.png
[ ! -x "$SETUP" ] || "$SETUP"

Xvfb :9 -screen 0 "${SCREEN:-1500x900}x24" >/dev/null 2>&1 &
sleep 1
export DISPLAY=:9 GDK_BACKEND=x11 GSK_RENDERER=cairo AER_EXTENSIONS_DEBUG=1 GTK_A11Y=none LANG=C.UTF-8
timeout "${2:-45}" dbus-run-session -- nautilus --new-window "$HOME" >/tmp/log 2>&1
echo "Files exit code $?"
grep -v -E 'Tracker|localsearch|portal|dconf|Gdk-WARNING|dbus-daemon|GVFS|MESA|wsdd|WARNING \*\*: .*(Avahi|dns-sd|recently-used)|connection to the bus|^$' /tmp/log
grep -q '^RESULT PASS' /tmp/log
code=$?
kill $(jobs -p) 2>/dev/null
exit $code
