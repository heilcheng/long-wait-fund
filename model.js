// Long Wait Fund: the notebook's model, run in the browser. No server, no API calls.
// featurize() mirrors featurize() in notebook/long_wait.py line for line.
(function (root) {
  "use strict";
  const COLS = ["Type", "Age", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3", "MaturitySize", "FurLength",
    "Vaccinated", "Dewormed", "Sterilized", "Health", "Quantity", "Fee", "State", "VideoAmt", "PhotoAmt", "Description"];

  function featurize(r) {
    const f = {};
    const b = (x) => (x ? 1 : 0);
    f.dog = b(r.Type === 1);
    f.log_age = Math.log1p(r.Age); f.age_lt3 = b(r.Age < 3); f.age_ge36 = b(r.Age >= 36);
    f.mixed_breed = b(r.Breed1 === 307 || r.Breed2 === 307);
    f.pure_breed = b(r.Breed1 !== 307 && r.Breed2 === 0);
    f.two_breeds = b(r.Breed2 !== 0 && r.Breed2 !== r.Breed1);
    f.male = b(r.Gender === 1); f.mixed_gender = b(r.Gender === 3);
    for (let c = 1; c <= 7; c++) f["color1_" + c] = b(r.Color1 === c);
    f.n_colors = [r.Color1, r.Color2, r.Color3].filter((c) => c > 0).length;
    for (const m of [1, 3, 4]) f["size_" + m] = b(r.MaturitySize === m);
    for (const k of [2, 3]) f["fur_" + k] = b(r.FurLength === k);
    for (const c of ["Vaccinated", "Dewormed", "Sterilized"]) {
      f[c.toLowerCase() + "_yes"] = b(r[c] === 1); f[c.toLowerCase() + "_unknown"] = b(r[c] === 3);
    }
    f.injured = b(r.Health >= 2);
    f.log_qty = Math.log1p(r.Quantity - 1);
    f.fee_pos = b(r.Fee > 0); f.log_fee = Math.log1p(r.Fee);
    f.selangor = b(r.State === 41326); f.kl = b(r.State === 41401);
    f.log_photos = Math.log1p(r.PhotoAmt); f.no_photo = b(r.PhotoAmt === 0);
    f.video = b(r.VideoAmt > 0);
    const words = (r.Description || "").split(/\s+/).filter((w) => w.length > 0).length;
    f.log_desc_words = Math.log1p(words);
    return f;
  }

  function validate(r) {
    // Returns a cleaned copy plus a list of problems, so odd inputs never reach the model silently.
    const p = []; const c = Object.assign({}, r);
    const num = (k, lo, hi, dflt) => {
      let v = Number(c[k]);
      if (!Number.isFinite(v)) { p.push(k + " was not a number, used " + dflt); v = dflt; }
      if (v < lo) { p.push(k + " below " + lo + ", clipped"); v = lo; }
      if (v > hi) { p.push(k + " above " + hi + ", clipped"); v = hi; }
      c[k] = Math.round(v);
    };
    num("Type", 1, 2, 1); num("Age", 0, 255, 3); num("Breed1", 0, 307, 307); num("Breed2", 0, 307, 0);
    num("Gender", 1, 3, 1); num("Color1", 1, 7, 1); num("Color2", 0, 7, 0); num("Color3", 0, 7, 0);
    num("MaturitySize", 1, 4, 2); num("FurLength", 1, 3, 1); num("Vaccinated", 1, 3, 3); num("Dewormed", 1, 3, 3);
    num("Sterilized", 1, 3, 3); num("Health", 1, 3, 1); num("Quantity", 1, 20, 1); num("Fee", 0, 3000, 0);
    num("State", 41324, 41415, 41326); num("VideoAmt", 0, 8, 0); num("PhotoAmt", 0, 30, 0);
    c.Description = String(c.Description || "").slice(0, 6000);
    return { row: c, problems: p };
  }

  function predict(model, raw) {
    const { row, problems } = validate(raw);
    const f = featurize(row);
    const feats = model.features;
    const B = model.binary, D = model.days;
    const zb = feats.map((k, i) => (f[k] - B.mean[i]) / B.scale[i]);
    let s = B.intercept; for (let i = 0; i < zb.length; i++) s += B.coef[i] * zb[i];
    const pLong = 1 / (1 + Math.exp(-s));
    const zd = feats.map((k, i) => (f[k] - D.mean[i]) / D.scale[i]);
    const logits = D.coef.map((w, j) => w.reduce((a, wi, i) => a + wi * zd[i], D.intercept[j]));
    const mx = Math.max(...logits); const ex = logits.map((l) => Math.exp(l - mx)); const sum = ex.reduce((a, b) => a + b, 0);
    const probs = ex.map((e) => e / sum);
    const expDays = probs.reduce((a, pr, j) => a + pr * model.mid_days[j], 0);
    // which inputs push the chance of a long wait up or down most (coef times standardised value)
    const contrib = feats.map((k, i) => ({ k, v: B.coef[i] * zb[i], high: zb[i] > 0 })).sort((a, b) => Math.abs(b.v) - Math.abs(a.v));
    return { pLong, probs, expDays, matchTier: pLong >= model.top20_threshold, contrib: contrib.slice(0, 10), problems, row };
  }

  // Care budget. Prices are planning assumptions a shelter can edit, not measured costs.
  const PRICES = { dailyCare: 8, vaccine: { 1: 80, 2: 60 }, deworm: 15, sterilise: { 1: 250, 2: 150 }, vetCheck: 300 };
  function careBudget(row, expDays, prices) {
    const P = prices || PRICES; const q = row.Quantity; const items = [];
    const days = Math.max(7, Math.round(expDays));
    items.push({ label: days + " days of food and care x " + q, rm: days * P.dailyCare * q });
    if (row.Vaccinated !== 1) items.push({ label: "Vaccination x " + q, rm: P.vaccine[row.Type] * q, receipt: true });
    if (row.Dewormed !== 1) items.push({ label: "Deworming x " + q, rm: P.deworm * q, receipt: true });
    if (row.Sterilized !== 1) items.push({ label: "Sterilisation x " + q, rm: P.sterilise[row.Type] * q, receipt: true });
    if (row.Health >= 2) items.push({ label: "Vet check for injury", rm: P.vetCheck, receipt: true });
    const total = Math.round(items.reduce((a, it) => a + it.rm, 0) / 10) * 10;
    return { items, total };
  }

  const api = { featurize, validate, predict, careBudget, PRICES, COLS };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.LWF = api;
})(typeof window !== "undefined" ? window : globalThis);
