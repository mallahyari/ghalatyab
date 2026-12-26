"""Same-sound words that are both real («حیات», «حیاط»): which one stands beside which neighbour.  near.py WIKI.parquet COUNTS.json LILAK_LEXICON -> rules/near.json
Articles whose id ends in 0 or 1 are left out, as in count.py."""
import json
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import pyarrow.parquet as pq

H = Path(__file__).parent.parent
U = json.load(open(sys.argv[2]))["uni"]
OK = re.compile(r"[ء-غف-يپچژکگۀی]+")
WORD = re.compile(r"[ء-غف-يپچژکگۀی\u200c]+")
MARKS = re.compile(r"[\u064b-\u0655\u0670\u0640]")
AR = str.maketrans("يكى", "یکی")
known = set(re.findall(r"[ء-یپچژکگ\u200c]+", Path(sys.argv[3]).read_text()))
known |= {x.split("\t")[0] for x in (H / "sources/hazm-words.dat").read_text().splitlines() if x.split("\t")[1:] != ["0", "0"]}
swap = {c: [x for x in g if x != c] for g in ("زذضظ", "سصث", "تط", "هح", "غق") for c in g} | {"ع": ["ا"], "آ": ["ا"]}


def alike(w):
    for i, c in enumerate(w):
        yield from (w[:i] + x + w[i + 1 :] for x in swap.get(c, ()))
    if "خوا" in w:
        yield w.replace("خوا", "خا", 1)


pairs = {(a, w) for w in known if len(w) > 2 and U.get(w, 0) >= 100 and OK.fullmatch(w) for a in alike(w) if a in known}
P = {x for p in pairs for x in p}


def work(g):
    t, c = pq.ParquetFile(sys.argv[1]).read_row_group(g, columns=["id", "text"]).to_pydict(), Counter()
    for i, x in zip(t["id"], t["text"]):
        if i[-1] in "01":
            continue
        x, prev = MARKS.sub("", x).translate(AR), None
        for m in WORD.finditer(x):
            if prev and m.start() == prev.end() + 1 and x[prev.end()] == " " and (m[0] in P or prev[0] in P):
                c[prev[0], m[0]] += 1
            prev = m
    return c


if __name__ == "__main__":
    T = Counter()
    with Pool(6) as p:
        for c in p.imap_unordered(work, range(pq.ParquetFile(sys.argv[1]).num_row_groups)):
            T.update(c)
    side = defaultdict(Counter)  # word -> {(before or after, neighbour): times}
    for (x, y), n in T.items():
        side[y]["before", x] += n
        side[x]["after", y] += n
    N, out, dropped = sum(U.values()), {}, []
    for a, b in sorted(pairs):
        prior = (U.get(b, 0) + 1) / (U.get(a, 0) + 1)
        # the neighbour belongs strongly with b (30 times chance), is not an everyday word, and is hardly ever seen beside a
        got = {c: n for c, n in side[b].items() if n >= 5 and len(c[1]) > 2 and OK.fullmatch(c[1]) and U.get(c[1], 0) <= 30000
               and n * N >= 30 * U[b] * U.get(c[1], 1) and n >= 10 * (side[a][c] + 0.5) * max(1, prior / 10)}
        # two accepted spellings of one word («امپراطوری») share their neighbours
        shared = sum(min(n, 3) for c, n in side[a].items() if U.get(c[1], 0) <= 30000 and side[b][c] >= 3)
        total = sum(min(n, 3) for c, n in side[a].items() if U.get(c[1], 0) <= 30000)
        if got and total and shared / total > 0.25:
            dropped.append(f"{a}/{b}")
            continue
        for (where, c), n in got.items():
            k = (where, c, a)
            if n > out.get(k, (0, ""))[0]:
                out[k] = (n, b)
    print("rules", len(out), "words", len({k[2] for k in out}), "dropped as variants:", dropped)
    json.dump(sorted([w, c, a, b] for (w, c, a), (n, b) in out.items()), open(H / "rules/near.json", "w"), ensure_ascii=False, indent=0)
