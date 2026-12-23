exec(open("/ext/test/lib.py").read())
run([
 (500, lambda: (sh("xdotool search --class nautilus | tail -1 | xargs xdotool windowfocus"), state("start"))),
 (500, lambda: key("F3")),
 (1500, lambda: (state("F3"), snap("s1"), key("F4"))),
 (500, lambda: sh("xdotool key F3")),
 (1500, lambda: (state("F3 again"), snap("s2"))),
])
