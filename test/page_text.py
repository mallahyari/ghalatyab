"""The demo's own words must carry no marks, except in its examples."""
import re
import sys

sys.path.insert(0, "test")
from heldout import marks  # noqa: E402

h = open("docs/index.html").read()
for s in re.findall(r">([^<>]*[آ-ی][^<>]*)<|'([^'`]*[آ-ی][^'`]*)'|`([^`]*[آ-ی][^`]*)`", h):
    s = "".join(s)
    for a, b, _ in marks(s):
        print(s[max(0, a - 15) : a] + "[" + s[a:b] + "]" + s[b : b + 15])
