#!/bin/sh
# Runs inside the test container: Files under Xvfb with the extension loaded.
mkdir -p ~/.local/share/nautilus-python/extensions
cp /ext/nautilus_panes.py ~/.local/share/nautilus-python/extensions/
mkdir -p ~/Documents/Projects/Alpha/src ~/Documents/Projects/Beta ~/Documents/Letters ~/Pictures ~/Music ~/Empty
for f in a b c; do echo "hello $f" > ~/Documents/Projects/Alpha/$f.txt; done
echo "main" > ~/Documents/Projects/Alpha/src/main.c
echo "note" > ~/Documents/notes.txt
cp /usr/share/icons/Adwaita/symbolic/actions/view-dual-symbolic.svg ~/Pictures/ 2>/dev/null
Xvfb :9 -screen 0 1500x900x24 >/dev/null 2>&1 &
sleep 1
export DISPLAY=:9 GDK_BACKEND=x11 GSK_RENDERER=cairo NAUTILUS_PANES_DEBUG=1 NAUTILUS_PANES_TEST=/ext/test/$1 GTK_A11Y=none
timeout ${2:-25} dbus-run-session -- nautilus "$HOME" >/tmp/log 2>&1
grep -v -E 'Tracker|localsearch|portal|dconf|Gdk-WARNING' /tmp/log
kill -9 -1
