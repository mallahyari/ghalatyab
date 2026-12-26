# How Ghalatyab was tested (December 2026)

| Check | Result |
|---|---|
| Rule tests (`test/test_rules.py`), including that all letter shapes equal Vazirmatn's | 117 of 117 |
| Fixer tests (`test/fix_cases.js`) | 30 of 30 |
| Same-sound mistakes in FAspell (pupils and typists) | 204 of 344 found, 195 with FAspell's own correction |
| All single-word mistakes in FAspell | 567 of 3,810 found |
| 318,000 words of food-delivery comments | 357 spelling marks, 95 different words; most of the ones read were real mistakes |
| Fixer against font, 16,000 sentences | 2 sentences keep an unexplained mark; none changes without a mark |
| 300 sentences in a typing box against normal text, Chrome | same lines in all |
| 80 edits with real key presses, Chrome and Firefox | no line left behind |

**A native speaker's judgement, on an early version.** 106 marks: 94% right in Wikipedia text and 93% in everyday sentences, with 0.1 and 1.8 false
marks per 1,000 words (the second missed the limit of 1). All 80 half-space marks were right; most of the disagreement was about Arabic letters,
which look identical and now get their own blue line. This test was not repeated on the final version.

**Known weak spots.** In 2.9 million words of Wikipedia the last round of rules added 73 marks, about half on real words or names, such as «راحب».
Of removed half-spaces, an early version found 41%; compounds such as «دانش آموختگان» are not covered. Some of the test text was read while fixing
bugs, so these numbers are a little kinder than a fresh test would be. FAspell mistakes were never used to make rules, but the list was looked at
between versions.
