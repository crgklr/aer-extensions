import subprocess
win = app.get_windows()[0]
hook = HOOKS[win]
OUT = "/ext/test/out/"
def snap(name):
    p = Gtk.WidgetPaintable.new(win); s = Gtk.Snapshot()
    p.snapshot(s, win.get_width(), win.get_height())
    win.get_native().get_renderer().render_texture(s.to_node(), None).save_to_png(OUT + name + ".png")
    print("SNAP", name, flush=True)
def sh(cmd): subprocess.Popen(cmd, shell=True)
def key(k): sh("xdotool key --clearmodifiers " + k)
def click(x, y, n=1): sh("xdotool mousemove %d %d click --repeat %d --delay 80 1" % (x, y, n))
def state(tag=""):
    tab = hook.current_tab()
    act = win.get_property("active-slot")
    out = []
    for name, pane in (("L", tab.left), ("R", tab.right)):
        if pane is None: continue
        cols = []
        for c in pane.columns[:pane.visible]:
            u = slot_location_uri(c.slot) or "?"
            cols.append(("*" if c.slot is act else "") + u.rsplit("/",1)[-1])
        out.append("%s[%s%s]%s" % (name, "cols " if pane.column_mode else "", " | ".join(cols), " +preview" if pane.preview.get_visible() else ""))
    print("STATE", tag, " ".join(out), "tabs", hook.tab_view.get_n_pages(), flush=True)
def run(steps):
    steps = list(steps)
    def nxt():
        if not steps:
            app.quit(); return False
        d, fn = steps.pop(0)
        def go():
            try: fn()
            except Exception:
                import traceback; traceback.print_exc()
            nxt(); return False
        GLib.timeout_add(d, go); return False
    nxt()
def xsnap(name):
    subprocess.run("import -window root %s%s.png" % (OUT, name), shell=True)
    print("XSNAP", name, flush=True)
def code(c): sh("xdotool key %d" % c)   # raw keycodes: F2=68 F3=69
