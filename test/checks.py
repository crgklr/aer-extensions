"""Presses the real keys and checks what each installed extension should, and
should not, do. EXT says which are expected to be working (may be empty)."""
import os

EXPECT = set(os.environ["EXT"].split()) if not os.environ.get("OLD") else set()
H = "file://" + os.path.expanduser("~")
OUT = "/ext/test/out/" + os.environ.get("SHOT", "check") + "-"
failed = []
passed = 0


def check(name, got, want=True):
    global passed
    if got == want:
        passed += 1
    else:
        failed.append(name)
    print("ok  " if got == want else "FAIL", name, "" if got == want else "got %r want %r" % (got, want), flush=True)


import subprocess


def sh(cmd):
    subprocess.Popen(cmd, shell=True)


def shot(name):
    subprocess.run("import -window root %s%s.png" % (OUT, name), shell=True)


def widgets(root):
    child = root.get_first_child()
    while child is not None:
        yield child
        yield from widgets(child)
        child = child.get_next_sibling()


from gi.repository import Gtk, GLib  # noqa: E402

F3 = "xdotool key 69"
win = app.get_windows()[0]


def icons():
    names = [w.get_icon_name() for w in widgets(win) if isinstance(w, Gtk.ToggleButton)]
    return {n for n in names if n and n.startswith("aer-")}


def hook():
    return HOOKS[win]


def tab():
    return hook().current_tab()


def names(pane):
    return [(slot_location_uri(c.slot) or "?").rsplit("/", 1)[-1] for c in pane.columns[:pane.visible]]


def select(column, name):
    m = column.model
    for i in range(m.get_n_items()):
        if file_uri(file_of(m.get_item(i))).endswith("/" + name):
            m.select_item(i, True)
            return
    check("found " + name, False)


def labels(widget):
    return [w.get_label() for w in widgets(widget) if isinstance(w, Gtk.Label)]


def finish():
    print("RESULT", "FAIL " + ", ".join(failed) if failed else "PASS %d checks" % passed, flush=True)
    app.quit()


def run(steps):
    steps = list(steps)

    def nxt():
        if not steps:
            finish()
            return
        delay, fn = steps.pop(0)

        def go():
            try:
                fn()
            except Exception as e:
                import traceback
                traceback.print_exc()
                check("step at line %d (%s)" % (fn.__code__.co_firstlineno, e), False)
            nxt()
            return False

        GLib.timeout_add(delay, go)

    nxt()


want_icons = {"aer-%s-symbolic" % f for f in EXPECT}
steps = [
    (300, lambda: sh("xdotool search --class nautilus | tail -1 | xargs xdotool windowfocus")),
    (500, lambda: (check("toolbar buttons", icons(), want_icons), shot("start"), sh("xdotool key ctrl+3"))),
]
if not EXPECT:
    steps += [
        (1000, lambda: check("window left alone", len(globals().get("HOOKS", {})), 0)),
        (0, lambda: sh(F3)),
        (1500, lambda: (check("still stock", any(isinstance(w, Gtk.Paned) for w in widgets(win)), False), shot("off"))),
    ]
elif "pillars" not in EXPECT:
    steps += [(1000, lambda: check("Ctrl+3 does nothing", tab().left.column_mode, False))]
else:
    steps += [
        (1000, lambda: (check("Ctrl+3 turns columns on", tab().left.column_mode),
                        check("pillars button lit", hook().columns_button.get_active()),
                        select(tab().left.columns[0], "Documents"))),
        (1000, lambda: select(tab().left.columns[1], "Projects")),
        (1000, lambda: select(tab().left.columns[2], "Alpha")),
        (1000, lambda: select(tab().left.columns[3], "a.txt")),
        (1200, lambda: (check("four columns", names(tab().left)[1:], ["Documents", "Projects", "Alpha"]),
                        check("preview shown", tab().left.preview.get_visible()),
                        check("preview names the file", tab().left.preview.name.get_text(), "a.txt"),
                        shot("columns"),
                        tab().left.columns[3].focus())),
        (600, lambda: sh("xdotool key Left")),
        (600, lambda: (check("Left steps back", win.get_property("active-slot") is tab().left.columns[2].slot),
                       sh("xdotool key Right"))),
        (600, lambda: (check("Right steps in", win.get_property("active-slot") is tab().left.columns[3].slot),
                       select(tab().left.columns[0], "Pictures"))),
        (1000, lambda: select(tab().left.columns[1], "hills.png")),
        (2500, lambda: (check("photo details from the helper", "640 × 400" in labels(tab().left.preview)),
                        shot("photo"),
                        select(tab().left.columns[0], "Documents"))),
        (800, lambda: tab().left.columns[0].focus()),
    ]
if EXPECT:
    if "split" not in EXPECT:
        steps += [
            (500, lambda: sh(F3)),
            (1200, lambda: check("F3 does nothing", tab().is_split(), False)),
        ]
    else:
        steps += [
            (500, lambda: sh(F3)),
            (1800, lambda: (check("F3 splits", tab().is_split()),
                            check("split button lit", hook().split_button.get_active()),
                            check("right pane shows the same folder", names(tab().right)[0], os.path.basename(H)),
                            check("right pane active", win.get_property("active-slot") is tab().right.slot),
                            check("columns only with pillars", tab().right.column_mode, "pillars" in EXPECT),
                            shot("split"),
                            slot_open(tab().right.slot, H + "/Documents"))),
            (1200, lambda: (check("panes differ", [names(p)[0] for p in (tab().left, tab().right)],
                                  [os.path.basename(H), "Documents"]),
                            tab().left.use())),
            (600, lambda: (check("left pane active", hook().current_pane() is tab().left), tab().right.use())),
            (600, lambda: (check("right pane active again", hook().current_pane() is tab().right), sh(F3))),
            (1500, lambda: (check("F3 closes the split", tab().is_split(), False),
                            check("and keeps the pane in use", names(tab().left)[0], "Documents"))),
        ]
    steps += [
        (300, lambda: sh("xdotool key ctrl+t")),
        (1500, lambda: (check("new tab", hook().tab_view.get_n_pages(), 2),
                        check("new tab view", tab().left.column_mode, "pillars" in EXPECT),
                        sh("xdotool key ctrl+w"))),
        (1200, lambda: (check("tab closed", hook().tab_view.get_n_pages(), 1), sh("xdotool key ctrl+n"))),
        (2000, lambda: check("new window hooked too", len(HOOKS), 2)),
        (100, lambda: [w.close() for w in app.get_windows() if w is not win]),
    ]
    if "pillars" in EXPECT:
        steps += [
            (800, lambda: sh("xdotool search --class nautilus | tail -1 | xargs xdotool windowfocus")),
            (500, lambda: sh("xdotool key ctrl+1")),
            (1000, lambda: (check("Ctrl+1 leaves columns", tab().left.column_mode, False),
                            check("list header is back", tab().left.root_column().find_view().get_first_child().get_visible()),
                            shot("list"))),
        ]
run(steps)
