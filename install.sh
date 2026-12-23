#!/bin/bash
# Installs (or removes) nautilus-panes for the current user.
#
#   ./install.sh               install or update, then offer to restart Files
#   ./install.sh --restart     install and restart Files without asking
#   ./install.sh --no-deps     do not install system packages
#   ./install.sh --uninstall   remove the extension and its saved settings
#
# Needs GNOME Files with nautilus-python. On Fedora the script installs any
# missing packages itself (GNOME asks for your password); elsewhere it says
# which ones to install.
set -euo pipefail

NAME=nautilus_panes.py
HERE=$(cd "$(dirname "$0")" && pwd)
SOURCE="$HERE/$NAME"
DEST_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/nautilus-python/extensions"
DEST="$DEST_DIR/$NAME"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/nautilus-panes"
CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/nautilus-panes"
TESTED_MAJOR=50

# Fedora packages: the one Files needs to load Python extensions, then the
# libraries the preview reads file details with (all optional).
REQUIRED_PKGS=(nautilus-python)
OPTIONAL_PKGS=(libgexiv2 poppler-glib gstreamer1-plugins-base)

mode=install
restart=ask
deps=yes
for arg in "$@"; do
    case "$arg" in
        --uninstall) mode=uninstall ;;
        --restart) restart=yes ;;
        --no-restart) restart=no ;;
        --no-deps) deps=no ;;
        -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unknown option: $arg (see --help)" >&2; exit 2 ;;
    esac
done

say() { printf '%s\n' "$*"; }
warn() { printf 'Warning: %s\n' "$*" >&2; }
die() { printf 'Error: %s\n' "$*" >&2; exit 1; }

files_running() { pgrep -x nautilus >/dev/null 2>&1; }

maybe_restart() {
    files_running || { say "Files will load the change the next time it opens."; return; }
    if [ "$restart" = ask ]; then
        if [ -t 0 ]; then
            read -r -p "Restart Files now to load the change? Open Files windows will close. [y/N] " answer
            case "$answer" in [yY]*) restart=yes ;; *) restart=no ;; esac
        else
            restart=no
        fi
    fi
    if [ "$restart" = yes ]; then
        nautilus -q >/dev/null 2>&1 || true
        say "Files restarted; it will load the change when you next open it."
    else
        say "Restart Files to load the change:  nautilus -q"
    fi
}

do_uninstall() {
    rm -f "$DEST" "$DEST_DIR"/__pycache__/nautilus_panes.*.pyc
    rm -rf "$CONFIG_DIR" "$CACHE_DIR"
    say "Removed nautilus-panes. (System packages such as nautilus-python were left in place.)"
    maybe_restart
}

install_deps() {
    if ! command -v rpm >/dev/null || ! command -v dnf >/dev/null; then
        if [ ! -e /usr/lib64/nautilus/extensions-4/libnautilus-python.so ] &&
           [ ! -e /usr/lib/nautilus/extensions-4/libnautilus-python.so ] &&
           ! compgen -G "/usr/lib/*/nautilus/extensions-4/libnautilus-python.so" >/dev/null; then
            warn "nautilus-python does not look installed. Install it with your package manager"
            warn "(Debian/Ubuntu: python3-nautilus), then run this script again."
        fi
        return
    fi
    local missing=() optional=() pkg
    for pkg in "${REQUIRED_PKGS[@]}"; do rpm -q "$pkg" >/dev/null 2>&1 || missing+=("$pkg"); done
    for pkg in "${OPTIONAL_PKGS[@]}"; do rpm -q "$pkg" >/dev/null 2>&1 || optional+=("$pkg"); done
    [ ${#missing[@]} -eq 0 ] && [ ${#optional[@]} -eq 0 ] && return
    say "Installing system packages: ${missing[*]} ${optional[*]}"
    say "(GNOME will ask for your password.)"
    if ! pkexec dnf install -y --disablerepo='*' --enablerepo=fedora --enablerepo=updates \
            "${missing[@]}" "${optional[@]}"; then
        [ ${#missing[@]} -eq 0 ] || die "could not install ${missing[*]}; install it and run this script again."
        warn "could not install ${optional[*]}; the preview will show fewer details."
    fi
}

do_install() {
    [ -f "$SOURCE" ] || die "$NAME not found next to this script."
    command -v nautilus >/dev/null || die "GNOME Files (nautilus) is not installed."
    command -v python3 >/dev/null || die "python3 is not installed."

    local version major
    version=$(nautilus --version 2>/dev/null | grep -oE '[0-9]+(\.[0-9]+)*' | head -1 || true)
    major=${version%%.*}
    if [ -n "$major" ] && [ "$major" != "$TESTED_MAJOR" ]; then
        warn "this was built for Files $TESTED_MAJOR and you have Files $version."
        warn "If Files' insides changed, the extension switches itself off and Files runs as usual."
    fi

    if [ "$deps" = yes ]; then install_deps; fi

    python3 -m py_compile "$SOURCE" 2>/dev/null || die "$NAME has a syntax error; not installing."
    mkdir -p "$DEST_DIR"
    cp "$SOURCE" "$DEST.tmp"
    mv -f "$DEST.tmp" "$DEST"
    rm -f "$DEST_DIR"/__pycache__/nautilus_panes.*.pyc
    say "Installed $DEST"

    # The preview's detail helper is this same file run on its own; check it
    # starts and prints a result.
    if out=$(timeout 20 python3 -I "$DEST" --details image /dev/null file:///dev/null 0 2>/dev/null) &&
       [ "$out" = "[]" ]; then
        say "Preview detail helper: OK"
    else
        warn "the preview detail helper did not run; previews will show only dates and sizes."
    fi
    maybe_restart
}

"do_$mode"
