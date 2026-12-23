import sys
OUT = "/ext/test/out/"
win = app.get_windows()[0]
win.set_default_size(1400, 850)
hook = HOOKS[win]
def snap(name):
    p = Gtk.WidgetPaintable.new(win)
    s = Gtk.Snapshot()
    p.snapshot(s, win.get_width(), win.get_height())
    node = s.to_node()
    tex = win.get_native().get_renderer().render_texture(node, None)
    tex.save_to_png(OUT + name + ".png")
    print("SNAP", name, flush=True)
steps = []
def step(delay, fn): steps.append((delay, fn))
def run():
    if not steps:
        app.quit(); return False
    d, fn = steps.pop(0)
    def go():
        try: fn()
        except Exception:
            import traceback; traceback.print_exc()
        run(); return False
    GLib.timeout_add(d, go); return False
tab = hook.current_tab()
def select(col, name):
    m = col.model
    for i in range(m.get_n_items()):
        f = file_of(m.get_item(i))
        if file_uri(f).endswith("/" + name):
            m.select_item(i, True); return
    print("NOT FOUND", name, [file_uri(file_of(m.get_item(i))) for i in range(m.get_n_items())])
step(500, lambda: snap("0-plain"))
step(100, lambda: hook.set_columns(tab.left, True))
step(800, lambda: snap("1-columns"))
step(100, lambda: select(tab.left.columns[0], "Documents"))
step(1000, lambda: select(tab.left.columns[1], "Projects"))
step(1000, lambda: select(tab.left.columns[2], "Alpha"))
step(1000, lambda: select(tab.left.columns[3], "a.txt"))
step(1000, lambda: snap("2-deep"))
step(100, lambda: print("ACTIVE", win.get_property("active-slot") is tab.left.columns[3].slot, flush=True))
step(100, lambda: tab.left.columns[3].focus())
step(500, lambda: (print("ACTIVE2", win.get_property("active-slot") is tab.left.columns[3].slot, flush=True), snap("3-focus")))
step(100, lambda: hook.toggle_split())
step(1500, lambda: snap("4-split"))
step(100, lambda: hook.set_columns(hook.current_pane(), False))
step(800, lambda: snap("5-split-right-list"))
step(100, lambda: hook.toggle_split())
step(800, lambda: snap("6-unsplit"))
step(100, lambda: hook.set_columns(hook.current_pane(), False))
step(800, lambda: snap("7-back-to-list"))
run()
