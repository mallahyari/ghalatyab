"""Copies the font and rules next to the demo page."""
import json
import shutil
from pathlib import Path

H = Path(__file__).parent
r = json.loads((H.parent / "rules/rules.json").read_text())
(H / "rules.js").write_text("self.PERSIAN_RULES=" + json.dumps(r, ensure_ascii=False, separators=(",", ":")) + ";\n")
shutil.copy(H.parent / "fonts/Ghalatyab-Regular.woff2", H / "Ghalatyab-Regular.woff2")
