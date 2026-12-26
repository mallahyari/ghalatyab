"""Counts words and possible split words in Persian Wikipedia.  count.py PARQUET OUT.json
Articles whose id ends in 0 or 1 are left out: they are the untouched test text."""
import json
import re
import sys
from collections import Counter
from multiprocessing import Pool

import pyarrow.parquet as pq

Z = "\u200c"
WORD = re.compile(r"[ء-غف-يپچژکگۀی\u200c]+")
MARKS = re.compile(r"[\u064b-\u0655\u0670\u0640]")
AR = str.maketrans("يكى", "یکی")
SUF = {"ها", "های", "هایی", "هایم", "هایت", "هایش", "هایمان", "هایتان", "هایشان", "تر", "ترین", "تری", "ام", "ای", "ایم", "اید", "اند", "ات", "اش", "است"}


def work(a):
    path, rg = a
    t = pq.ParquetFile(path).read_row_group(rg, columns=["id", "text"]).to_pydict()
    uni, sp = Counter(), Counter()
    for i, x in zip(t["id"], t["text"]):
        if i[-1] in "01":
            continue
        x = MARKS.sub("", x).translate(AR)
        prev = end = None
        for m in WORD.finditer(x):
            w = m[0].strip(Z)
            uni[w] += 1
            if prev and m.start() == end + 1 and x[end] == " ":
                if prev in ("می", "نمی") or w in SUF:
                    sp[prev + " " + w] += 1
            prev, end = w, m.end()
    return uni, sp


if __name__ == "__main__":
    n = pq.ParquetFile(sys.argv[1]).num_row_groups
    U, P = Counter(), Counter()
    with Pool(6) as p:
        for u, s in p.imap_unordered(work, [(sys.argv[1], i) for i in range(n)]):
            U.update(u)
            P.update(s)
    print("words", sum(U.values()), "different", len(U), "split pairs", sum(P.values()))
    json.dump({"uni": {k: v for k, v in U.items() if v > 1}, "split": P}, open(sys.argv[2], "w"), ensure_ascii=False)
