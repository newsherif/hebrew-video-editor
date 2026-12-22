# Demo scenes with placeholder text - replace all of them. Times = seconds on the edited film.
# An element starts when its words are spoken (align in build.py); with no match it keeps the planned time.

# keyword card beside the speaker
kw("intro", 0.6, 3.4, [("טקסט לדוגמה", "s2 m"), ("מילת מפתח", "s4 b gold")], "R", "flip")
busy.append((0, 3.8))

# chapter card
chap("ch1", 4.0, "חלק 1", "שם הפרק", 2.6, "1")

# full-screen scene: the speaker shrinks into a window, one dot stands out of forty
S(7.0)
dots = "".join(f'<i class="dt d{i}" style="display:block;width:46px;height:46px;border-radius:50%;background:{GOLD if i == 19 else "#555B66"}"></i>' for i in range(40))
body = (f'<div class="f-t a1">{words("כותרת ראשונה")}</div><div class="dts" style="display:grid;grid-template-columns:repeat(8,46px);gap:22px">{dots}</div>'
        f'<div class="f-t a2 gold">{words("כותרת שנייה")}</div>')
js = rise("#root .a1", at(7.6))
js += f'tl.fromTo("#root .dt",{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:.25,stagger:.015,ease:"back.out(3)"}},{at(8.0)});\n'
js += f'tl.to("#root .dt:not(.d19)",{{opacity:.12,scale:.6,duration:.5,stagger:.01}},{at(9.6)});\n'
js += f'tl.to("#root .d19",{{scale:2.2,duration:.5,ease:"back.out(2)"}},{at(10.0)});\n'
js += E("#root .a2", "flip", 10.2, "sparkle")
full("dots", 7.0, 12.5, "L", body, js)

# list with one struck-out "problem" row, in a side card
S(13.2)
body = rows([("1", "שורה ראשונה", 0), ("2", "שורה שנייה", 0), ("✕", "שורה בעייתית", 1)])
js = E("#root .r0", "skew", 13.4) + E("#root .r1", "skew", 14.4) + E("#root .r2", "drop", 15.4, "error")
card("list", 13.2, 17.6, body, js, "L")
busy.append((12.9, 18.0))

# text behind the speaker needs a cutout: bh("big", 20.0, 23.0, "טקסט ענק", "cut1.webm", 19.8, size=300)
