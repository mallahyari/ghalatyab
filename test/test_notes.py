"""Ghalatyab Notes: what is written under each mistake, and that everything else equals the plain font.  test_notes.py [SENTENCES.json]"""
import json
import sys
from pathlib import Path

import uharfbuzz as hb

H = Path(__file__).parent.parent
PLAIN, NOTES = (hb.Font(hb.Face(hb.Blob.from_file_path(str(H / f"fonts/{n}-Regular.ttf")))) for n in ("Ghalatyab", "GhalatyabNotes"))


def shape(font, text):
    b = hb.Buffer()
    b.add_str(text)
    b.direction, b.script, b.language = "rtl", "Arab", "fa"
    hb.shape(font, b)
    return [(font.glyph_to_string(i.codepoint), i.cluster, p.x_advance, p.x_offset) for i, p in zip(b.glyph_infos, b.glyph_positions)][::-1]


def notes(text):
    """The notes in reading order; ⌣ is the bow for a missing half-space."""
    g = sorted((c, n) for n, c, *_ in shape(NOTES, text) if n.startswith("note."))
    return "".join("⌣" if n.startswith("note.arc") else chr(int(n.split(".")[2], 16)) for _, n in g)


CASES = {
    "گزاشتم": "ذ", "حاظر": "ض", "لسه": "ث", "ادرس": "آ", "میگزارم": "ذ", "می گزارم": "⌣ذ", "می‌گزارم": "ذ",
    "خاهر": "و", "استفده": "ا", "فعایت": "ل", "اطلعات": "ا", "جعمیت": "مع", "گسرتش": "تر", "کیفبت": "ی",
    "چرخه حیاط": "ت", "حیات مدرسه": "ط", "می روم": "⌣", "مي روم": "⌣", "کتاب ها": "⌣", "رفته ایم": "⌣", "بزرگ تر": "⌣",
    "نمازگذار": "ز", "سپاسگذارم": "ز", "قانون‌گزار": "ذ", "سرمایه گزاری": "ذ", "برگذار": "ز",
    "نمازگزار": "", "سپاس‌گزارم": "", "قانون‌گذار": "", "کارگذاری": "", "ریگزار": "", "بر گذار از": "",
    "اين": "", "گذاشتم": "", "می‌روم": "", "نماز می‌گزارم": "", "می ناب": "", "واقا": "",
}
bad = [(t, notes(t), want) for t, want in CASES.items() if notes(t) != want]
rules = json.loads((H / "rules/rules.json").read_text())
texts = [f"{w} را" for w in rules["wrong"]] + [f"کتاب {w}" for w in rules["loose"]] + [f"{c}\u200c{w}" for c, w, _ in rules["half_near"]] + list(CASES)
if len(sys.argv) > 1:
    texts += [x for v in json.load(open(sys.argv[1])).values() for x in v[:5000]]
other = [t for t in texts if [g for g in shape(NOTES, t) if not g[0].startswith("note.")] != shape(PLAIN, t)]
for x in bad:
    print("FAIL", *x, sep=" | ")
print("notes failed", len(bad), "of", len(CASES), "| texts that differ from the plain font", len(other), "of", len(texts), other[:3])
sys.exit(bool(bad or other))
