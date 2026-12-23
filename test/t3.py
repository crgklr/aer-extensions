win = app.get_windows()[0]
hook = HOOKS[win]; tab = hook.current_tab()
OUT = "/ext/test/out/"
def snap(name):
    p = Gtk.WidgetPaintable.new(win); s = Gtk.Snapshot()
    p.snapshot(s, win.get_width(), win.get_height())
    win.get_native().get_renderer().render_texture(s.to_node(), None).save_to_png(OUT + name + ".png")
def widths(pane, tag):
    for c in pane.columns:
        w = c.widget
        print(tag, c.index(), "vis", w.get_visible(), "alloc", w.get_width(), "measure", w.measure(Gtk.Orientation.HORIZONTAL, -1)[:2], "exp", c.expected, flush=True)
steps = [
 (300, lambda: hook.set_columns(tab.left, True)),
 (1200, lambda: widths(tab.left, "L1")),
 (100, lambda: hook.toggle_split()),
 (1500, lambda: (widths(tab.left, "L2"), widths(tab.right, "R2"), snap("t3-split"))),
 (100, lambda: app.quit()),
]
def run():
    if not steps: return False
    d, fn = steps.pop(0)
    def go():
        try: fn()
        except Exception:
            import traceback; traceback.print_exc()
        run(); return False
    GLib.timeout_add(d, go)
run()
