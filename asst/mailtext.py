"""A mail's layout for the box under the pill: blocks of text with spacing, bold, headings and lists, and a marker where a picture is.
Only plain text and a few fixed words about its look come out of here, never the mail's own HTML. Nothing is loaded."""
import re
from html.parser import HTMLParser

VOID = {"br", "img", "hr", "meta", "link", "input", "col", "area", "base", "wbr", "source"}
BLOCK = {"p", "div", "tr", "table", "ul", "ol", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre", "section", "article", "header", "footer", "center", "dl", "dt", "dd"}
AIR = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "blockquote", "table", "pre"}   # tags with space around them
LOOK = {"b": "b", "strong": "b", "i": "i", "em": "i", "u": "u", "ins": "u", "s": "s", "strike": "s", "del": "s", "th": "b"}
UNSEEN = re.compile("[​-‏‪-‮⁠-⁩﻿­͏\u0000-\u0008\u000b\u000c\u000e-\u001f]")
URL = re.compile(r"https?://(?:www\.)?([^\s/<>\"?#]+)\S*")
MOST, LONGEST = 400, 14000


def pixels(v):
    m = re.match(r"\s*([\d.]+)\s*(px|pt|em|rem)?\s*$", str(v or "")); return float(m[1]) * {"pt": 1.33, "em": 16, "rem": 16}.get(m[2], 1) if m else None


class Layout(HTMLParser):
    def __init__(self, inline=()):
        super().__init__(); self.blocks, self.runs, self.stack, self.gap, self.pictures, self.inline = [], [], [], 0, 0, set(inline); self.used = set(); self.mark = ""; self.size = 0; self.now = {"head": False, "centre": False, "indent": 0}

    # ---- what is open right now ------------------------------------------------
    def has(self, key):
        return next((s[key] for s in reversed(self.stack) if s.get(key) is not None), None)

    def flush(self, gap=0):
        """End the line that is being written."""
        runs, self.runs = self.runs, []
        while runs and not runs[0][0].strip():
            runs.pop(0)
        while runs and not runs[-1][0].strip():
            runs.pop()
        if runs:
            # centred text over several lines is hard to read in a narrow box, so only short lines are
            runs[0][0], runs[-1][0] = runs[0][0].lstrip(), runs[-1][0].rstrip()
            self.add({"kind": "head" if self.now["head"] else "text", "mark": self.mark, "indent": self.now["indent"], "centre": self.now["centre"] and sum(len(t) for t, _ in runs) <= 90, "runs": runs}); self.mark = ""
        self.gap = max(self.gap, gap)

    def add(self, b):
        if len(self.blocks) < MOST and self.size < LONGEST:
            self.size += sum(len(t) for t, _ in b["runs"]); self.blocks.append({"gap": min(2, self.gap) if self.blocks else 0, **b})
        self.gap = 0

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}; css = {k.strip().lower(): v.strip().lower() for k, _, v in (x.partition(":") for x in a.get("style", "").split(";"))}; size = pixels(css.get("font-size", "").replace("!important", ""))
        gone = bool(self.has("gone")) or tag in ("style", "script", "head", "title", "svg", "select", "button" if not a else "script") or "hidden" in a or css.get("display", "").startswith("none") or css.get("visibility", "").startswith("hidden") \
            or css.get("opacity") == "0" or css.get("max-height", "") in ("0", "0px")
        if tag in BLOCK:
            self.flush(1 if tag in AIR and not (tag == "table" or tag in ("ul", "ol") and any(x["deep"] for x in self.stack)) else 0)
        if tag == "br" and not gone:
            before = len(self.blocks); self.flush(); self.gap += before == len(self.blocks)  # a second one leaves an empty line
        elif tag == "hr" and not gone:
            self.flush(1); self.add({"kind": "line", "mark": "", "indent": 0, "centre": False, "runs": []}); self.gap = 1
        elif tag == "img" and not gone:
            self.picture(a, css)
        if tag in VOID:
            return
        quote = tag == "blockquote" and "cite" in a.get("type", "") or re.search(r"gmail_quote|yahoo_quoted|moz-cite|OutlookMessageHeader", a.get("class", "") + a.get("id", ""))
        if quote and not gone:
            self.flush(1); self.add({"kind": "note", "mark": "", "indent": 0, "centre": False, "runs": [["Earlier messages are not shown here", ""]]}); gone = True
        s = {"tag": tag, "gone": gone or None, "look": LOOK.get(tag, ""), "pre": tag == "pre" or css.get("white-space", "").startswith("pre") or None}
        weight = css.get("font-weight", "")
        s["look"] += "b" * bool(weight.startswith("bold") or weight[:3].isdigit() and int(weight[:3]) >= 600) + "i" * css.get("font-style", "").startswith("italic") + "u" * ("underline" in css.get("text-decoration", "")) + "s" * ("line-through" in css.get("text-decoration", ""))
        s["plain"] = (weight.startswith("normal") or weight[:3] in ("300", "400")) or None
        if tag == "a" and a.get("href", "").startswith(("http", "mailto")):
            s["look"] += "a"
        s["head"] = re.fullmatch("h[1-4]", tag) is not None or None
        s["big"] = size >= 20 if size else None; s["tiny"] = None if size is None else size == 0  # newsletters set 0 on the frame and a real size inside
        # As browsers do it: align= and <center> place what is inside, but a table in there starts on the left again. Only CSS goes on through tables.
        css_align, old = css.get("text-align", "").replace("!important", "").strip(), "center" if tag == "center" else a.get("align", "").lower()
        s["align"] = "left" if css_align in ("left", "start", "initial", "justify", "right", "end") else "center" if css_align in ("center", "-webkit-center") else None
        if s["align"] is None and tag not in ("table", "img"):
            s["align"] = "weak" if old == "center" else "left" if old in ("left", "right", "justify") else None
        if tag == "table" and s["align"] is None and self.has("align") == "weak":
            s["align"] = "left"
        s["deep"] = tag in ("ul", "ol", "blockquote", "dd"); s["count"] = 0 if tag == "ol" else None
        if tag == "li" and not gone:
            up = next((x for x in reversed(self.stack) if x["tag"] in ("ul", "ol")), None)
            if up and up["tag"] == "ol":
                up["count"] += 1; self.mark = f"{up['count']}."
            else:
                self.mark = "•"
        if tag in ("td", "th") and self.runs and self.runs[-1][0].strip():
            self.runs.append(["   ", ""])
        if len(self.stack) < 200:  # nobody nests that deep on purpose
            self.stack.append(s)

    def handle_endtag(self, tag):
        if tag in VOID or not any(s["tag"] == tag for s in self.stack):
            return
        if tag in BLOCK:
            self.flush()
        while (t := self.stack.pop()["tag"]) != tag:
            self.gap = max(self.gap, int(t in AIR and t != "table"))
        if tag in AIR and not (tag == "table" or tag in ("ul", "ol") and any(x["deep"] for x in self.stack)):
            self.gap = max(self.gap, 1)

    def handle_data(self, d):
        if self.has("gone") or self.has("tiny"):
            return
        if d.strip() and not any(t.strip() for t, _ in self.runs):  # the look of a line is that of its first words: a cell is closed before its line ends
            self.now = {"head": bool(self.has("head") or self.has("big")), "centre": self.has("align") in ("center", "weak"), "indent": min(3, sum(bool(x.get("deep")) for x in self.stack))}
        d = UNSEEN.sub("", d)
        if self.has("pre"):
            for n, l in enumerate(d.split("\n")):
                if n:
                    before = len(self.blocks); self.flush(); self.gap += before == len(self.blocks)
                if l:
                    self.runs.append([l, self.look()])
            return
        d = re.sub(r"[ \t\r\n\xa0]+", " ", d)
        if not d or d == " " and (not self.runs or self.runs[-1][0].endswith(" ")):
            return
        look = self.look(); d = URL.sub(lambda m: m[1], d)
        if self.runs and self.runs[-1][1] == look:
            self.runs[-1][0] += d.lstrip() if self.runs[-1][0].endswith(" ") else d
        else:
            self.runs.append([d, look])

    def look(self):
        out = set()
        for s in self.stack:
            out = (out - {"b"} if s.get("plain") else out) | set(s["look"])
        return "".join(sorted(out))

    def picture(self, a, css):
        """A marker instead of the picture. Spacers and the invisible dots that report you opened the mail get none."""
        w, h = (pixels(css.get(k)) or pixels(a.get(k)) for k in ("width", "height")); alt = " ".join(UNSEEN.sub("", a.get("alt", "")).split())[:120]; src = a.get("src", "")
        if src.startswith("cid:"):
            self.used.add(src[4:])
        if any(v is not None and v <= 3 for v in (w, h)) or not alt and (w is None and h is None and not src.startswith("cid:") or any(v is not None and v < 48 for v in (w, h))):
            return
        if alt and any(v is not None and v < 48 for v in (w, h)):
            self.runs.append([f"[{alt}]", self.look()]); return  # an icon, in the middle of a line
        self.pictures += 1; self.flush(); self.add({"kind": "picture", "mark": "", "indent": 0, "centre": self.has("align") in ("center", "weak"), "runs": [[f"Picture {self.pictures}" + (f": {alt}" if alt else ""), ""]]})


def from_html(h):
    """([block], the inline pictures it uses, by Content-ID)"""
    p = Layout(); p.feed(h[:1_500_000]); p.close(); p.flush(); return p.blocks, p.used


def from_plain(t):
    """Plain mail: paragraphs stay apart, and lines that were only cut at 70 or so letters are joined again."""
    out, gap, size = [], 0, 0; lines = [UNSEEN.sub("", l.expandtabs(4)).rstrip() for l in t.replace("\r", "").split("\n")]; last = ""
    for n, l in enumerate(lines):
        s = l.strip(); item = re.match(r"([-*•]|\d{1,2}[.)])\s+(.*)", s)
        if l.startswith(">") or re.match(r"On .{5,200}wrote:$", s + " " * 0) or re.match(r"On .{5,100}$", s) and n + 1 < len(lines) and lines[n + 1].strip().endswith("wrote:") or re.match(r"-{3,} ?Original Message", s):
            out.append({"kind": "note", "gap": 1, "mark": "", "indent": 0, "centre": False, "runs": [["Earlier messages are not shown here", ""]]}); break
        if not s:
            gap += 1; last = ""; continue
        if len(out) >= MOST or size > LONGEST:
            break
        size += len(s)
        if re.fullmatch(r"[-_=*~]{5,}", s):
            out.append({"kind": "line", "gap": 1, "mark": "", "indent": 0, "centre": False, "runs": []}); gap, last = 1, ""; continue
        text = URL.sub(lambda m: m[1], item[2] if item else s)
        if out and len(last) >= 60 and not item and not gap:
            out[-1]["runs"][0][0] += " " + text
        else:
            out.append({"kind": "text", "gap": min(2, gap) if out else 0, "mark": ("•" if item[1] in "-*•" else item[1]) if item else "", "indent": int(bool(item)), "centre": False, "runs": [[text, ""]]})
        gap, last = 0, s
    return out
