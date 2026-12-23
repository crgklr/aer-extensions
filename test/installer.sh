#!/bin/bash
# Runs inside a test container: checks what install.sh leaves on disk, run from
# the repository and piped from a local web server.
cd ~ || exit 1
dest=~/.local/share/nautilus-python/extensions
bad=0
ok() { if "${@:2}"; then echo "ok   $1"; else echo "FAIL $1"; bad=1; fi; }
have() { [ "$(cd "$dest" 2>/dev/null && ls -- *.py 2>/dev/null | tr '\n' ' ')" = "$1" ] || { ls "$dest"; false; }; }
gone() { [ ! -e "$1" ]; }
web() { curl -fsS http://127.0.0.1:8000/install.sh | AER_EXTENSIONS_URL=${url:-http://127.0.0.1:8000} bash -s -- "$@"; }
old() { mkdir -p "$dest" ~/.config/nautilus-panes; echo '{"columns": true}' > ~/.config/nautilus-panes/state.json; cp /ext/test/old/nautilus_panes.py "$dest/"; }
# Runs a command on a terminal of its own and types one line into it.
answer() {
    python3 - "$@" <<'EOF'
import os, pty, sys
pid, fd = pty.fork()
if pid == 0:
    os.execvp("bash", ["bash", "-c", sys.argv[2]])
seen = b""
try:
    while True:
        data = os.read(fd, 1024)
        if not data:
            break
        seen += data
        if b"[y/N]" in seen:
            os.write(fd, sys.argv[1].encode() + b"\n")
            seen = b""
except OSError:
    pass
os.waitpid(pid, 0)
EOF
}
ALL="nautilus_aer_engine.py nautilus_pillars.py nautilus_split.py "
(cd /ext && exec python3 -m http.server 8000 --bind 127.0.0.1) >/dev/null 2>&1 &
sleep 1

for how in /ext/install.sh web; do
    echo "== $how"
    $how --no-deps; ok "both by default" have "$ALL"
    $how --uninstall pillars; ok "uninstall one keeps the other" have "nautilus_aer_engine.py nautilus_split.py "
    $how pillars --no-deps; ok "installing one keeps the other" have "$ALL"
    mkdir -p ~/.config/aer-extensions && echo '{}' > ~/.config/aer-extensions/state.json
    $how --uninstall; ok "uninstall removes everything" have ""
    ok "and the settings" gone ~/.config/aer-extensions
    $how split --no-deps; ok "split only" have "nautilus_aer_engine.py nautilus_split.py "
    $how --uninstall split; ok "last one out removes the engine" have ""
    old
    setsid -w bash -c "$(declare -f web); $how --no-deps" </dev/null; ok "old one stays without a terminal to ask on" have "nautilus_aer_engine.py nautilus_panes.py nautilus_pillars.py nautilus_split.py "
    answer y "$(declare -f web); $how --no-deps"; ok "old one removed after a yes" have "$ALL"
    ok "its setting came along" grep -q true ~/.config/aer-extensions/state.json
    ok "its own settings file is untouched" test -e ~/.config/nautilus-panes/state.json
    $how --uninstall; old
    $how --no-deps --remove-old; ok "--remove-old does not ask" have "$ALL"
    $how --uninstall
done
echo "== failures"
url=http://127.0.0.1:8000/missing web --no-deps; ok "a failed download fails" test $? != 0
ok "and installs nothing" have ""
/ext/install.sh --nonsense; ok "unknown option refused" test $? = 2
kill %1
[ $bad = 0 ] && echo "RESULT PASS installer" || echo "RESULT FAIL installer"
exit $bad
