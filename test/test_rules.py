"""What the font marks, checked with HarfBuzz (Chrome, Firefox, Android). Also: everything except the lines must equal Vazirmatn."""
import sys
from pathlib import Path

import uharfbuzz as hb

H = Path(__file__).parent.parent
load = lambda p: hb.Font(hb.Face(hb.Blob.from_file_path(str(p))))  # noqa: E731
NEW, OLD = load(H / "fonts/Ghalatyab-Regular.ttf"), load(H / "sources/Vazirmatn-Regular.ttf")


def shape(font, t):
    b = hb.Buffer()
    b.add_str(t)
    b.guess_segment_properties()
    hb.shape(font, b)
    return [(font.glyph_to_string(i.codepoint), i.cluster, p.x_advance, p.x_offset, p.y_offset) for i, p in zip(b.glyph_infos, b.glyph_positions)]


def marked(t):
    """The text with [ ] around red parts and { } around blue ones."""
    sh = shape(NEW, t)
    col = {g[1]: g[0][0] for g in sh if g[0].startswith(("proofline", "codeline"))}  # p red, c blue
    first = {g[1] for g in sh}
    out, was = "", ""
    for i, c in enumerate(t):
        now = col.get(i, "") if i in first else was
        if now != was:
            out += {"p": "]", "c": "}", "": ""}[was] + {"p": "[", "c": "{", "": ""}[now]
        out, was = out + c, now
    return out + {"p": "]", "c": "}", "": ""}[was]


CASES = [  # brackets show what must be marked
    "من [می] روم خانه", "او [نمی] خواهد بیاید", "[می] رود.", "[می] خوام برم", "من می‌روم خانه", "نمی‌خواهد", "قدیمی روم", "آدمی رفت", "می ناب است", "کتاب را روی میز [گزاشتم]", "[گزاشت]", "روی میز [میگزارم]", "[می] [گزارم]", "می‌[گزارم]", "نمی‌[گزارند]", "سپاس‌گزارم", "سپاسگزارم", "خدمتگزار", "گزارش", "[میخاستم]", "[لسه] ام درد می‌کند", "لثه", "سبحانه", "نعوذ", "تغلب", "[مضخرف]", "[افتضاه]", "چرخه [حیاط]", "چرخه حیات", "[حیاط] وحش", "حیات وحش", "[حیات] مدرسه", "حیاط مدرسه", "حیاط", "حیات", "نماز می‌گزارد", "نماز میگزارم", "میز [میگزارم]", "سپاس می‌گزارم", "برمی‌خاست", "سرتان", "حائض", "مؤنس", "مهرم", "[نگزاشتم]", "کتاب را گذاشتم", "[علیرقم]", "سپاسگزارم", "برگزار شد", "می‌گذاشتم", "کتاب‌ها", "[همچنبن]", "[کیفبت] غذا", "[هسنتد]", "[استفده] کرد", "کیفیتی", "پایتون", "همچن", "می ناب", "[می] سازد",
    "در ۵ می به دنیا آمد", "می ۲۰۲۰ بود", "می و مطرب", "[می] ورزد", "کتاب [ها]", "کتاب [های] من", "کتاب‌ها", "کتاب هادی", "بچه [هایشان] آمدند", "راهها",
    "عل{ي} آمد", "{ك}تاب", "ا{ي}ن {ك}ار", "در مِی ماه", "انقدر خوب", "[ادرس] من", "وسیاە", "مدينة جديدة في لبنان", "بين سنتي جدة", "درر التيجان", "قبل الإسلام (عشرة مجلدات)، طبعت في بيروت بين سنتي", "دايرة المعارف", "ب{ي}ن الملل", "کتاب علی", "[مي] روم", "سلام دنیا", "سال [ها]", "لا می‌روم",
    "کرده [اند]", "کرده [ام]", "رفته [ایم] و", "کرده‌اند", "کرده اندیشه", "راک اند", "حرفه [ای]", "خانه [اش] بود", "ای دوست", "به ای میل", "بزرگ [تر] از", "بزرگ‌تر",
    "مهم [ترین] کار", "لباس تر", "[گزاشته] بود", "[حاظر] شد", "[تولانی]", "حاضر شد", "گذاشته بود", "مَن [می] رَوَم", "صعودی", "مسئله این است", "خانه ایجاد شد", "گذشته ایرانی", "سرتان درد", "خانه ترکیه", "شده اما", "بلا [ها]", "[توانسط].",
]


def main():
    bad = 0
    for want in CASES:
        t = want.translate({ord(c): None for c in "[]{}"})
        got = marked(t)
        same = [(g[0].removesuffix(".own"), *g[1:]) for g in shape(NEW, t) if not g[0].startswith(("proofline", "codeline"))] == shape(OLD, t)
        ok = got == want and same
        bad += not ok
        print("ok  " if ok else "FAIL", got, "" if ok else f"| wanted {want} | same shapes {same}")
    print("failed", bad, "of", len(CASES))
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
