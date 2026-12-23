#!/bin/bash
# Installs (or removes) Nautilus Pillars and Nautilus Split for the current
# user. Run it from a copy of the repository, or straight from the web:
#
#   curl -fsSL https://raw.githubusercontent.com/aersuite/aer-extensions/main/install.sh | bash
#   curl -fsSL https://raw.githubusercontent.com/aersuite/aer-extensions/main/install.sh | bash -s -- pillars
#
# AER_EXTENSIONS_URL changes where a web install downloads its files from.
set -euo pipefail

usage() {
    cat <<'EOF'
Usage: install.sh [pillars] [split] [options]

  pillars        column view with a preview (Ctrl+3)
  split          split view (F3)
                 With neither named, both are installed.

  --uninstall    remove the ones named, or both and their saved settings
  --restart      restart Files without asking
  --no-restart   do not restart Files, and do not ask
  --no-deps      do not install system packages
  --remove-old   remove the older nautilus-panes extension without asking
EOF
}

BASE_URL=${AER_EXTENSIONS_URL:-https://raw.githubusercontent.com/aersuite/aer-extensions/main}
ENGINE=nautilus_aer_engine.py
OLD=nautilus_panes.py
TESTED_MAJORS="48 50 51"
DEST_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/nautilus-python/extensions"
SYSTEM_DIR=/usr/share/nautilus-python/extensions
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
CACHE_HOME="${XDG_CACHE_HOME:-$HOME/.cache}"

say() { printf '%s\n' "$*"; }
warn() { printf 'Warning: %s\n' "$*" >&2; }
die() { printf 'Error: %s\n' "$*" >&2; exit 1; }

# Asks on the terminal, because standard input is this script in a web
# install. Without a terminal the answer is no.
ask() {
    local answer=
    { : </dev/tty; } 2>/dev/null || return 1
    read -r -p "$1 [y/N] " answer </dev/tty || return 1
    [[ $answer == [yY]* ]]
}

as_root() {
    if [ "$(id -u)" = 0 ]; then
        "$@" </dev/null
    elif command -v pkexec >/dev/null; then
        pkexec "$@" </dev/null
    else
        warn "pkexec was not found. As root, run: $*"
        return 1
    fi
}

maybe_restart() {
    if ! pgrep -x nautilus >/dev/null 2>&1; then
        say "Files will load the change the next time it opens."
        return
    fi
    if [ "$restart" = ask ]; then
        if ask "Restart Files now to load the change? Open Files windows will close."; then
            restart=yes
        fi
    fi
    if [ "$restart" = yes ]; then
        nautilus -q >/dev/null 2>&1 </dev/null || true
        say "Files was closed; it will load the change when you next open it."
    else
        say "Restart Files to load the change:  nautilus -q"
    fi
}

# Removes one extension file and its compiled copy.
remove_module() {
    local file=${1:?}
    rm -f "${DEST_DIR:?}/${file:?}" "${DEST_DIR:?}/__pycache__/${file%.py}".*.pyc
}

do_uninstall() {
    local feature
    for feature in "${features[@]}"; do
        remove_module "nautilus_$feature.py"
        say "Removed Nautilus ${feature^}."
    done
    if [ ! -e "$DEST_DIR/nautilus_pillars.py" ] && [ ! -e "$DEST_DIR/nautilus_split.py" ]; then
        remove_module "$ENGINE"
        rm -rf "${CONFIG_HOME:?}/aer-extensions" "${CACHE_HOME:?}/aer-extensions"
    fi
    say "System packages, such as the one that lets Files run Python extensions, were left in place."
    maybe_restart
}

# --- system packages -------------------------------------------------------
# "required" is what Files needs to load the extensions. "optional" is what the
# Pillars preview reads photo, media and PDF details with.

missing_from() {  # missing_from "<check command>" package...
    local check=$1 pkg
    shift
    for pkg in "$@"; do $check "$pkg" >/dev/null 2>&1 || printf '%s\n' "$pkg"; done
}

deb_installed() { [ "$(dpkg-query -W -f '${db:Status-Status}' "$1" 2>/dev/null)" = installed ]; }

install_deps() {
    local required=() optional=() check install=() refresh=() id=
    [ -r /etc/os-release ] && id=$(. /etc/os-release && printf '%s' "${ID:-}")
    if [ -e /run/ostree-booted ]; then
        rpm -q nautilus-python >/dev/null 2>&1 ||
            die "this system installs packages with rpm-ostree. Run 'rpm-ostree install nautilus-python', reboot, and run this again."
        return 0
    elif command -v dnf >/dev/null; then
        required=(nautilus-python)
        optional=(libgexiv2 poppler-glib gstreamer1-plugins-base)
        check="rpm -q"
        install=(dnf install -y)
        # Other repositories only slow this down, and a broken one would stop it.
        [ "$id" != fedora ] || install+=(--disablerepo='*' --enablerepo=fedora --enablerepo=updates)
    elif command -v apt-get >/dev/null; then
        required=(python3-nautilus gir1.2-gtk-4.0 gir1.2-adw-1)
        optional=(gir1.2-gexiv2-0.10 gir1.2-poppler-0.18 gir1.2-gst-plugins-base-1.0)
        check=deb_installed
        install=(apt-get install -y)
        refresh=(apt-get update)
    elif command -v pacman >/dev/null; then
        required=(nautilus-python)
        optional=(gexiv2 poppler-glib gst-plugins-base-libs)
        check="pacman -Q"
        install=(pacman -S --needed --noconfirm)
    else
        warn "this script does not know your package manager. Install these yourself:"
        warn "  nautilus-python (needed; also called python3-nautilus)"
        warn "  the GObject introspection files of GExiv2, Poppler and GStreamer (optional, for the preview)"
        return 0
    fi

    [ "$want_pillars" = yes ] || optional=()
    local need want
    mapfile -t need < <(missing_from "$check" "${required[@]}")
    mapfile -t want < <(missing_from "$check" "${optional[@]}")
    [ ${#need[@]} -gt 0 ] || [ ${#want[@]} -gt 0 ] || return 0

    say "Installing system packages: ${need[*]} ${want[*]}"
    [ "$(id -u)" = 0 ] || say "(You will be asked for your password.)"
    # One command, so one password.
    if [ ${#refresh[@]} -gt 0 ]; then
        as_root sh -c "${refresh[*]}; exec ${install[*]} ${need[*]} ${want[*]}" && return 0
    else
        as_root "${install[@]}" "${need[@]}" "${want[@]}" && return 0
    fi
    [ ${#need[@]} -eq 0 ] ||
        die "could not install the system packages. Install ${need[*]} and run this script again."
    warn "could not install ${want[*]}; the preview will show fewer details."
}

# --- the extensions --------------------------------------------------------

handle_old() {
    [ -e "$DEST_DIR/$OLD" ] || return 0
    say "The older nautilus-panes extension is installed. It clashes with these two,"
    say "which stay off while it is there. Its column view setting is kept."
    if [ "$remove_old" = yes ] || ask "Remove nautilus-panes?"; then
        local old_state="$CONFIG_HOME/nautilus-panes/state.json"
        local new_state="$CONFIG_HOME/aer-extensions/state.json"
        if [ -f "$old_state" ] && [ ! -e "$new_state" ]; then
            mkdir -p "${new_state%/*}"
            cp "$old_state" "$new_state"
        fi
        remove_module "$OLD"
        say "Removed $DEST_DIR/$OLD"
    else
        warn "nautilus-panes was left in place, so Pillars and Split will stay off."
        warn "Run this again with --remove-old to replace it."
    fi
}

do_install() {
    command -v nautilus >/dev/null || die "GNOME Files (nautilus) is not installed."
    command -v python3 >/dev/null || die "python3 is not installed."

    local version major
    version=$(nautilus --version 2>/dev/null </dev/null | grep -oE '[0-9]+(\.[0-9]+)*' | head -1 || true)
    major=${version%%.*}
    if [ -n "$major" ] && [[ " $TESTED_MAJORS " != *" $major "* ]]; then
        warn "this was tested with Files ${TESTED_MAJORS// / and } and you have Files $version."
        warn "If something does not fit, the extensions switch themselves off and Files runs as usual."
    fi

    [ "$deps" = no ] || install_deps

    # Gather every file first, so a failed download changes nothing.
    local files=("$ENGINE") feature file here=
    for feature in "${features[@]}"; do files+=("nautilus_$feature.py"); done
    staging=$(mktemp -d)
    trap 'rm -rf "${staging:?}"' EXIT
    if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
        here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
        [ -f "$here/$ENGINE" ] || here=
    fi
    for file in "${files[@]}"; do
        if [ -n "$here" ]; then
            cp "$here/$file" "$staging/$file"
        elif command -v curl >/dev/null; then
            curl -fsSL "$BASE_URL/$file" -o "$staging/$file" </dev/null || die "could not download $BASE_URL/$file"
        elif command -v wget >/dev/null; then
            wget -qO "$staging/$file" "$BASE_URL/$file" </dev/null || die "could not download $BASE_URL/$file"
        else
            die "curl or wget is needed to download the extensions."
        fi
        python3 -I -c 'import sys; compile(open(sys.argv[1], encoding="utf-8").read(), sys.argv[1], "exec")' \
            "$staging/$file" 2>/dev/null || die "$file is damaged; nothing was installed."
    done

    handle_old
    mkdir -p "$DEST_DIR"
    for file in "${files[@]}"; do
        # Copy next to the target, then rename, so Files never sees half a file.
        install -m 644 "$staging/$file" "$DEST_DIR/$file.tmp"
        mv -f "$DEST_DIR/$file.tmp" "$DEST_DIR/$file"
    done
    for feature in "${features[@]}"; do say "Installed Nautilus ${feature^} in $DEST_DIR"; done
    if [ -e "$SYSTEM_DIR/$ENGINE" ]; then
        warn "the packaged version is installed too. Files uses the copy in your home folder,"
        warn "so package updates will not reach it. To go back to the packages, run this with --uninstall."
    fi

    # The preview reads file details by running the engine file on its own.
    if [ "$want_pillars" = yes ]; then
        local out
        out=$(timeout 20 python3 -I "$DEST_DIR/$ENGINE" --details image /dev/null file:///dev/null 0 2>/dev/null </dev/null || true)
        [ "$out" = "[]" ] ||
            warn "the preview helper did not run; previews will show only dates and sizes."
    fi
    maybe_restart
}

main() {
    mode=install restart=ask deps=yes remove_old=no want_pillars=no
    features=()
    local arg
    for arg in "$@"; do
        case "$arg" in
            pillars|split) [[ " ${features[*]} " == *" $arg "* ]] || features+=("$arg") ;;
            --uninstall) mode=uninstall ;;
            --restart) restart=yes ;;
            --no-restart) restart=no ;;
            --no-deps) deps=no ;;
            --remove-old) remove_old=yes ;;
            -h|--help) usage; exit 0 ;;
            *) echo "Unknown option: $arg" >&2; usage >&2; exit 2 ;;
        esac
    done
    [ ${#features[@]} -gt 0 ] || features=(pillars split)
    [[ " ${features[*]} " != *" pillars "* ]] || want_pillars=yes
    "do_$mode"
}

# Last line on purpose: a download cut short runs nothing.
main "$@"
