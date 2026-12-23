exec(open("/ext/test/lib.py").read())
win.set_default_size(1400, 850)
tab = hook.current_tab()
def dump():
    for c in tab.left.columns[:tab.left.visible]:
        w = c.widget; depth = 0
        while w is not None and depth < 9:
            m = w.measure(Gtk.Orientation.HORIZONTAL, -1)
            print("  " * depth, type(w).__gtype__.name, "min/nat", m[0], m[1], "alloc", w.get_width(), "hexp", w.get_hexpand(), flush=True)
            # descend into the widest visible child
            best = None; ch = w.get_first_child()
            while ch is not None:
                if ch.get_visible() and (best is None or ch.measure(Gtk.Orientation.HORIZONTAL, -1)[0] > best.measure(Gtk.Orientation.HORIZONTAL, -1)[0]):
                    best = ch
                ch = ch.get_next_sibling()
            w = best; depth += 1
    print("strip alloc", tab.left.strip.get_width(), "scroller", tab.left.scroller.get_width(), flush=True)
def short(t):
    print("W", t, [(c.widget.get_width(), c.widget.measure(Gtk.Orientation.HORIZONTAL,-1)[:2]) for c in tab.left.columns[:tab.left.visible]], flush=True)
run([
 (500, lambda: (sh("xdotool search --class nautilus | tail -1 | xargs xdotool windowfocus"), key("ctrl+3"))),
 (800, lambda: (short("a"), click(350, 87))),
 (800, lambda: (short("b"), click(600, 190))),
 (800, lambda: (short("c"), state("c"), xsnap("w2"), code(68))),
 (1000, lambda: (short("d"), dump(), xsnap("w3"))),
])
