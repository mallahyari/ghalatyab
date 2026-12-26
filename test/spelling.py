"""Misspelling rules on real mistakes: FAspell (pupils and typists) and food-delivery comments.  spelling.py FASPELL.csv COMMENTS.csv"""
import csv
import json
import re
import sys
from collections import Counter

R = json.load(open("rules/rules.json"))
wrong, loose = R["wrong"], set(R["loose"])
AR = str.maketrans("يكى", "یکی")
SAME = ["زذضظ", "سصث", "تط", "هح", "غق", "اعآ"]
key = lambda w: "".join(next((g[0] for g in SAME if c in g), c) for c in w)  # noqa: E731
rows = [[x.translate(AR).strip() for x in r[:2]] for r in csv.reader(open(sys.argv[1])) if len(r) > 1][1:]
rows = [r for r in rows if " " not in r[0] + r[1]]
snd = [r for r in rows if key(r[0]) == key(r[1]) and r[0] != r[1]]
print("FAspell single words", len(rows), "found", sum(a in wrong for a, _ in rows), "| same-sound mistakes", len(snd), "found", sum(a in wrong for a, _ in snd), "right fix", sum(wrong.get(a) == b for a, b in snd), "wrong fix", [f"{a}>{wrong[a]} not {b}" for a, b in rows if wrong.get(a) and wrong[a] != b])
print("   missed same-sound:", [f"{a}>{b}" for a, b in snd if a not in wrong][:40])
print("   correct words wrongly marked:", sorted({b for _, b in rows if b in wrong}))
n, c, ex = 0, Counter(), {}
for r in csv.reader(open(sys.argv[2])):
    t = r[0].translate(AR)
    for m in re.finditer(r"[ء-یپچژکگۀی\u200c]+", t):
        n += 1
        if m[0] in wrong:
            c[m[0]] += 1
            ex.setdefault(m[0], t[max(0, m.start() - 20) : m.end() + 15])
print("comments words", n, "marks", sum(c.values()), "different", len(c), "per 1000", round(1000 * sum(c.values()) / n, 2))
for w, k in c.most_common(90):
    print(k, w, ">", wrong[w], "|", ex[w])
