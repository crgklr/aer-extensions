exec(open("/ext/test/lib.py").read())
import os
f3 = lambda: hook.handle_key(Gdk.KEY_F3, 0)
win.set_default_size(1400, 850)
H = os.path.expanduser("~")
def ls(tag, d): print("LS", tag, sorted(os.listdir(os.path.join(H, d))), flush=True)
tab = hook.current_tab()
run([
 (500, lambda: (sh("xdotool search --class nautilus | tail -1 | xargs xdotool windowfocus"), slot_open(tab.slot, "file://"+H+"/Documents/Projects/Alpha"))),
 (800, lambda: slot_set_view(tab.slot, 1)),
 (800, f3),
 (1500, lambda: slot_open(tab.right.slot, "file://"+H+"/Empty")),
 (1000, lambda: (state("setup"), click(400, 152))),           # a.txt in left (list w/ header)
 (700, lambda: (snap("c0"), key("ctrl+c"))),
 (500, lambda: click(1100, 500)),                              # right pane empty area
 (700, lambda: key("ctrl+v")),
 (1200, lambda: (ls("after paste", "Empty"), state("pasted"), snap("c1"))),
 (100, lambda: sh("xdotool mousemove 1000 152 click 3")),      # right-click pasted file in right
 (1000, lambda: (snap("c2"), key("Escape"))),
 (500, lambda: key("ctrl+3")),                                 # right pane columns
 (1000, lambda: (state("right cols"), click(900, 119), )),
 (700, lambda: key("F2")),
 (800, lambda: (snap("c3"), sh("xdotool key Left Left type zz"))),
 (800, lambda: key("Return")),
 (1000, lambda: (ls("after rename", "Empty"), state("renamed"), snap("c4"))),
 (100, lambda: sh("xdotool mousemove 1000 119 click 3")),
 (1000, lambda: (snap("c5"), key("Escape"))),
 (500, lambda: sh("xdotool mousemove 1100 600 click 3")),      # background menu in column pane? (preview area)
 (1000, lambda: (snap("c6"), key("Escape"))),
])
