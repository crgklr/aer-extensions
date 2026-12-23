# nautilus-panes

Column view (Finder-style Miller columns) and split view (Dolphin-style) for
GNOME Files, as a single-file nautilus-python extension.

| Feature     | Toolbar button      | Shortcut |
|-------------|---------------------|----------|
| Column view | three-column icon   | Ctrl+3 (Ctrl+1 / Ctrl+2 go back to list / grid) |
| Split view  | two-pane icon       | F3 |

Column view: click a folder to open it in the next column, click a file to
see a preview. Right / Enter / double-click steps into the next column, Left
steps back. Drag a column's right edge to resize it. Column view is
remembered for new tabs and windows.

The preview lists the file's details the way Finder does: created, modified,
last opened, and for local files what is inside them (photo size and camera
settings; video and audio length, codecs and tags; PDF pages, title and
author). Those come from a short-lived helper process (this same file run
with `--details`), so a slow or damaged file never stalls or crashes Files.
Optional libraries, all in a stock Fedora Workstation: GExiv2 (camera
details), GStreamer (audio and video), Poppler (PDFs).

Split view: the pane with focus drives the toolbar, path bar and sidebar.
F3 again closes the split and keeps the pane you were in. Each pane can be in
column view on its own.

## Install

    git clone https://github.com/aersuite/aer-extensions.git
    cd nautilus-panes
    ./install.sh

The installer copies `nautilus_panes.py` to
`~/.local/share/nautilus-python/extensions/`, installs any missing Fedora
packages (`nautilus-python`, plus `libgexiv2`, `poppler-glib` and
`gstreamer1-plugins-base` for preview details; GNOME asks for your password),
checks that the preview helper runs, and offers to restart Files. On other
distributions it tells you what to install instead.

| Command | Does |
|---------|------|
| `./install.sh` | install or update |
| `./install.sh --restart` | install and restart Files without asking |
| `./install.sh --no-deps` | skip system packages |
| `./install.sh --uninstall` | remove the extension and its saved settings |

To update, `git pull` and run `./install.sh` again.

## Updates

The extension lives in your home folder and `nautilus-python` is a normal
Fedora package, so system and Files updates do not remove it.

Files has no API for adding views, so the extension works from inside the
Files process and relies on Files internals (written against Files 50). A
major Files release can change those. Every hook is guarded: if something no
longer fits, the extension steps aside and Files runs as stock. After a major
upgrade, run the tests below to see what needs adjusting.

Known side effect: each time focus moves to a second pane or a later column,
Files logs two harmless `Adwaita-CRITICAL ... adw_tab_view` lines to the
journal.

## Tests

The tests run Files in a container under Xvfb, off your desktop:

    podman build -t nautilus-panes-test -f test/Containerfile test
    podman run --rm -v "$PWD":/ext:Z nautilus-panes-test /ext/test/run.sh t10.py 45

Screenshots land in `test/out/`. Set `NAUTILUS_PANES_DEBUG=1` for logging.
