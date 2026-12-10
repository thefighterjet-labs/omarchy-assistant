"""Layout of made-up mails. No model, nothing is loaded.   python bench/mailtext_test.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from asst import mailtext as T  # noqa: E402
ok = bad = 0


def check(name, got, want):
    global ok, bad
    good = got == want; ok += good; bad += not good; print("PASS" if good else "FAIL", name, "" if good else f"\n   got  {got}\n   want {want}")


H = lambda h: T.from_html(h)[0]; short = lambda bs: [(b["gap"], b["kind"], (b["mark"] + " " if b["mark"] else "") + "".join(t for t, _ in b["runs"])) for b in bs]
check("paragraphs", short(H("<p>One</p>\n <p>Two<br>three</p>")), [(0, "text", "One"), (1, "text", "Two"), (0, "text", "three")])
check("divs are lines, an empty one is a gap", short(H("<div>a</div><div>b</div><div><br></div><div>c</div>")), [(0, "text", "a"), (0, "text", "b"), (1, "text", "c")])
check("two breaks", short(H("a<br><br>b")), [(0, "text", "a"), (1, "text", "b")])
check("bold, italic, link", H('Hi <b>you <i>there</i></b>, <a href="https://x.example/t?id=1">click</a>')[0]["runs"], [["Hi ", ""], ["you ", "b"], ["there", "bi"], [", ", ""], ["click", "a"]])
check("bold by style, and not", H('<span style="font-weight:700">a <span style="font-weight: normal">b</span></span>')[0]["runs"], [["a ", "b"], ["b", ""]])
check("headings and large text", [b["kind"] for b in H('<h2>T</h2><div style="font-size:24px">Big</div><p>small</p>')], ["head", "head", "text"])
check("lists", [(b["mark"], b["indent"], b["runs"][0][0]) for b in H("<ul><li>a</li><li>b<ol><li>c</li><li><p>d</p></li></ol></li></ul><p>e</p>")], [("•", 1, "a"), ("•", 1, "b"), ("1.", 2, "c"), ("2.", 2, "d"), ("", 0, "e")])
check("a list in a list has no extra gap", [b["gap"] for b in H("<p>x</p><ul><li>a<ol><li>b</li></ol></li><li>c</li></ul><p>d</p>")], [0, 1, 0, 0, 1])
check("a table row is one line", short(H("<table><tr><td>Total</td><td>₹2,499</td></tr><tr><td>Tax</td><td>0</td></tr></table>")), [(0, "text", "Total   ₹2,499"), (0, "text", "Tax   0")])
check("centred", H('<div style="text-align:center">x</div>')[0]["centre"], True)
c = lambda h: [b["centre"] for b in H(h)]
check("a centred frame doesn't centre the table in it", c('<center><table><tr><td>a</td></tr></table></center><table><tr><td align="center"><table><tr><td>b</td></tr></table>c</td></tr></table>'), [False, False, True])
check("CSS goes through tables, left wins inside", c('<div style="text-align:center"><table><tr><td>a</td><tr><td style="text-align: left">b</td></tr></table></div>'), [True, False])
check("long text is never centred", c(f'<p style="text-align:center">{"word " * 30}</p>'), [False])
check("size 0 outside, a real size inside", short(H('<table><tr><td style="font-size:0px">x<div style="font-size:14px">seen</div></td></tr></table>')), [(0, "text", "seen")])
bs, used = T.from_html('<p>a</p><img src="https://t.example/o.gif" width="1" height="1"><img src="https://x.example/s.png" width=20><img src="cid:pic1"><img src="https://x.example/b.png" alt="Summer sale" width="600"><p>b</p>')
check("pictures get numbers, spies and spacers don't", (short(bs), used), ([(0, "text", "a"), (1, "picture", "Picture 1"), (0, "picture", "Picture 2: Summer sale"), (1, "text", "b")], {"pic1"}))
check("hidden text stays hidden", short(H('a<div style="display:none">x<b>y</b></div><span style="font-size:0px">z</span><style>q{}</style><p style="max-height:0">w</p><p>b</p>')), [(0, "text", "a"), (1, "text", "b")])
check("older mail is marked", short(H('Yes<div class="gmail_quote">On Monday Ravi wrote: <blockquote>old</blockquote></div>')), [(0, "text", "Yes"), (1, "note", "Earlier messages are not shown here")])
check("text that looks like HTML stays text", H("&lt;img src=x&gt;")[0]["runs"], [["<img src=x>", ""]])
check("broken HTML", short(H("<div><p>a</div></span><b>b")), [(0, "text", "a"), (1, "text", "b")])
check("plain: wrapped lines joined, short ones kept", short(T.from_plain("Dear candidate, please send your degree certificate and PAN card\nbefore Friday.\n\nRegards,\nPriya")), [(0, "text", "Dear candidate, please send your degree certificate and PAN card before Friday."), (1, "text", "Regards,"), (0, "text", "Priya")])
check("plain: list, line, link, older mail", short(T.from_plain("Bring:\n- pen\n2. paper\n-----\nsee https://www.x.example/a?b\n> old")), [(0, "text", "Bring:"), (0, "text", "• pen"), (0, "text", "2. paper"), (1, "line", ""), (1, "text", "see x.example"), (1, "note", "Earlier messages are not shown here")])
import time  # noqa: E402
t = time.time(); n = len(H("<div><span>x</span>" * 20000)); check("a huge mail is cut and quick", (n <= T.MOST, time.time() - t < 8), (True, True)); print(round(time.time() - t, 1), "s")
print(f"{ok}/{ok + bad}"); sys.exit(bool(bad))
