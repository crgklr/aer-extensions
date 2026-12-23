exec(open("/ext/test/lib.py").read())
f3 = lambda: hook.handle_key(Gdk.KEY_F3, 0)
run([
 (500, lambda: (sh("xdotool search --class nautilus | tail -1 | xargs xdotool windowfocus"), state("start"))),
 (500, f3),
 (1500, lambda: (state("F3"), snap("s1"), click(900, 139, 2))),   # dbl-click 2nd item in right pane
 (1500, lambda: (state("dbl right row1"), click(60, 148))),        # sidebar Starred? -> use Trash at y=261
 (1500, lambda: (state("sidebar"), snap("s2"), click(400, 87))),   # click in left pane
 (1000, lambda: (state("click left"), key("ctrl+3"))),
 (1200, lambda: (state("ctrl+3 left"), snap("s3"), click(1000, 400))),  # empty area right
 (1000, lambda: (state("click right empty"), key("ctrl+t"))),
 (1500, lambda: (state("ctrl+t"), snap("s4"), key("ctrl+w"))),
 (1200, lambda: (state("ctrl+w"), click(1000, 400))),
 (800, lambda: (state("right active"), key("ctrl+w"))),
 (1200, lambda: (state("ctrl+w w/ right active (1 tab: no-op)"), f3())),
 (1200, lambda: (state("F3 off from right"), snap("s5"))),
])
