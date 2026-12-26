"""What the font marks in text the rules never saw.  heldout.py wiki.parquet tatoeba.tsv OUT.json"""
import json
import random
import re
import sys
from collections import Counter

import pyarrow.parquet as pq
import uharfbuzz as hb

F = hb.Font(hb.Face(hb.Blob.from_file_path("fonts/Ghalatyab-Regular.ttf")))
W = re.compile(r"[ء-يپچژکگۀی\u200c\u064b-\u0655]+")


def marks(t):
    """[(start, end)] of marked words or letters."""
    b = hb.Buffer()
    b.add_str(t)
    b.direction, b.script, b.language = "rtl", "Arab", "fa"
    hb.shape(F, b)
    on = sorted({i.cluster for i in b.glyph_infos if F.glyph_to_string(i.codepoint).startswith(("proofline", "codeline"))})
    out = []
    for m in W.finditer(t):
        k = [i for i in on if m.start() <= i < m.end()]
        if k:
            out.append((m.start(), m.end(), len(k) == 1 and t[k[0]] in "يك"))
    return out


if __name__ == "__main__":
    rng, src = random.Random(7), {"wiki": [], "tatoeba": []}
    p = pq.ParquetFile(sys.argv[1])
    for g in range(0, p.num_row_groups, 4):
        t = p.read_row_group(g, columns=["id", "text"]).to_pydict()
        for i, x in zip(t["id"], t["text"]):
            if i[-1] in "01":
                src["wiki"] += [s.strip() for s in re.split(r"(?<=[.!؟])\s+|\n", x) if 5 <= len(s.split()) <= 40][:6]
    src["tatoeba"] = [x.split("\t")[2].strip() for x in open(sys.argv[2])]
    out = {}
    for k, xs in src.items():
        rng.shuffle(xs)
        xs = xs[:20000]
        kinds, ex, n = Counter(), {}, 0
        for s in xs:
            n += len(W.findall(s))
            for a, b, ar in marks(s):
                w = "ي/ك" if ar else s[a:b]
                kinds[w] += 1
                ex.setdefault(w, []).append(s[max(0, a - 25) : a] + "[" + s[a:b] + "]" + s[b : b + 25])
        print(k, "sentences", len(xs), "words", n, "marks", sum(kinds.values()), "per 1000 words", round(1000 * sum(kinds.values()) / n, 1), kinds.most_common(45))
        for w in ("می", "نمی", "ها", "های", "تر", "ترین", "تری", "ای", "اش", "ام", "ایم", "اید", "اند"):
            print("  ", w, " | ".join(rng.sample(ex.get(w, []), min(7, len(ex.get(w, []))))))
        rare = [x for w, v in ex.items() if w not in json.load(open("rules/rules.json"))["loose"] and w not in json.load(open("rules/rules.json"))["after"] and w != "ي/ك" for x in v]
        print("   spelling", len(rare), " | ".join(rare[:60]))
        out[k] = xs
    json.dump(out, open(sys.argv[3], "w"), ensure_ascii=False)
