# How Ghalatyab was tested (December 2026)

| Check | Result |
|---|---|
| Rule tests (`test/test_rules.py`), including that all letter shapes equal Vazirmatn's | 117 of 117 |
| Fixer tests (`test/fix_cases.js`) | 35 of 35 |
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

## Ghalatyab Notes
Same rules, plus a small green letter or bow. `test/test_notes.py` checks 38 cases of what is written, and that everything except the notes equals the plain font:
no difference in 50,842 texts (every known misspelling, and held-out sentences when their file is given). Of the 50,541 misspellings, 47,404 get a letter; the others have no sure or no simple fix.
Speed: about 540 µs per sentence (plain font about 490). Pictures looked right in Chrome, Firefox and WebKit. Whether readers find the notes clear has not been tested.

## «گزار» and «گذار» (added after a reader's report)
«نمازگذار», «سپاسگذارم» and «برگذار» were missed. The dictionaries and counts now decide for 53 first parts which of the two is right, and the other is marked.
In 30 million words of Wikipedia this adds 190 marks, in 1.6 million words of food comments 79 (57 of them «سپاسگذارم»), in 144,000 words of everyday sentences 4.
The list of marked words was read through and no correct one was found. The FAspell and speed figures above were measured before this addition.
