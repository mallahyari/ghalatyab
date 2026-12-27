"""Adds proofreading rules to Vazirmatn.  build_font.py [--notes]  ->  fonts/Ghalatyab-Regular.{ttf,woff2}

A mistake is drawn, never changed: a wrong word keeps its glyphs, and each one gets a red line glyph of the same width behind it
(blue for letters that look right but are typed with the Arabic code).
The line is a zero-width mark, so spacing, joining and vowel marks stay exactly as in Vazirmatn. Rules live in `calt`, on by default,
and come from rules/rules.json (made by rules/make.py). Text tagged as Arabic or Urdu gets no marks."""

import copy
import json
import sys
import unicodedata
from pathlib import Path

from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot

HERE = Path(__file__).parent
NOTES = "--notes" in sys.argv  # also draw the right letter under a wrong one, and an arc where a half-space is missing
NAME, VERSION = "Ghalatyab Notes" if NOTES else "Ghalatyab", "1.000"
LINE_Y, LINE_H = -900, 100
ARABIC = {"ي": "ی", "ك": "ک", "ى": "ی"}  # treated as the same letter when words are matched
LETTERS = "ءآأؤإئابةتثجحخدذرزسشصضطظعغفقكلمنهويىپچژکگۀی"
FILE = NAME.replace(" ", "") + "-Regular"
REACH = 48  # how many glyphs away a sign of Arabic text counts
NOTE_SIZE, NOTE_TOP, SPREAD = 0.68, -1000, 180  # the small letter under the line
CHUNK = 700  # rules per subtable: OpenType offsets are 16 bits


def single_maps(gsub):
    """All one-to-one substitutions in the font, as {glyph: set of glyphs}."""
    m = {}
    for lk in gsub.LookupList.Lookup:
        for s in lk.SubTable:
            s = getattr(s, "ExtSubTable", s)
            if getattr(s, "LookupType", None) == 1:
                for a, b in s.mapping.items():
                    m.setdefault(a, set()).add(b)
    return m


def letter_glyphs(f):
    """{letter: all glyphs it can be drawn with}, plus the joined lam-alef under 'لا'."""
    gsub, cmap = f["GSUB"].table, f.getBestCmap()
    m = single_maps(gsub)
    out = {}
    for ch in LETTERS:
        todo, seen = [cmap[ord(ch)]], set()
        while todo:
            g = todo.pop()
            if g not in seen:
                seen.add(g)
                todo += m.get(g, ())
        out[ch] = seen
    out["لا"], out["لآ"] = {"uniFEFB", "uniFEFC"}, {"uniFEF5", "uniFEF6"}
    out[" "] = {"space", "nbspace"}
    return out


def split(word):
    """Letters of a phrase as the font sees them: لا is one glyph."""
    out, i = [], 0
    while i < len(word):
        n = 2 if word[i : i + 2] in ("لا", "لآ") else 1
        out.append(word[i : i + n])
        i += n
    return out


def notes_for(wrong, right):
    """What to write under a misspelling: {glyph number: (its letter or لا, right letter, where)}, or {} if it is not a simple slip.
    where: (place across the glyph from 0 = left to 1 = right, shift)."""
    a, b = wrong, right.replace("\u200c", "")
    spots = []  # (letter number in a, right letter, place across that letter, shift)
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        if len(d) == 1:
            spots = [(d[0], b[d[0]], 0.5, 0)]
        elif len(d) == 2 and d[1] == d[0] + 1:  # two letters swapped: moved apart a little so they do not touch
            spots = [(d[0], b[d[0]], 0.5, SPREAD), (d[1], b[d[1]], 0.5, -SPREAD)]
    elif len(b) == len(a) + 1:
        i = next((i for i in range(len(b)) if b[:i] + b[i + 1 :] == a), None)
        if i is not None:  # a missing letter goes on the border where it belongs
            spots = [(i, b[i], 1, 0)] if i < len(a) else [(i - 1, b[i], 0, 0)]
    out, start = {}, 0
    for k, g in enumerate(split(a)):
        for i, letter, place, shift in spots:
            if start <= i < start + len(g):
                n = i - start  # inside لا the first letter is the right half
                x = (len(g) - 1 - n + place) / len(g)
                if k in out:
                    return {}
                out[k] = (g, letter, (x, shift))
        start += len(g)
    return out


def class_def(cls, d):
    c = cls()
    c.classDefs = d
    return c


def coverage(gs, order):
    c = ot.Coverage()
    c.glyphs = sorted(gs, key=order.index)
    return c


class Rules:
    """One contextual lookup. A rule is (letters before, word, letters after, mark it?); the first rule that fits wins."""

    def __init__(self, before, inside, after):
        self.defs, self.rules = (before, inside, after), []

    def add(self, back, word, ahead, mark):
        self.rules.append((back, word, ahead, mark))

    def subtables(self, order, add, always=()):
        """`always`: rules repeated at the top of every subtable, because each subtable is searched on its own."""
        out = []
        for k in range(0, max(1, len(self.rules)), CHUNK):
            sets = {}
            part = self.rules[k : k + CHUNK]
            first = {r[1][0] for r in part}
            for back, word, ahead, mark in [*(r for r in always if r[1][0] in first), *part]:
                r = ot.ChainSubClassRule()
                r.Backtrack, r.Input, r.LookAhead, r.SubstLookupRecord = back, word[1:], ahead, []
                r.BacktrackGlyphCount, r.GlyphCount, r.LookAheadGlyphCount = len(back), len(word), len(ahead)
                for pos in reversed(range(len(word))) if mark else ():
                    x = ot.SubstLookupRecord()
                    x.SequenceIndex, x.LookupListIndex = pos, mark.get(pos, add) if isinstance(mark, dict) else add
                    r.SubstLookupRecord.append(x)
                r.SubstCount = len(r.SubstLookupRecord)
                sets.setdefault(word[0], []).append(r)
            st = ot.ChainContextSubst()
            st.Format, st.Coverage = 2, ot.Coverage()
            st.Coverage.glyphs = sorted((g for g, c in self.defs[1].items() if c in sets), key=order.index)
            for name, d in zip(("BacktrackClassDef", "InputClassDef", "LookAheadClassDef"), self.defs):
                c = ot.ClassDef()
                c.classDefs = dict(d)
                setattr(st, name, c)
            st.ChainSubClassSet = []
            for c in range(max(self.defs[1].values()) + 1):
                cs = None
                if c in sets:
                    cs = ot.ChainSubClassSet()
                    cs.ChainSubClassRule, cs.ChainSubClassRuleCount = sets[c], len(sets[c])
                st.ChainSubClassSet.append(cs)
            st.ChainSubClassSetCount = len(st.ChainSubClassSet)
            out.append(st)
        return out


def main():
    data = json.loads((HERE / "rules/rules.json").read_text())
    f = TTFont(HERE / "sources/Vazirmatn-Regular.ttf")
    gsub, order, cmap = f["GSUB"].table, f.getGlyphOrder(), f.getBestCmap()
    glyphs = letter_glyphs(f)

    # one red line glyph per glyph width
    widths = {}
    for k, gs in glyphs.items():
        for g in gs if k != " " else ():
            widths.setdefault(f["hmtx"][g][0], f"proofline.{f['hmtx'][g][0]}")
    blue = {w: n.replace("proofline", "codeline") for w, n in widths.items()}  # looks right, but typed with an Arabic letter
    for w, name in [*widths.items(), *blue.items()]:
        pen = TTGlyphPen(None)
        pen.moveTo((-6, LINE_Y))
        for p in ((-6, LINE_Y + LINE_H), (w + 6, LINE_Y + LINE_H), (w + 6, LINE_Y)):
            pen.lineTo(p)
        pen.closePath()
        f["glyf"][name] = pen.glyph()
        f["hmtx"][name] = (0, -6)
        f["GDEF"].table.GlyphClassDef.classDefs[name] = 3
    # notes: (glyph of the wrong letter, right letter) -> small right letter centred under it; arcs reach over the space beside a loose word
    kin = lambda k: set().union(glyphs[k], *(glyphs[a] for a, p in ARABIC.items() if p == k))  # noqa: E731  with the Arabic forms
    notes, written, glyphset = {}, {}, f.getGlyphSet()  # written: (right letter, where) -> glyphs it can stand under

    def new_glyph(name, pen):
        f["glyf"][name] = pen.glyph()
        f["glyf"][name].recalcBounds(f["glyf"])
        f["hmtx"][name] = (0, f["glyf"][name].xMin)
        f["GDEF"].table.GlyphClassDef.classDefs[name] = 3
        return name

    def note(w, letter, where):
        x = round((w * where[0] + where[1]) / 40) * 40  # steps of 2% of the letter size: far fewer glyphs
        if (x, letter) not in notes:
            box, pen = BoundsPen(glyphset), TTGlyphPen(None)
            glyphset[cmap[ord(letter)]].draw(box)
            x0, _, x1, top = box.bounds
            k = NOTE_SIZE
            f_ = TransformPen(pen, (k, 0, 0, k, x - k * (x0 + x1) / 2, NOTE_TOP - k * top))
            deco = DecomposingRecordingPen(glyphset)
            glyphset[cmap[ord(letter)]].draw(deco)
            deco.replay(f_)
            notes[x, letter] = new_glyph(f"note.{len(notes)}.{ord(letter):04X}", pen)
        return notes[x, letter]

    def arc(x):
        """A shallow bow under the space centred at x."""
        if ("arc", x) not in notes:
            r, t, d, pen = f["hmtx"]["space"][0] / 2 + 170, 100, 330, TTGlyphPen(None)
            y = LINE_Y - 60
            pen.moveTo((round(x - r), y))
            pen.lineTo((round(x - r + t), y))
            pen.qCurveTo((round(x - r / 2), y - d + t), (round(x + r / 2), y - d + t), (round(x + r - t), y))
            pen.lineTo((round(x + r), y))
            pen.qCurveTo((round(x + r / 2), y - d - t), (round(x - r / 2), y - d - t), (round(x - r), y))
            pen.closePath()
            notes["arc", x] = new_glyph(f"note.arc.{len(notes)}", pen)
        return notes["arc", x]

    if NOTES:
        same = json.loads((HERE / "rules/rules.json").read_text())
        fixes = [*same["wrong"].items(), *same["mi_wrong"].items(), *((r[2], r[3]) for r in same["near"]), *((r[1], r[2]) for r in same["half_near"])]
        for g_, letter, where in sorted({n for m, w in fixes if w for n in notes_for(m, w).values()}):
            written.setdefault((letter, where), set()).update(kin(g_))
            for g in sorted(kin(g_)):
                note(f["hmtx"][g][0], letter, where)
        space = f["hmtx"]["space"][0]
        arc(-space / 2)
        for first in {w[0] for w in same["loose"] if w not in ("می", "نمی")} | {w[0] for w in same["after"]}:
            for g in kin(first):
                arc(f["hmtx"][g][0] + space / 2)
    layers = {n: 2 for n in notes.values()}
    f["COLR"] = buildCOLR({n: [(n, i)] for n, i in [*((n, i) for i, d in enumerate((widths, blue)) for n in d.values()), *layers.items()]}, version=0, glyphMap=f.getReverseGlyphMap(rebuild=True))
    f["CPAL"] = buildCPAL([[(0.86, 0.10, 0.10, 1.0), (0.10, 0.42, 0.90, 1.0), (0.02, 0.50, 0.25, 1.0)], [(1.0, 0.42, 0.38, 1.0), (0.45, 0.70, 1.0, 1.0), (0.40, 0.85, 0.55, 1.0)]])

    # classes: one number per letter, shared by the Arabic and Persian forms
    num = {k: i + 1 for i, k in enumerate(k for k in glyphs if k not in ARABIC)}
    num |= {a: num[p] for a, p in ARABIC.items()}
    of = {g: num[k] for k, gs in glyphs.items() for g in gs}
    code = lambda w: [num[x] for x in split(w)]  # noqa: E731
    DIGIT, END, sp = len(num) + 1, len(num) + 2, num[" "]
    letters = {g: 1 for k, gs in glyphs.items() if k != " " for g in gs} | {cmap[0x200C]: 1}
    forms, todo = single_maps(gsub), [g for c, g in cmap.items() if 0x620 <= c <= 0x6D5 and unicodedata.category(chr(c)) == "Lo"]
    while todo:  # letters of other languages also continue a word
        g = todo.pop()
        if g not in letters:
            letters[g] = 1
            todo += forms.get(g, ())
    digits = {cmap[b + i]: DIGIT for b in (0x30, 0x660, 0x6F0) for i in range(10)}
    ends = {cmap[ord(c)]: END for c in ".،؛:!؟)»«(\"" if ord(c) in cmap}
    around = of | digits | ends

    def lookup(kind, subs, flag=8):  # 8: look past vowel marks
        lk = ot.Lookup()
        lk.LookupType, lk.LookupFlag, lk.SubTable, lk.SubTableCount = kind, flag, subs, len(subs)
        gsub.LookupList.Lookup.append(lk)
        gsub.LookupList.LookupCount = len(gsub.LookupList.Lookup)
        return gsub.LookupList.LookupCount - 1

    add = ot.MultipleSubst()  # glyph -> glyph + its line
    add.mapping = {g: [g, widths[f["hmtx"][g][0]]] for g in of if of[g] != sp}
    ADD = lookup(2, [add])
    writers = {}

    def write(key, glyphs_, extra):
        """Lookup that adds the line and one more glyph."""
        if key not in writers:
            m = ot.MultipleSubst()
            m.mapping = {g: [g, widths[f["hmtx"][g][0]], extra(f["hmtx"][g][0])] for g in glyphs_}
            writers[key] = lookup(2, [m])
        return writers[key]

    def told(wrong_word, right):
        """How to mark a misspelling: the line, and with notes the right letter."""
        d = notes_for(wrong_word, right) if NOTES and right else {}
        return {k: write(n[1:], written[n[1:]], lambda w, n=n: note(w, n[1], n[2])) for k, n in d.items()} or True

    half_space = f["hmtx"]["space"][0] / 2

    def loose_end(w):
        return {len(split(w)) - 1: write(("next", w[-1]), kin(w[-1]), lambda _: arc(-half_space))} if NOTES else True

    def loose_start(w):
        return {0: write(("before", w[0]), kin(w[0]), lambda x: arc(x + half_space))} if NOTES else True

    def near(back, here, ahead, use=None):
        """A single-glyph rule on sets of glyphs; without `use` it only protects the glyph from later rules."""
        st = ot.ChainContextSubst()
        st.Format = 3
        cov = lambda gs: coverage(gs, order_all)  # noqa: E731
        st.BacktrackCoverage, st.InputCoverage, st.LookAheadCoverage = [cov(x) for x in back], [cov(here)], [cov(x) for x in ahead]
        st.BacktrackGlyphCount, st.InputGlyphCount, st.LookAheadGlyphCount = len(back), 1, len(ahead)
        st.SubstLookupRecord = []
        if use is not None:
            x = ot.SubstLookupRecord()
            x.SequenceIndex, x.LookupListIndex = 0, use
            st.SubstLookupRecord.append(x)
        st.SubstCount = len(st.SubstLookupRecord)
        return st

    # 0. «مِی» with its vowel is always wine, May or a name: its ی becomes a twin glyph that no rule knows
    twins = {g: g + ".own" for g in glyphs["ی"]}
    for g, t in twins.items():
        f["glyf"][t], f["hmtx"][t] = copy.deepcopy(f["glyf"][g]), f["hmtx"][g]
        f["GDEF"].table.GlyphClassDef.classDefs[t] = 1
    order_all = f.getGlyphOrder()
    twin = ot.SingleSubst()
    twin.mapping = twins
    TWIN = lookup(1, [twin])
    own = lookup(6, [near([{cmap[0x650]}, glyphs["م"]], set(twins), [], TWIN)], 0)

    # 1. small loose words and misspellings, but first the places where «می» is wine or May
    wine, mi = Rules(around, of, around), code("می")
    wine.add([sp, DIGIT], mi, [], False)
    wine.add([], mi, [sp, DIGIT], False)
    for w in data["after_mi"]:
        for stop in (sp, END):
            wine.add([], mi, [sp, *code(w), stop], False)
    for w in data["after_mi_open"]:
        wine.add([], mi, [sp, *code(w)], False)
    # «می» and «نمی» are marked only before a real space: Chrome cuts the text at a half-space in typing boxes, and then «می‌روم» looks like «می»
    gaps, mi_ = [sp, DIGIT], [num["ی"], num["م"]]  # here DIGIT stands for the half-space
    rev = lambda w: list(reversed(code(w)))  # noqa: E731
    with_half = of | {cmap[0x200C]: DIGIT}
    keep = Rules(with_half, of, letters)  # «نماز می‌گزارد»
    for c, w in data["keep"]:
        for no in ([], [num["ن"]]):
            for gap in gaps:
                keep.add([gap, *mi_, *no, sp, *rev(c)], code(w), [], False)
        for p in ("می", "نمی", "ب", "ن"):
            keep.add([sp, *rev(c)], code(p + w), [], False)
    # two real words that sound the same: the neighbour tells which one is meant («چرخه حیاط»)
    before, after = Rules(of, of, letters), Rules(letters, of, of)
    for side, c, w, fix in sorted(data["near"], key=lambda r: (code(r[2])[0], -len(r[2]), r)):
        if side == "before":
            before.add([sp, *rev(c)], code(w), [1], False)
            before.add([sp, *rev(c)], code(w), [], told(w, fix))
        else:
            after.add([1], code(w), [sp, *code(c)], False)
            after.add([], code(w), [sp, *code(c)], told(w, fix))
    joined = Rules(with_half, of, letters)  # «قانون‌گزار»
    for c, w, fix in sorted(data["half_near"], key=lambda r: (code(r[1])[0], -len(r[1]), r)):
        joined.add([DIGIT, *rev(c)], code(w), [1], False)
        joined.add([DIGIT, *rev(c)], code(w), [], told(w, fix))
    verb = Rules(letters, of, {g: 1 for g in glyphs[" "]})
    for w in ("نمی", "می"):
        verb.add([1], code(w), [], False)
        verb.add([], code(w), [1], loose_end(w))
    # verb forms that are wrong only after «می» («می گزارم», «می‌گزارم»; «سپاس‌گزارم» is right)
    ZW = DIGIT
    after_mi = Rules(of | {cmap[0x200C]: ZW}, of, letters)
    for w in sorted(data["mi_wrong"], key=lambda w: (code(w)[0], -len(w), w)):
        for gap in (sp, ZW):
            back = [gap, num["ی"], num["م"]]
            after_mi.add(back, code(w), [1], False)
            after_mi.add(back, code(w), [], told(w, data["mi_wrong"][w]))
    words = Rules(letters, of, letters)
    half = Rules({cmap[0x200C]: 1}, of, letters)  # misspelt verbs after a half-space («می‌گزاشتم»)
    for w in sorted(data["after_half"], key=lambda w: (code(w)[0], -len(w), w)):
        half.add([1], code(w), [1], False)
        half.add([1], code(w), [], told(w, data["wrong"][w]))
    # grouped by first letter, so a word only meets the subtables of its own letter; longer words first
    for w in sorted([*(w for w in data["loose"] if w not in ("می", "نمی")), *data["wrong"]], key=lambda w: (code(w)[0], -len(w), w)):
        words.add([], code(w), [1], False)  # the word goes on: not this one
        words.add([], code(w), [], told(w, data["wrong"][w]) if w in data["wrong"] else loose_start(w))
    inside = [([1], [c], [], False) for c in sorted(set(of.values())) if c != sp]  # never start in the middle of a word

    # 2. endings that need a half-space after certain words
    tail = Rules(around, of, letters)
    ends_ = sorted(data["after"], key=lambda s: -len(s))
    for s in ends_:
        tail.rules += [([sp, *reversed(code(w))], code(s), [], loose_start(s)) for w in data["after"][s]]
    # longer endings come first; each part then turns away words that merely start like the ending
    tails = []
    for s in ends_:
        part = Rules(around, of, letters)
        part.rules = [r for r in tail.rules if r[1] == code(s)]
        tails += part.subtables(order, ADD, [([], code(s), [1], False)])
    new = [own, lookup(6, wine.subtables(order, ADD) + keep.subtables(order, ADD) + joined.subtables(order, ADD) + before.subtables(order, ADD) + after.subtables(order, ADD) + verb.subtables(order, ADD) + after_mi.subtables(order, ADD) + half.subtables(order, ADD) + words.subtables(order, ADD, inside)), lookup(6, tails)]

    # 3. Arabic ي and ك get a blue line, but not next to a red one and not in Arabic text (ة or إ close by, or a word with ال)
    arab = ot.MultipleSubst()
    codes = glyphs["ي"] | glyphs["ك"]
    arab.mapping = {g: [g, blue[f["hmtx"][g][0]]] for g in codes}
    BLUE = lookup(2, [arab])
    every, sign, abc = set(order_all) - {".notdef"}, glyphs["ة"] | glyphs["إ"], {g for k, gs in glyphs.items() if k != " " for g in gs}
    skip = [near([], codes, [set(widths.values())])]
    skip += [near([], codes, [every] * n + [sign]) for n in range(REACH)] + [near([every] * n + [sign], codes, []) for n in range(REACH)]
    skip += [near([abc] * n + [glyphs["ل"], glyphs["ا"], every - abc], codes, []) for n in range(8)]
    new.append(lookup(6, skip + [near([], codes, [], BLUE)], 0))

    # switch the rules on for Persian and untagged text; Arabic and Urdu keep the original feature
    recs = gsub.FeatureList.FeatureRecord
    k = next(i for i, r in enumerate(recs) if r.FeatureTag == "calt")
    plain = copy.deepcopy(recs[k])
    recs.insert(k + 1, plain)
    gsub.FeatureList.FeatureCount = len(recs)
    recs[k].Feature.LookupListIndex += new
    recs[k].Feature.LookupCount = len(recs[k].Feature.LookupListIndex)
    for sr in gsub.ScriptList.ScriptRecord:
        for ls in [sr.Script.DefaultLangSys] + [x.LangSys for x in sr.Script.LangSysRecord]:
            if ls:
                ls.FeatureIndex = [i + (i > k) for i in ls.FeatureIndex]
        if sr.ScriptTag == "arab":
            ara = ot.LangSysRecord()
            ara.LangSysTag, ara.LangSys = "ARA ", copy.deepcopy(sr.Script.DefaultLangSys)
            sr.Script.LangSysRecord = sorted([*sr.Script.LangSysRecord, ara], key=lambda x: x.LangSysTag)
            sr.Script.LangSysCount = len(sr.Script.LangSysRecord)
            for x in sr.Script.LangSysRecord:
                x.LangSys.FeatureIndex = [k + 1 if i == k else i for i in x.LangSys.FeatureIndex]

    for rec in f["name"].names:
        if rec.nameID in (1, 3, 4, 6, 16):
            rec.string = rec.toUnicode().replace("Vazirmatn", NAME if rec.nameID != 6 else NAME.replace(" ", ""))
        elif rec.nameID == 5:
            rec.string = f"Version {VERSION}; based on Vazirmatn 33.003"
        elif rec.nameID == 10:
            rec.string = "Vazirmatn with proofreading rules: it underlines Persian spelling and half-space mistakes. " + rec.toUnicode()
    f["head"].fontRevision = float(VERSION)
    out = HERE / "fonts"
    out.mkdir(exist_ok=True)
    f.save(out / f"{FILE}.ttf")
    f.flavor = "woff2"
    f.save(out / f"{FILE}.woff2")
    print(len(words.rules), "word rules,", len(tail.rules), "ending rules,", len(widths), "line glyphs,",
          *(f"{p.name} {p.stat().st_size // 1024} KB" for p in sorted(out.glob(f"{FILE}.*"))))


if __name__ == "__main__":
    main()
