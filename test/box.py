"""A typing box must draw the same lines as normal text.  box.py chrome|firefox SENTENCES.json  (Playwright and Pillow; font from fonts/)
Compares the coloured lines only: a box may place letters a fraction of a pixel differently and keeps double spaces."""
import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright



def lines(png):
    """Lengths of the coloured lines, in pixels, left to right."""
    im = Image.open(io.BytesIO(png)).convert("RGB")
    r, g, b = im.split()
    top, low = ImageChops.lighter(ImageChops.lighter(r, g), b), ImageChops.darker(ImageChops.darker(r, g), b)
    rows = ImageChops.subtract(top, low).point(lambda v: 255 * (v > 60)).tobytes()
    w, h = im.size
    on = [any(rows[x::w]) for x in range(w)] + [False]
    out, n = [], 0
    for v in on:
        if v:
            n += 1
        elif n:
            out.append(n)
            n = 0
    return out


which, src = sys.argv[1:]
d = json.load(open(src))
xs = [x for x in d["wiki"] if "  " not in x and "\u200c" in x and len(x) < 90][:150] + [x for x in d["tatoeba"] if "  " not in x and len(x) < 90 and ("\u200c" in x or " می " in x or " ها" in x)][:150]
page = Path("build/box.html").resolve()
page.parent.mkdir(exist_ok=True)
page.write_text('<!doctype html><meta charset=utf-8><style>@font-face{font-family:P;src:url(../fonts/Ghalatyab-Regular.woff2)}div{font:22px/2 P;direction:rtl;width:900px;white-space:nowrap;overflow:hidden;outline:0}.b{white-space:pre}</style><div id=t></div>')
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome") if which == "chrome" else p.firefox.launch()
    g = b.new_page(viewport={"width": 920, "height": 80})
    g.goto(f"file://{page}")
    bad, marked = [], 0
    for x in xs:
        s = []
        for box in (False, True):
            g.evaluate("([x,box])=>{const o=document.getElementById('t'),n=document.createElement('div');n.id='t';if(box){n.contentEditable='plaintext-only';n.className='b';n.spellcheck=false}n.textContent=x;o.replaceWith(n);return document.fonts.ready.then(()=>1)}", [x, box])
            if not s and x == xs[0]:
                g.wait_for_timeout(400)
            s.append(lines(g.locator("#t").screenshot()))
        marked += bool(s[0])
        if len(s[0]) != len(s[1]) or any(abs(a - b) > 3 for a, b in zip(*s)):
            bad.append((x, *s))
    print(which, "different", len(bad), "of", len(xs), "sentences, with lines:", marked, bad[:5])
