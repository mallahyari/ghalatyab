# Ghalatyab · غلط یاب

**A Persian font that underlines your mistakes.** No app, no AI model, no internet: the rules are inside the font.

![Typing in Ghalatyab: red lines appear under the mistakes, then one button fixes them](images/typing.gif)

[فارسی](README.fa.md) · [Examples](examples/) · [How it was tested](RESULTS.md)

## What it marks

| You type | Line | Correct |
|---|---|---|
| می روم، کتاب ها، بزرگ تر | red: missing half-space | می‌روم، کتاب‌ها، بزرگ‌تر |
| حاظر، گزاشتم، میخاستم | red: a letter that sounds the same | حاضر، گذاشتم، می‌خواستم |
| کیفبت، استفده | red: typing slip in a common word | کیفیت، استفاده |
| چرخه حیاط، حیات مدرسه | red: real word, wrong neighbour | چرخه حیات، حیاط مدرسه |
| اين (Arabic ي or ك) | blue: looks right, wrong letter code | این |
| می ناب، نماز می‌گزارم | none: these are correct | |

There are two fonts:
- **Ghalatyab** draws only the lines.
- **Ghalatyab Notes** also writes the right letter, small and green, under the wrong one: «ذ» under «گزاشتم», «و» under «خاهر». A small green bow under a space means
  "join these two with a half-space". When the font knows no simple fix there is only the red line. Give it generous line spacing (about 2.5).

![Typing in Ghalatyab Notes: the right letters appear in green under the red lines](images/notes.gif)

The same sentence in both (right: Ghalatyab, left: Ghalatyab Notes):

![The two fonts side by side](images/two-fonts.png)

The fonts only draw. They never change your text: copy it and you get exactly what you typed.

## By the numbers

| | |
|---|---|
| Misspellings the font knows | **50,541** |
| – a letter that sounds the same (ز ذ ض ظ, س ص ث, ت ط, ه ح, غ ق, ا ع آ) | 33,338 |
| – another wrong letter | 9,095 |
| – two letters swapped | 3,643 |
| – a letter missing | 1,365 |
| – marked, but with no sure correction | 3,100 |
| Different correct words behind them | 14,312 |
| Real words marked only beside certain neighbours («چرخه حیاط», «سپاس گذارم») | 2,616 word pairs |
| The same after a half-space («قانون‌گزار») | 251 word pairs |
| Words after which a separate ending is marked («بزرگ تر», «رفته ایم») | 2,977 word and ending pairs |
| Text counted to make the rules | 23.7 million words of Persian Wikipedia, 208,918 different words |
| Dictionaries used as a check | Hazm and Lilak, about 100,000 words together |
| Size of the web font | Ghalatyab 523 KB, Ghalatyab Notes 620 KB |
| Time to lay out a sentence | about 0.5 ms |

The font stores the mistakes, not a full dictionary, so a wrong word it has never seen gets no line.

## Use it

**On your computer:** install [`fonts/Ghalatyab-Regular.ttf`](fonts/Ghalatyab-Regular.ttf) or [`fonts/GhalatyabNotes-Regular.ttf`](fonts/GhalatyabNotes-Regular.ttf) and choose *Ghalatyab* or *Ghalatyab Notes* in your editor.
The app must support OpenType contextual rules and colour fonts. Checked: Chrome, Firefox, and the engines behind Safari and TextEdit.
Not checked yet: Microsoft Word and Windows apps.
Google Docs does not work, because it does not accept your own fonts: correct the text on the [demo page](https://mallahyari.github.io/ghalatyab/) and paste it back.

**On a web page:**
```css
@font-face { font-family: Ghalatyab; src: url(Ghalatyab-Regular.woff2) format("woff2"); }
textarea { font-family: Ghalatyab; }
```
**In a box people type in,** Chrome can keep an old line after an edit. These lines make it draw again:
```js
let flip = false;
box.addEventListener("input", () => {
  flip = !flip;
  box.style.fontFeatureSettings = flip ? '"calt" 1' : '"calt" 1, "kern" 1';
});
```
**To correct text,** use the same rules from JavaScript:
```sh
node examples/fix.js "کتاب را روی میز گزاشتم"     # کتاب را روی میز گذاشتم
```
The demo page with a "fix and copy" button is [`docs/index.html`](docs/index.html).

## Honest limits
- **No line does not mean correct.** On a public list of real mistakes it finds 204 of 344 same-sound mistakes, but only 567 of 3,810 mistakes of any kind.
- It can be wrong, mostly on names and rare words.
- It knows words and the word beside them, not grammar or meaning.
- Ghalatyab Notes can suggest the wrong letter when the mark itself is wrong. With tight line spacing its letters can touch the next line.
- In typing boxes, Chrome cuts words at a half-space, so «قانون‌گزار» gets no line there.
- In Safari's plain text boxes a loose «می» gets no line.
- Only the Regular weight exists. The web font is 523 KB (Notes: 620 KB).

## How it works
A font may swap letter shapes depending on their neighbours; that is how Persian letters join. Ghalatyab uses the same feature (OpenType `calt`)
to add a zero-width line behind the letters of a wrong word. It knows about 50,000 misspellings, 2,600 neighbour rules and the half-space rules.
None of the word lists were typed by hand: they come from counts in 24 million words of Persian Wikipedia, checked against dictionaries.

## Build and test
```sh
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python build_font.py && .venv/bin/python build_font.py --notes     # one to two minutes each
.venv/bin/python docs/build.py
.venv/bin/python test/test_rules.py && .venv/bin/python test/test_notes.py && node test/fix_cases.js
```
`rules/` has the scripts that made the rules (`count.py`, `cited.py`, `near.py`, `make.py`); their inputs are named at the top of each file.

## Credits and licence
Letters from [Vazirmatn](https://github.com/rastikerdar/vazirmatn) by Saber Rastikerdar. Idea from [Geist Proof](https://geist-proof.sam.ink/), which does this
for English. Word lists from Hazm and Lilak. Details in [THIRD_PARTY.md](THIRD_PARTY.md).
The font is under the [SIL Open Font License](OFL.txt), the code under [MIT](LICENSE).
