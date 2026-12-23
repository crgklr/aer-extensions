exec(open("/ext/test/lib.py").read())
# window is at 0,0 in Xvfb with no WM; sidebar ~243px wide, rows 51px tall from y~87
run([
 (500, lambda: (sh("xdotool search --class nautilus | tail -1 | xargs xdotool windowfocus"), state("start"))),
 (500, lambda: key("ctrl+3")),
 (1000, lambda: (state("ctrl+3"), click(350, 87))),          # Documents
 (1000, lambda: (state("click Documents"), click(350+245, 139))),  # Projects in col 1
 (1000, lambda: (state("click Projects"), snap("x1"))),
 (100, lambda: key("Right")),
 (800, lambda: (state("Right"), key("Right"))),
 (800, lambda: (state("Right2"), snap("x2"), key("Left"))),
 (800, lambda: (state("Left"), key("Down"))),
 (800, lambda: (state("Down"), click(350+245, 87, 2))),      # double-click Letters? in col1
 (1200, lambda: (state("dblclick col1 row0"), snap("x3"), key("F3"))),
 (1500, lambda: (state("F3"), snap("x4"), key("ctrl+3"))),
 (1000, lambda: (state("ctrl+3 in right"), snap("x5"), key("ctrl+t"))),
 (1200, lambda: (state("ctrl+t"), snap("x6"), key("ctrl+w"))),
 (1000, lambda: (state("ctrl+w"), key("F3"))),
 (1000, lambda: (state("F3 off"), snap("x7"))),
])
