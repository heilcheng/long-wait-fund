// Checks that app/model.js gives the same numbers as the Python notebook on 25 held-out listings.
const fs = require("fs"); const path = require("path");
const dir = process.argv[2] || "nb_out";
const LWF = require(path.resolve(__dirname, "../app/model.js"));
const M = JSON.parse(fs.readFileSync(path.join(dir, "model.json")));
const cases = JSON.parse(fs.readFileSync(path.join(dir, "reference_cases.json")));
let worstP = 0, worstD = 0;
for (const c of cases) {
  const o = LWF.predict(M, c.row);
  worstP = Math.max(worstP, Math.abs(o.pLong - c.p_long)); worstD = Math.max(worstD, Math.abs(o.expDays - c.exp_days));
}
// edge cases must not throw or produce NaN
const edge = [{}, { Type: 9, Age: -4, Quantity: 0, Fee: "abc", Description: null }, { Type: 2, Age: 1e9, PhotoAmt: 99 }];
for (const e of edge) { const o = LWF.predict(M, e); if (!Number.isFinite(o.pLong) || !Number.isFinite(o.expDays)) { console.log("FAIL edge", e); process.exit(1); } }
console.log(JSON.stringify({ n: cases.length, max_abs_diff_p: worstP, max_abs_diff_days: worstD }));
process.exit(worstP < 1e-6 && worstD < 1e-4 ? 0 : 1);
