"""Single words that Persian Wiktionary takes from a printed dictionary (Moin, Amid, Dehkhoda) or the Persian Academy.  cited.py DUMP.xml.bz2 OUT.txt
Only used to leave words out; entries without a source are sometimes misspellings («ملاحضه»)."""
import bz2
import re
import sys

AR = str.maketrans("يكى", "یکی")
title, body, out = "", [], set()
for line in bz2.open(sys.argv[1], "rt", encoding="utf-8"):
    if "<title>" in line:
        title, body = re.sub(r"[\u064b-\u0655\u0670\u0640]", "", line.split("<title>")[1].split("</title>")[0]).translate(AR), []
    elif "</page>" in line:
        if re.fullmatch("[ء-یپچژکگ]+", title) and re.search("معین|عمید|دهخدا|فرهنگستان", "".join(body)):
            out.add(title)
    else:
        body.append(line)
open(sys.argv[2], "w").write("\n".join(sorted(out)))
print("cited words", len(out))
