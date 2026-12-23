exec(open("/ext/test/lib.py").read())
import os
H = os.path.expanduser("~")
def ls(tag, d): print("LS", tag, sorted(os.listdir(os.path.join(H, d))), flush=True)
win.set_default_size(1400, 850)
tab = hook.current_tab()
run([
 (500, lambda: (sh("xdotool search --class nautilus | tail -1 | xargs xdotool windowfocus"), key("ctrl+3"))),
 (800, lambda: click(350, 87)),
 (800, lambda: click(600, 190)),            # notes.txt in col 1
 (800, lambda: (state("notes selected"), code(68))),
 (1000, lambda: (xsnap("r1"), sh("xdotool key Left Left type zz"))),
 (800, lambda: (xsnap("r2"), key("Return"))),
 (1000, lambda: (ls("after rename", "Documents"), state("renamed"))),
 (100, lambda: sh("xdotool mousemove 600 139 click 3")),   # right-click Projects in col 1
 (1000, lambda: (xsnap("r3"), key("Escape"))),
 (500, lambda: sh("xdotool mousemove 600 600 click 3")),    # background of col 1
 (1000, lambda: (xsnap("r4"), key("Escape"))),
 (500, lambda: code(69)),
 (1500, lambda: (state("F3 real key"), xsnap("r5"))),
])
