exec(open("/ext/test/lib.py").read())
run([
 (500, lambda: (sh("xdotool search --class nautilus | tail -1 | xargs xdotool windowfocus"), state("start"))),
 (500, lambda: code(69)),
 (1500, lambda: (state("split"), click(633, 160, 2))),
 (1500, lambda: (state("right stepped in"), xsnap("a_right_active"), click(400, 400))),
 (1200, lambda: (state("left clicked"), xsnap("b_left_active"), key("ctrl+3"))),
 (1500, lambda: (state("left columns"), click(330, 175))),
 (1500, lambda: (state("left col select"), xsnap("c_left_columns"), click(700, 65))),
 (1200, lambda: (state("right header clicked"), xsnap("d_right_header_click"), code(69))),
 (1200, lambda: (state("unsplit"), xsnap("e_unsplit"))),
])
