win = app.get_windows()[0]
hook = HOOKS[win]; tab = hook.current_tab()
hook.set_columns(tab.left, True)
def later():
    c = tab.left.columns[0]
    m = c.view.get_model()
    print("sel before", m.get_selection().get_size(), flush=True)
    m.connect("selection-changed", lambda *a: print("TEST SIGNAL", a[1:], flush=True))
    tab.slot.connect("notify::selection", lambda *a: print("SLOT NOTIFY", m.get_selection().get_size(), flush=True))
    print("ret", m.select_item(1, True), m.get_selection().get_size(), flush=True)
    GLib.timeout_add(300, lambda: print("ret2", m.select_item(2, True), flush=True))
    GLib.timeout_add(900, lambda: app.quit())
GLib.timeout_add(800, later)
