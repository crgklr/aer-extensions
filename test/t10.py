exec(open("/ext/test/lib.py").read())
import os
H = "file://" + os.path.expanduser("~")
win.set_default_size(1400, 850)
tab = hook.current_tab()
def sel(i, name):
    c = tab.left.columns[i]; m = c.model
    for k in range(m.get_n_items()):
        if file_uri(file_of(m.get_item(k))).endswith("/" + name):
            m.select_item(k, True); return
    print("NOT FOUND", name)
run([
 (500, lambda: (sh("xdotool search --class nautilus | tail -1 | xargs xdotool windowfocus"), key("ctrl+3"))),
 (800, lambda: sel(0, "Documents")), (800, lambda: sel(1, "Projects")), (800, lambda: sel(2, "Alpha")),
 (800, lambda: (state("deep"), tab.left.columns[3].focus())),
 (500, lambda: (state("col3 active"), slot_open(win.get_property("active-slot"), H + "/Documents"))),   # like a path bar click
 (1200, lambda: (state("pathbar->Documents (reroot)"), xsnap("p1"))),
 (100, lambda: sel(0, "Projects")),
 (800, lambda: click(600, 87)),                       # focus col1 (Alpha)
 (800, lambda: (state("before search"), sh("xdotool type txt"))),
 (1500, lambda: (state("searching in col1"), xsnap("p2"), key("Escape"))),
 (1000, lambda: (state("search ended"), xsnap("p3"), key("ctrl+t"))),
 (1200, lambda: (state("new tab"), xsnap("p4"), key("ctrl+Page_Up"))),
 (1000, lambda: (state("back to tab 1"), key("ctrl+n"))),
 (2000, lambda: (print("WINDOWS", len(app.get_windows()), [h.current_pane().column_mode for h in HOOKS.values()], flush=True), xsnap("p5"))),
 (300, lambda: [w.close() for w in app.get_windows() if w is not win]),
 (800, lambda: (tab.left.columns[1].focus(), )),
 (500, lambda: (state("extra active, closing tab"), key("ctrl+w"))),
 (1000, lambda: (print("after close: windows", len(app.get_windows()), "tabs", hook.tab_view.get_n_pages(), flush=True))),
])
