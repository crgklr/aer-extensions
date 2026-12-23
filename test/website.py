"""Takes docs/pillars.png and docs/split.png. On the host:

  podman run --rm --userns=keep-id -v "$PWD":/ext:z \\
      --security-opt seccomp=unconfined --security-opt label=disable --security-opt unmask=ALL \\
      -e SETUP=/ext/test/samples.py \\
      -e GDK_SCALE=2 -e GSK_DEBUG=full-redraw -e SCREEN=2800x1640 \\
      localhost/aer-ext-test:fedora44 /ext/test/run.sh website.py

The security options let Files run its picture loader, which has a sandbox of its own.
"""
import os

exec(open("/ext/test/lib.py").read())
H = "file://" + os.path.expanduser("~")
win.set_default_size(1400, 820)
win.maximize()
win.set_size_request(1400, 820)


def pick(pane, i, name):
    model = pane.columns[i].model
    for k in range(model.get_n_items()):
        if file_uri(file_of(model.get_item(k))).endswith("/" + GLib.uri_escape_string(name, None, True)):
            model.select_item(k, True)
            return
    print("NOT FOUND", name)


def shoot(name):
    subprocess.run("import -window root png:- | magick - -shave 10x10 -strip /ext/docs/%s.png" % name, shell=True)


def tab():
    return hook.current_tab()


run([
    (500, lambda: sh("xdotool search --class nautilus | tail -1 | xargs xdotool windowfocus; xdotool mousemove 2790 1630")),
    (800, lambda: hook.set_columns(tab().left, True)),
    (1200, lambda: pick(tab().left, 0, "Pictures")),
    (1200, lambda: pick(tab().left, 1, "Mountains")),
    (1200, lambda: pick(tab().left, 2, "Ridge at dusk.jpg")),
    (800, lambda: tab().left.columns[2].focus()),
    (2500, lambda: shoot("pillars")),
    (100, lambda: hook.set_columns(tab().left, False)),
    (300, lambda: (slot_set_view(tab().slot, VIEW_LIST), slot_open(tab().slot, H + "/Documents"))),
    (1200, lambda: hook.toggle_split()),
    (1500, lambda: slot_open(tab().right.slot, H + "/Pictures/Mountains")),
    (1500, lambda: slot_set_view(tab().right.slot, VIEW_GRID)),
    (3000, lambda: shoot("split")),
])
