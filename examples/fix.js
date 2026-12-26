// Corrects Persian text with the same rules as the font.
//   node examples/fix.js "کتاب را روی میز گزاشتم"
//   node examples/fix.js < letter.txt
const fs = require("fs"), path = require("path");
const rules = JSON.parse(fs.readFileSync(path.join(__dirname, "../rules/rules.json"), "utf8"));
const fix = require("../docs/fix.js")(rules);

const text = process.argv[2] ?? fs.readFileSync(0, "utf8");
const { text: out, fixed, left } = fix(text);
console.log(out.replace(/\n$/, ""));
console.error(`${fixed} fixed, ${left} marked but left for you`);
