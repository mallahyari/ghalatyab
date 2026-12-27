/* Corrects what the font marks, with the same rules (rules.js). fixPersian(text) -> {text, fixed, left}
   `left` counts marked words that have no safe correction: the writer has to look at those. */
(function (root) {
  const Z = "\u200c", L = "ء-غف-يپچژکگۀی", M = "\u064b-\u0655\u0670", W = `[${L}][${L}${M}]*`;
  const bare = w => w.replace(new RegExp(`[${M}]`, "g"), "").replace(/[يى]/g, "ی").replace(/ك/g, "ک");
  function make(R) {
    const loose = new Set(R.loose), wine = new Set(R.after_mi), half = new Set(R.after_half), ends = Object.keys(R.after);
    const tails = Object.fromEntries(ends.map(e => [e, new Set(R.after[e])]));
    const after = (w, e) => { for (let i = 0; i < w.length - 2; i++) if (tails[e].has(w.slice(i))) return true; return false; };
    const near = new Map(R.near.map(([side, c, w, b]) => [side + c + " " + w, b])), pairs = new Set(R.near.map(r => r[2])), keep = new Set(R.keep.map(r => r.join(" ")));
    const joined = new Map(R.half_near.map(([c, w, b]) => [c + Z + w, b]));  // «قانون‌گزار»
    const last = s => bare((s.match(new RegExp(`([${L}${M}]+)[ \\u00a0]$`)) || [])[1] || ""), first = s => bare((s.match(new RegExp(`^[ \\u00a0]([${L}${M}]+)`)) || [])[1] || "");
    return function (text) {
      let fixed = 0, left = 0;
      // Arabic letters, except in Arabic text
      text = text.replace(new RegExp(`[${L}${M}]*[يك][${L}${M}]*`, "g"), (w, at) => {
        if (/[ةإ]/.test(text.slice(Math.max(0, at - 48), at + w.length + 48)) || /^ال/.test(w)) return w;
        fixed++;
        return w.replace(/ي/g, "ی").replace(/ك/g, "ک");
      });
      // misspellings
      text = text.replace(new RegExp(`(?<![${L}${M}])${W}(?![${L}${Z}])`, "g"), (w, at, all) => {
        const b0 = bare(w), left_ = all.slice(Math.max(0, at - 40), at);
        if (pairs.has(b0)) {
          const right = first(all.slice(at + w.length, at + w.length + 40));
          let b = near.get("before" + last(left_) + " " + b0);
          for (let n = right.length; !b && n > 2; n--) b = near.get("after" + right.slice(0, n) + " " + b0);
          if (b) { fixed++; return b; }
        }
        if (all[at - 1] === Z) {
          const c = bare((left_.match(new RegExp(`([${L}${M}]+)${Z}$`)) || [])[1] || "");
          for (let i = 0; i < c.length - 1; i++) { const b = joined.get(c.slice(i) + Z + b0); if (b) { fixed++; return b; } }
        }
        const own = left_.replace(/ن?می[ \u00a0\u200c]$/, "");
        if (keep.has(last(own) + " " + b0) || keep.has(last(left_) + " " + b0.replace(/^(ن?می|ب|ن)/, ""))) return w;
        const mi = R.mi_wrong[b0];
        if (mi && /(^|[^ء-ی\u200cپچژکگ])ن?می[ \u00a0\u200c]$/.test(bare(all.slice(Math.max(0, at - 6), at)))) { fixed++; return mi; }
        const c = all[at - 1] === Z && !half.has(bare(w)) ? undefined : R.wrong[bare(w)];
        if (c === undefined) return w;
        if (!c) { left++; return w; }
        fixed++;
        return c;
      });
      // half-spaces: words with single spaces between them, right to left in reading order
      const parts = text.split(new RegExp(`(${W}(?:${Z}${W})*)`));
      for (let i = 1; i < parts.length; i += 2) {
        const w = bare(parts[i]), next = parts[i + 2], gap = parts[i + 1], before = parts[i - 1];
        const one = g => g === " " || g === "\u00a0";
        if (w === "می" || w === "نمی") {
          const own = /^مِ/.test(parts[i]) || (w === "می" && (/[0-9۰-۹٠-٩][ \u00a0]$/.test(before) || /^[ \u00a0][0-9۰-۹٠-٩]/.test(gap) || (next && one(gap) && wine.has(bare(next)))));
          if (own) continue;
          if (next && one(gap)) { parts[i + 1] = Z; fixed++; } else if (/^[ \u00a0]/.test(gap)) left++;
        } else if (loose.has(w) || (tails[w] && i > 1 && one(before) && after(bare(parts[i - 2]).split(Z).pop(), w))) {
          if (i > 1 && one(before)) { parts[i - 1] = Z; fixed++; } else left++;
        }
      }
      return { text: parts.join(""), fixed, left };
    };
  }
  if (typeof module !== "undefined") module.exports = make;
  else root.fixPersian = make(root.PERSIAN_RULES);
})(this);
