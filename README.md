# Aer Extensions

Two extensions for GNOME Files. Install either one, or both.

| Extension | Adds | Toolbar button | Shortcut |
|-----------|------|----------------|----------|
| **Nautilus Pillars** | Finder-style columns with a preview | three columns | Ctrl+3 (Ctrl+1 / Ctrl+2 go back to list / grid) |
| **Nautilus Split** | Dolphin-style split view | two panes | F3 |

![Nautilus Pillars](docs/pillars.png)

**Pillars.** Click a folder to open it in the next column, click a file to see
a preview. Right, Enter or a double-click steps into the next column, Left
steps back. Drag a column's right edge to resize it. Files remembers column
view for new tabs and windows.

The preview lists a file's details: created, modified, last opened, and for
local files what is inside them (photo size and camera settings; video and
audio length, codecs and tags; PDF pages, title and author).

![Nautilus Split](docs/split.png)

**Split.** The pane with focus drives the toolbar, path bar and sidebar. F3
again closes the split and keeps the pane you were in. With Pillars installed
too, each pane can be in column view on its own.

## Install

    curl -fsSL https://raw.githubusercontent.com/aersuite/aer-extensions/main/install.sh | bash

For only one of them, name it:

    curl -fsSL https://raw.githubusercontent.com/aersuite/aer-extensions/main/install.sh | bash -s -- pillars
    curl -fsSL https://raw.githubusercontent.com/aersuite/aer-extensions/main/install.sh | bash -s -- split

Or clone this repository and run `./install.sh`, `./install.sh pillars` or
`./install.sh split`.

The extensions go in `~/.local/share/nautilus-python/extensions/`. The
installer adds missing system packages on Fedora, Debian, Ubuntu and Arch (you
are asked for your password), and on other systems tells you what to install.
Run it again to update.

| Option | Does |
|--------|------|
| `--uninstall` | removes the ones you name, or both and their saved settings |
| `--restart` / `--no-restart` | restarts Files, or not, without asking |
| `--no-deps` | skips system packages |
| `--remove-old` | removes the older nautilus-panes extension without asking |

Packages for Fedora 44, Debian 13 and Ubuntu 26.04 are attached to each
[release](https://github.com/aersuite/aer-extensions/releases):
`nautilus-pillars`, `nautilus-split`, and `nautilus-aer-engine`, which both
need. After installing packages, restart Files with `nautilus -q`.

### Coming from nautilus-panes

nautilus-panes was one extension that did both jobs. It clashes with these two,
so they stay off while it is installed. The installer offers to remove it and
keeps your column view setting.

## What it works with

| Files | Tested on |
|-------|-----------|
| 48 | Debian 13 |
| 50 | Fedora 44, Ubuntu 26.04 |
| 51 | Arch Linux |

Files has no way for an extension to add a view, so these work from inside the
Files process and rely on its internals, which a major Files release can
change. Every hook is guarded: if something does not fit, the extensions step
aside and Files runs as usual.

Known side effect: each time focus moves to a second pane or a later column,
Files writes two harmless `Adwaita-CRITICAL ... adw_tab_view` lines to the
journal.

## How it is put together

- `nautilus_aer_engine.py` does the work, and does nothing until asked.
- `nautilus_pillars.py` and `nautilus_split.py` each switch on one feature.

Details from inside a file are read by a short-lived helper process (the engine
file run with `--details`), so a slow or damaged file never stalls or crashes
Files. It uses GExiv2, GStreamer and Poppler when they are installed.

## Tests

The tests run Files in a container on a virtual display, off your desktop:

    test/all.sh fedora44        # or debian13, ubuntu26.04, arch
    scripts/package.sh fedora44 # build packages into dist/
    test/packages.sh fedora44   # install, check and remove those packages

Screenshots and logs land in `test/out/`. `AER_EXTENSIONS_DEBUG=1 nautilus`
turns on logging.

## License

GPL-3.0-or-later. Not affiliated with or endorsed by Apple, GNOME or KDE.
