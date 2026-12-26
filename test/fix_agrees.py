"""The fixer and the font must agree: after fixing, only words without a safe correction may still be marked, and clean text must not change."""
import json
import subprocess
import sys

sys.path.insert(0, "test")
from heldout import marks  # noqa: E402

for src, xs in json.load(open(sys.argv[1])).items():
    json.dump(xs[:8000], open("build/in.json", "w"))
    subprocess.run(["node", "test/fix_cases.js", "build/in.json", "build/out.json"], check=True)
    out = json.load(open("build/out.json"))
    still = quiet = 0
    ex = []
    for a, r in zip(xs, out):
        m, n = marks(a), marks(r["text"])
        if len(n) > r["left"]:
            still += 1
            ex.append("LEFT " + r["text"][max(0, n[0][0] - 20) : n[0][1] + 15])
        if not m and r["text"] != a:
            quiet += 1
            ex.append("CHANGED UNMARKED " + a[:60])
    print(src, "sentences", len(out), "changed", sum(r["text"] != a for a, r in zip(xs, out)), "still marked", still, "changed though unmarked", quiet)
    print("\n".join(ex[:14]))
