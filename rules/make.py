"""Turns counts into rules.  make.py COUNTS.json LILAK_LEXICON SUBTITLE_COUNTS CITED_WORDS  ->  rules/rules.json
Nothing here is typed by hand except the small loose words themselves; exceptions and word lists come from the counts."""
import json
import re
import sys
from pathlib import Path

H = Path(__file__).parent.parent
Z = "\u200c"
d = json.load(open(sys.argv[1]))
U, P = d["uni"], d["split"]
OK = re.compile(r"[ء-غف-يپچژکگۀی]+")
joined = lambda a, b: U.get(a + Z + b, 0)  # noqa: E731
verbs = [r.split("#")[0] for r in (H / "sources/hazm-verbs.dat").read_text().split() if "#" in r]
dic = {x.split("\t")[0] for x in (H / "sources/hazm-words.dat").read_text().splitlines()}
lilak = set(re.findall(r"[ء-یپچژکگ\u200c]+", Path(sys.argv[2]).read_text()))
# Hazm also lists words nobody uses, with frequency 0 and no word class; among them are plain misspellings («هتی», «اثب»)
known = lilak | {x.split("\t")[0] for x in (H / "sources/hazm-words.dat").read_text().splitlines() if x.split("\t")[1:] != ["0", "0"]}
dic |= lilak

# 1. small words that are wrong on their own
loose = ["ها", "های", "هایی", "هایم", "هایت", "هایش", "هایمان", "هایتان", "هایشان", "ترین", "می", "نمی"]
# «می» also means wine and May: words that follow it often and never with a half-space
after_mi = sorted(b for k, v in P.items() for a, b in [k.split(" ")] if a == "می" and v >= 5 and not joined("می", b) and OK.fullmatch(b)
                  and not any(joined("می", b[:-n]) >= 50 for n in (1, 2)))

# 2. endings that are wrong only after certain words: the half-space spelling must be the usual one
after = {}
for s in ("تر", "تری", "ای", "اش", "ام", "ایم", "اید", "اند"):
    w = {k[: -len(s) - 1] for k in U if k.endswith(Z + s) and U[k] >= 5 and U[k] >= P.get(k[: -len(s) - 1] + " " + s, 0)}
    if s in ("تر", "تری"):
        w |= {k.rsplit(Z, 1)[0] for k in U if k.endswith((Z + "تر", Z + "ترین")) and U[k] >= 5}
    if s in ("ام", "ایم", "اید", "اند"):
        w |= {v + "ه" for v in verbs if len(v) > 1}
    w = {x.rsplit(Z, 1)[-1] for x in w}
    w = {x for x in w if len(x) > 2 and OK.fullmatch(x)}
    after[s] = sorted(x for x in w if not any(x[i:] in w for i in range(1, len(x) - 2)))  # a shorter ending covers it

# 3. spelling: letters that sound the same swapped in a common word, giving something no dictionary knows and almost nobody writes
swap = {c: [x for x in g if x != c] for g in ("زذضظ", "سصث", "تط", "هح", "غق", "اع") for c in g} | {"آ": ["ا"]}
ENDS = ["ان", "ات", "ها", "های", "تان", "مان", "شان", "ام", "اش", "ای", "م", "ت", "ش", "ی", "ند", "ید", "یم", "ه", "تر", "یان"]
built = lambda m: any(m.endswith(e) and len(m) > len(e) + 1 and m[: -len(e)] in dic for e in ENDS)  # noqa: E731  a real word + ending
wrong = {}
for w, n in U.items():
    if n < 200 or len(w) < 4 or not OK.fullmatch(w) or w not in dic:
        continue
    for i, c in enumerate(w):
        for x in swap.get(c, ()):
            m = w[:i] + x + w[i + 1 :]
            if m not in dic and not built(m) and U.get(m, 0) * (400 if c != "آ" else 8) <= n and U.get(wrong.get(m), 0) < n:
                wrong[m] = w
# how often a word is said in film subtitles: casual Persian, only used to leave words out
spoken = {}
for row in open(sys.argv[3]):
    a, _, b = row.rstrip("\n").rpartition(" ")
    a = re.sub("[\u064b-\u0655\u0670\u0640]", "", a).translate(str.maketrans("يكى", "یکی"))
    spoken[a] = spoken.get(a, 0) + int(b)

ENDS2 = [*ENDS, "و", "ون", "مون", "تون", "شون", "ا", "ک", "یی", "ن", "د"]

# 3b. the same slips in all past forms of common verbs («گزاشتم»), whether or not an encyclopedia uses that form, and in less common words;
# also خا for the silent و of خوا. A verb counts as common by all its forms together.
def alike(w):
    for i, c in enumerate(w):
        yield from (w[:i] + x + w[i + 1 :] for x in swap.get(c, ()) if c not in "آا")
    if "خوا" in w:
        yield w.replace("خوا", "خا", 1)


FORMS = ["", "م", "ی", "یم", "ید", "ند", "ه", "ن"]
stems = {v for v in verbs if len(v) > 2 and OK.fullmatch(v)}
real = {n + v + e for v in stems for e in FORMS for n in ("", "ن")}
more, weight = {}, {}
for v in stems:
    if sum(U.get(v + e, 0) for e in FORMS) >= 200:
        NEG = ("", "ن") if sum(U.get("ن" + v + e, 0) for e in FORMS) >= 5 else ("",)
        for x in alike(v):
            # a dictionary may list the wrong form; believe it only if somebody writes it
            for m, w in ((n + x + e, n + v + e) for e in FORMS for n in NEG):
                if m not in real and len(m) > 3 and not (m in dic and U.get(m, 0)) and U.get(m, 0) * 100 <= sum(U.get(v + e, 0) for e in FORMS):
                    more[m], weight[w] = w, sum(U.get(v + e, 0) for e in FORMS)
verb_slips = set(more)
LESS = 100  # a word this common gets the slips too
for w, n in U.items():
    if n >= (20 if "خوا" in w else LESS) and len(w) > 3 and w in dic and OK.fullmatch(w):
        for m in alike(w):
            if m not in dic and m not in real and not built(m) and U.get(m, 0) * 400 <= n and U.get(more.get(m), 0) < n:
                more[m] = w
for m, w in more.items():
    if m not in wrong and spoken.get(m, 0) <= max(1, spoken.get(w, 0) / 20):
        wrong[m] = w
# 3d. present forms («میگزارم», «بگزارند»): whole words, and what follows «می» with a space or half-space
now = {}
for r in (H / "sources/hazm-verbs.dat").read_text().split():
    v = r.split("#")[-1]
    if "#" in r and len(v) > 1 and OK.fullmatch(v):
        now[v] = 0
PEOPLE = ["م", "ی", "د", "یم", "ید", "ند"]
for v in now:
    now[v] = sum(U.get(p + v + e, 0) for p in ("می" + Z, "نمی" + Z, "ب") for e in PEOPLE)
mi_wrong = {}
for v, n in now.items():
    for x in alike(v) if n >= 200 else ():
        if now.get(x, 0) * 50 > n:
            continue  # two real verbs
        for e in PEOPLE:
            if x + e not in mi_wrong and U.get("می" + Z + x + e, 0) * 50 <= n:
                mi_wrong[x + e] = v + e
            for p, q in (("می", "می" + Z), ("نمی", "نمی" + Z), ("ب", "ب"), ("ن", "ن")):
                m, w = p + x + e, q + v + e
                if (m not in known or x in now) and m not in wrong and U.get(m, 0) * 50 <= n and spoken.get(m, 0) <= max(2, spoken.get(p + v + e, 0) / 8):
                    wrong[m], weight[w] = w, n
                    verb_slips.add(m)
use = lambda v: sum(U.get(p + Z + v + e, 0) for p in ("می", "نمی") for e in FORMS[:6])  # noqa: E731
for v in stems:  # past forms written together with «می»
    if use(v) >= 100:
        for x in alike(v):
            for e in FORMS[:6] if (use(x) * 50 <= use(v) if x in stems else True) else ():
                for p in ("می", "نمی"):
                    wrong.setdefault(p + x + e, p + Z + v + e)
                    verb_slips.add(p + x + e)
print("present forms", len(mi_wrong))

cited = set(open(sys.argv[4]).read().split())  # real but rare words («تغلب»), from rules/cited.py
ours = known | cited
RARE = 20  # the correct words are a limited set: down to this count, an unknown word that sounds like one of them is a slip («لسه»)
# 3c. the same slips that the filters above keep out because of such dictionary entries («هتی», and «مصلمان» as «مصل» + «مان»):
# enough if no dictionary really knows the word and practically nobody writes or says it
# A real word with an ending («سرتان», your head) must be far rarer in both kinds of text than the word it sounds like.
says = lambda m: any(m.endswith(e) and len(m) - len(e) > 1 and m[: -len(e)] in known and U.get(m[: -len(e)], 0) >= 50 for e in ENDS2[:-2])  # noqa: E731
for w, n in U.items():
    if n >= RARE and len(w) > 2 and w in known and OK.fullmatch(w):
        for m in alike(w) if "آ" not in w else [*alike(w), w.replace("آ", "ا", 1)]:
            if (m not in known and m.replace("ئ", "ی").replace("ؤ", "و") not in known and m not in real and m not in wrong and (U.get(m, 0) * 400 <= n or n < 400 and U.get(m, 0) <= 5 and U.get(m, 0) * 10 <= n)
                    and not (m.startswith("ال") and w[0] != "آ" and m[2:] in ours)  # «الغاب»
                    and not (m in cited and n + spoken.get(w, 0) < 3000) and not (says(m) and n < 400 and U.get(m, 0) > 1)
                    and not (m in dic and U.get(m, 0) + spoken.get(m, 0) > max(1, n / 10 if n < 400 else 1))  # listed and in use: a rare word of its own
                    and spoken.get(m, 0) * (200 if says(m) else 20) <= spoken.get(w, 0) and (len(m) > 4 or U.get(m, 0) * 4000 <= n or n < 400) and (len(m) > 3 or not spoken.get(m, 0))):
                wrong[m] = w

# casual «انقدر» is short for «این‌قدر», not a slip for «آنقدر»
for k in [k for k in wrong if k.startswith("ان") and U.get("این" + k[2:], 0) + joined("این", k[2:]) >= 20]:
    del wrong[k]

# «نماز می‌گزارد» is right: a real but rare verb keeps its spelling after the words it forms compounds with («نمازگزار», «سپاس‌گزار»)
keep = set()
for x in {f[: -len(e)] for f in mi_wrong for e in PEOPLE if f.endswith(e)} & set(now):
    v = next(mi_wrong[x + e][: -len(e)] for e in PEOPLE if x + e in mi_wrong)
    for c in {w[: -len(x)].strip(Z) for w, n in U.items() if n >= 4 and w.endswith(x)}:
        if len(c) > 2 and c in known and U.get(c + x, 0) + joined(c, x) > U.get(c + v, 0) + joined(c, v):
            keep |= {(c, x + e) for e in PEOPLE}
sounds = set(wrong)
# 4. typing slips in the commonest words: a letter missing, doubled or swapped with the next, or the key beside it.
# Left out: anything a dictionary knows, a real word + ending or prefix, two real words run together, the beginning of a longer word
# (the line would flash while typing), and anything people do write, in Wikipedia or in film subtitles (casual Persian; only used to leave words out).
TOP, DOUBLES = 1200, 0  # how many of the commonest words get slips, and how many of those a doubled letter
beside = {}
for row in ("ضصثقفغعهخحجچ", "شسیبلاتنمکگ", "ظطزرذدپو"):
    for a, b in zip(row, row[1:]):
        beside.setdefault(a, []).append(b)
        beside.setdefault(b, []).append(a)


def slips(w, double):
    for i in range(1, len(w) - 1):
        yield w[:i] + w[i + 1 :]
    for i in range(len(w) - 1):
        yield w[:i] + w[i + 1] + w[i] + w[i + 2 :]
    for i, c in enumerate(w):
        yield from (w[:i] + x + w[i + 1 :] for x in beside.get(c, ()))
        if double:
            yield w[:i] + c + w[i:]


common = lambda x: x in dic and U.get(x, 0) >= 200  # noqa: E731
built2 = lambda m: (any(m.endswith(e) and len(m) - len(e) >= 2 and m[: -len(e)] in dic for e in ENDS2)  # noqa: E731
                    or any(m.startswith(e) and len(m) - len(e) >= 3 and m[len(e) :] in dic for e in ("ب", "ن", "می", "نمی", "و", "بی", "نا", "ال"))
                    or any(common(m[:i]) and common(m[i:]) for i in range(3, len(m) - 2)))
begins = {w[:i] for w, n in U.items() if n >= 20 for i in range(1, len(w))}
sound = len(wrong)
for r, w in enumerate(sorted((w for w in U if len(w) > 4 and common(w) and OK.fullmatch(w)), key=lambda w: -U[w])[:TOP]):
    for m in slips(w, r < DOUBLES):
        n = U.get(m, 0)
        if (m not in wrong and m not in dic and len(m) > 3 and m not in begins and n < 20 and n * 1000 <= U[w]
                and spoken.get(m, 0) <= max(1, spoken.get(w, 0) / 300) and not built2(m)):
            wrong[m] = w
print("sound-alike", sound, "typing slips", len(wrong) - sound)

# a fix is offered only if no other common word is one letter away; otherwise the word is marked without a suggestion
near = {}
for w, n in U.items():
    if n >= 200 and w in dic:
        for i in range(len(w) + 1):
            near.setdefault(w[:i] + "?" + w[i:], set()).add(w)
            if i < len(w):
                near.setdefault(w[:i] + "?" + w[i + 1 :], set()).add(w)
                near.setdefault(w[:i] + w[i + 1 :], set()).add(w)
for m, w in wrong.items():
    if "آ" in w and m == w.replace("آ", "ا", 1):
        continue  # ا for آ is by far the likeliest slip
    if m in verb_slips:
        continue  # and so is a letter with the same sound in a verb
    ease = 4 if m in sounds and len(m) > 4 else 1  # and in other words of some length, unless the rival is much commoner
    other = 0.1 if m in sounds else 10  # rivals with a letter more or less
    ks = [m] + [m[:i] + "?" + m[i + 1 :] for i in range(len(m))] + [m[:i] + m[i + 1 :] for i in range(len(m))]
    rivals = {x for k in ks for x in near.get(k, ())} - {w}
    if m in sounds:  # another letter counts as a rival only if it sounds the same or sits beside the written one
        rivals = {x for x in rivals if len(x) > 2 and len(x) != len(m) or len(x) == len(m) and all(a == b or b in swap.get(a, ()) or b in beside.get(a, ()) for a, b in zip(m, x))}
    if any(U[x] / ease * (2 if len(x) == len(m) else 1000 if "ع" in w and "ع" not in m else other) >= weight.get(w, U.get(w, 0)) for x in rivals if x[0] == m[0] or x[0] == w[0]):
        wrong[m] = ""
# 5. «گزار» (to perform: «نمازگزار») and «گذار» (to place: «قانون‌گذار») at the end of a compound. The dictionaries and counts say which one a first
# part takes; the other one is marked, written together, with a half-space or with a space. Rare compounds count too, because this is a very common mistake.
A, B = "گزار", "گذار"
part = re.compile(f"([^{Z}]+){Z}?({A}|{B})")
seen = {}
for words_, weigh in ((U, lambda w: U[w]), (known, lambda w: 0)):
    for w in words_:
        if m := re.match(part, w):
            e = seen.setdefault(m[1], {A: [0, False], B: [0, False]})[m[2]]
            e[0] += weigh(w)
            e[1] |= w in known
compound, half_near, near_more = [], [], []
for c, e in sorted(seen.items()):
    good, bad = sorted((A, B), key=lambda x: (e[x][0], e[x][1]), reverse=True)
    n, listed = e[good]
    if (c not in known or not OK.fullmatch(c) or len(c) < 2 or c.endswith("می") or n < 20 and c + "گ" in known  # «ریگ‌زار», «خلنگ‌زار»
            or not (n >= 20 or listed and n >= 2) or not listed and n < 30 or e[bad][0] * (20 if n >= 100 else 5) > n or e[bad][1] and e[bad][0] > 10):  # «کارگذار» is a word of its own
        continue
    small = len(c) < 3 or c in ("فرو", "باز")  # verb particles: «بر گذار» may be "on the transition"
    compound.append((c, good, n, e[bad][0]))
    for end in ("", "ی", "ان") if small else ("", "ی", "ان", "م", "یم"):
        half_near.append([c, bad + end, good + end])
        if not small:
            near_more.append(["before", c, bad + end, good + end])
        if c[-1] != "ه" and c + bad + end not in real:
            wrong[c + bad + end] = c + good + end
print("compounds", len(compound), compound)
# of those, the ones that never begin a verb need no space after them («می ناب» at the end of a line)
starts = [k[3:] for k, v in U.items() if k.startswith("می" + Z) and v >= 5]
whole = [w for w in after_mi if len(w) > 2 and not any(v.startswith(w) for v in starts)]
out = {"loose": loose, "after_mi": after_mi, "after_mi_open": whole, "after": after, "wrong": dict(sorted(wrong.items())),
       "after_half": sorted(m for m, w in wrong.items() if m in more and m in verb_slips and m[0] != "ن"), "mi_wrong": dict(sorted(mi_wrong.items())),
       "keep": sorted(keep), "near": json.loads((H / "rules/near.json").read_text()) + near_more, "half_near": half_near}  # also wrong after «می‌»
(H / "rules/rules.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))
print("exceptions after می:", after_mi)
print("no suggestion for", sum(not w for w in wrong.values()))
print({k: len(v) for k, v in after.items()}, "misspellings", len(wrong), "| seen:", sorted(((U[m], m, w) for m, w in wrong.items() if m in U), reverse=True)[:60])
