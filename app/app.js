// Long Wait Fund demo app. All state lives in this browser (localStorage); payments are simulated.
(function () {
  "use strict";
  const $ = (s, el) => (el || document).querySelector(s);
  const $$ = (s, el) => Array.from((el || document).querySelectorAll(s));
  const KEY = "lwf-demo-v1";
  const SPONSOR = { name: "Kibble & Co (invented sponsor)", pool: 5000 };
  const MATCH_CAP = 300, DONOR_CAP = 100, MIN_GIFT = 10, RATE_LIMIT = 3, RATE_WINDOW_MS = 60000, SETTLE_MS = 1200;
  const BREEDS = {
    1: [[307, "Mixed breed"], [141, "Labrador Retriever"], [205, "Shih Tzu"], [179, "Poodle"], [218, "Terrier"], [109, "Golden Retriever"], [103, "German Shepherd"], [20, "Beagle"], [213, "Spitz"], [189, "Rottweiler"]],
    2: [[266, "Domestic Short Hair"], [265, "Domestic Medium Hair"], [264, "Domestic Long Hair"], [299, "Tabby"], [292, "Siamese"], [285, "Persian"], [254, "Calico"], [243, "American Shorthair"], [247, "Bengal"], [307, "Mixed breed"]]
  };
  const COLOURS = { 1: "#2b2b2b", 2: "#8a5a3b", 3: "#d9a441", 4: "#e8cf6a", 5: "#efe2c4", 6: "#9a9a9a", 7: "#f5f5f5" };
  // [label when the field is above its average, label when below]; empty means not worth saying
  const WORDS = {
    log_age: ["older age", "young age"], dog: ["", ""], age_lt3: ["under 3 months old", ""], age_ge36: ["3 years or older", ""],
    pure_breed: ["a known breed", ""], mixed_breed: ["mixed breed", ""], log_photos: ["more photos", "few photos"], no_photo: ["no photos", ""],
    log_desc_words: ["longer description", "short description"], sterilized_yes: ["already sterilised", "not sterilised yet"],
    vaccinated_yes: ["already vaccinated", "not vaccinated yet"], fee_pos: ["has an adoption fee", "no adoption fee"], log_fee: ["higher fee", "no or low fee"],
    log_qty: ["group listing", "single animal"], kl: ["listed in Kuala Lumpur", ""], selangor: ["listed in Selangor", ""], injured: ["injury", ""],
    size_3: ["large size", ""], size_1: ["small size", ""], fur_2: ["medium fur", ""], fur_3: ["long fur", ""], color1_1: ["black coat", ""],
    color1_7: ["white coat", ""], video: ["has a video", ""]
  };
  let MODEL = null;
  let S = load();

  function load() {
    try { const s = JSON.parse(localStorage.getItem(KEY)); if (s && s.v === 1) return s; } catch (e) { /* fresh state below */ }
    return { v: 1, pets: [], gifts: [], log: [], poolUsed: 0, recent: [] };
  }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* private mode: keep in memory */ } }
  const rm = (x) => "RM " + Math.round(x).toLocaleString("en-MY");
  const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function avatar(p) {
    const c1 = COLOURS[p.Color1] || "#999", c2 = COLOURS[p.Color2] || c1;
    const ears = p.Type === 2 ? '<path d="M18 30 L26 8 L38 24 Z M82 30 L74 8 L62 24 Z" fill="' + c1 + '"/>'
      : '<ellipse cx="20" cy="36" rx="10" ry="20" fill="' + c2 + '"/><ellipse cx="80" cy="36" rx="10" ry="20" fill="' + c2 + '"/>';
    return '<svg viewBox="0 0 100 100" class="av" role="img" aria-label="' + (p.Type === 2 ? "cat" : "dog") + ' illustration">' + ears +
      '<circle cx="50" cy="55" r="34" fill="' + c1 + '" stroke="#0002"/><ellipse cx="50" cy="68" rx="16" ry="12" fill="' + c2 + '"/>' +
      '<circle cx="38" cy="50" r="4" fill="' + (p.Color1 === 1 ? "#ffd75e" : "#222") + '"/><circle cx="62" cy="50" r="4" fill="' + (p.Color1 === 1 ? "#ffd75e" : "#222") + '"/>' +
      '<ellipse cx="50" cy="63" rx="5" ry="3.5" fill="#222"/></svg>';
  }

  function scorePet(p) {
    const out = LWF.predict(MODEL, p);
    const bud = LWF.careBudget(out.row, out.expDays);
    return Object.assign({}, p, { pLong: out.pLong, expDays: out.expDays, match: out.matchTier, goal: bud.total, budget: bud.items, contrib: out.contrib });
  }

  function allPets() {
    const base = window.DEMO_PETS.map((p, i) => Object.assign({ id: "demo" + i, raised: 0, created: i }, p));
    return base.concat(S.pets).map((p) => {
      const s = scorePet(p);
      if (p.lockedP !== undefined) { s.pLong = Math.min(s.pLong, p.lockedP); s.match = s.pLong >= MODEL.top20_threshold; }
      s.raised = S.gifts.filter((g) => g.pet === p.id && g.status === "settled").reduce((a, g) => a + g.amount + g.matched, 0);
      s.matchedSoFar = S.gifts.filter((g) => g.pet === p.id).reduce((a, g) => a + g.matched, 0);
      return s;
    });
  }

  function waitLabel(pl) {
    if (pl >= 0.5) return ["Likely long wait", "hi"];
    if (pl >= 0.3) return ["Could wait a while", "mid"];
    return ["Likely adopted soon", "lo"];
  }

  function renderPool() {
    const left = Math.max(0, SPONSOR.pool - S.poolUsed);
    $("#poolStrip").innerHTML = '<div><b>' + esc(SPONSOR.name) + '</b> matching pool: ' + rm(left) + ' of ' + rm(SPONSOR.pool) + ' left</div>' +
      '<div class="bar"><span style="width:' + (100 * left / SPONSOR.pool).toFixed(1) + '%"></span></div>';
  }

  function renderBoard() {
    renderPool();
    let pets = allPets();
    if ($("#onlyMatch").checked) pets = pets.filter((p) => p.match);
    const mode = $("#sort").value;
    pets.sort(mode === "need" ? (a, b) => b.pLong - a.pLong : mode === "goal" ? (a, b) => (b.raised / b.goal) - (a.raised / a.goal) : (a, b) => (b.created || 0) - (a.created || 0));
    $("#cards").innerHTML = pets.map((p) => {
      const [lab, cls] = waitLabel(p.pLong); const pct = Math.min(100, 100 * p.raised / p.goal);
      const sp = p.Type === 2 ? "Cat" : "Dog"; const age = p.Age >= 12 ? Math.floor(p.Age / 12) + " y" : p.Age + " mo";
      return '<article class="card">' + avatar(p) +
        '<div class="body"><h3>' + esc(p.name) + '</h3><div class="meta">' + sp + (p.Quantity > 1 ? " x " + p.Quantity : "") + ', ' + age + ' &middot; ' + esc(p.rescuer || "") + '</div>' +
        '<div class="tags"><span class="tag ' + cls + '">' + lab + ': ' + Math.round(100 * p.pLong) + '% chance of 100+ days</span>' + (p.match ? '<span class="tag match">Gifts doubled</span>' : '') + '</div>' +
        '<p class="desc">' + esc(p.Description || "") + '</p>' +
        '<div class="goal"><div class="bar"><span style="width:' + pct.toFixed(1) + '%"></span></div><small>' + rm(p.raised) + ' of ' + rm(p.goal) + ' care budget (about ' + Math.round(p.expDays) + ' expected days)</small></div>' +
        '<button class="primary give" data-id="' + esc(p.id) + '">Sponsor ' + esc(p.name.split(" ")[0]) + '</button></div></article>';
    }).join("") || '<p class="muted">No pets match this filter.</p>';
    $$(".give").forEach((b) => b.addEventListener("click", () => openCheckout(b.dataset.id)));
  }

  // ---- checkout (simulated) ----
  let current = null;
  function openCheckout(id) {
    current = allPets().find((p) => p.id === id); if (!current) return;
    $("#payTitle").textContent = "Sponsor " + current.name;
    const left = Math.max(0, SPONSOR.pool - S.poolUsed); const capLeft = Math.max(0, MATCH_CAP - current.matchedSoFar);
    $("#payMatch").textContent = current.match && left > 0 && capLeft > 0 ? "Matched: " + SPONSOR.name + " adds the same amount, up to " + rm(Math.min(left, capLeft)) + " more for this pet." : "This pet is not in the matched group, or its match is used up. Your gift still goes to its care.";
    const week = Math.round(LWF.PRICES.dailyCare * 7 * (current.Quantity || 1));
    $("#amounts").innerHTML = [[week, "1 week of care"], [week * 4, "1 month"], [25, ""], [50, ""]].map(([a, t], i) =>
      '<label class="amt"><input type="radio" name="amt" value="' + a + '"' + (i === 0 ? " checked" : "") + '> ' + rm(a) + (t ? ' <small>' + t + '</small>' : '') + '</label>').join("");
    $("#payCustom").value = ""; $("#payName").value = ""; $("#payHp").value = ""; $("#payMsg").textContent = ""; $("#payBtn").disabled = false;
    $("#checkout").showModal();
  }

  function logAbuse(kind, detail) { S.log.unshift({ t: new Date().toISOString(), kind, detail }); S.log = S.log.slice(0, 50); save(); }

  $("#payForm").addEventListener("submit", (e) => {
    if (e.submitter && e.submitter.value === "cancel") return;
    e.preventDefault();
    const custom = Number($("#payCustom").value); const radio = $('input[name="amt"]:checked');
    const amount = custom > 0 ? Math.round(custom) : Number(radio ? radio.value : 0);
    const now = Date.now(); S.recent = S.recent.filter((t) => now - t < RATE_WINDOW_MS);
    if ($("#payHp").value) { logAbuse("honeypot", "hidden field filled, gift dropped"); $("#payMsg").textContent = "Something went wrong. Please try again."; return; }
    if (!Number.isFinite(amount) || amount < MIN_GIFT) { logAbuse("small gift", rm(amount || 0) + " refused"); $("#payMsg").textContent = "The smallest gift is RM 10, because a fixed card fee of RM 1 would take too much of a smaller one."; return; }
    if (amount > 5000) { $("#payMsg").textContent = "For gifts above RM 5,000 please contact the shelter directly."; return; }
    if (S.recent.length >= RATE_LIMIT) { logAbuse("rate limit", "4th gift inside a minute blocked"); $("#payMsg").textContent = "Too many gifts from this device in a minute. Please wait a moment."; return; }
    S.recent.push(now);
    const left = Math.max(0, SPONSOR.pool - S.poolUsed);
    const donorUsed = S.gifts.reduce((a, x) => a + (x.matched || 0) + (x.pending || 0), 0);  // one device = one donor in the demo
    const capLeft = Math.max(0, Math.min(MATCH_CAP - current.matchedSoFar, DONOR_CAP - donorUsed));
    if (current.match && capLeft === 0 && left > 0) logAbuse("donor cap", "match skipped: RM 100 monthly match per donor reached");
    const g = { id: "g" + now, pet: current.id, petName: current.name, amount, matched: 0, pending: current.match ? Math.min(amount, left, capLeft) : 0,
      pLong: current.pLong, donor: ($("#payName").value || "Anonymous").slice(0, 40), t: new Date().toISOString(), status: "pending" };
    S.gifts.push(g); save();
    $("#payBtn").disabled = true; $("#payMsg").textContent = "Payment pending (simulated). The match is added only once it settles.";
    setTimeout(() => {
      g.status = "settled"; g.matched = g.pending; S.poolUsed += g.matched; delete g.pending; save();
      $("#payMsg").textContent = "Thank you. " + rm(amount) + (g.matched ? " plus " + rm(g.matched) + " from the sponsor" : "") + " is now in " + current.name + "'s care fund.";
      renderBoard(); renderSponsor();
      setTimeout(() => { if ($("#checkout").open) $("#checkout").close(); }, 1600);
    }, SETTLE_MS);
  });

  // ---- rescuer form ----
  function formRow() {
    const f = new FormData($("#petForm")); const r = {};
    for (const [k, v] of f.entries()) r[k] = v;
    for (const k of LWF.COLS) if (k !== "Description" && r[k] !== undefined) r[k] = Number(r[k]);
    r.Breed2 = r.Breed2 || 0; r.Color3 = 0;
    return r;
  }
  function fillBreeds() {
    const t = Number($('[name="Type"]').value); const keep = Number($("#breedSel").value);
    $("#breedSel").innerHTML = BREEDS[t].map(([id, n]) => '<option value="' + id + '"' + (id === keep ? " selected" : "") + '>' + n + '</option>').join("");
  }
  function why(contrib) {
    const lab = (c) => (WORDS[c.k] ? WORDS[c.k][c.high ? 0 : 1] : "");
    return contrib.filter((c) => lab(c)).slice(0, 3).map((c) =>
      '<li class="' + (c.v > 0 ? "up" : "down") + '">' + (c.v > 0 ? "Points to a longer wait: " : "Points to a quicker adoption: ") + lab(c) + '</li>').join("");
  }
  function renderPreview() {
    const r = formRow(); const out = LWF.predict(MODEL, r); const bud = LWF.careBudget(out.row, out.expDays);
    const [lab, cls] = waitLabel(out.pLong);
    $("#preview").innerHTML = '<h3>What the model sees</h3>' +
      '<div class="big ' + cls + '">' + Math.round(out.pLong * 100) + '%</div><div>chance of still waiting after 100 days (' + lab.toLowerCase() + ')</div>' +
      '<div class="probs">' + ["same day", "1 week", "1 month", "1 to 3 months", "100+ days"].map((n, i) =>
        '<div><span style="height:' + Math.max(2, out.probs[i] * 120).toFixed(0) + 'px"></span><small>' + n + '<br>' + Math.round(out.probs[i] * 100) + '%</small></div>').join("") + '</div>' +
      '<p>About <b>' + Math.round(out.expDays) + ' days</b> of care expected within the next 100.</p>' +
      '<ul class="why">' + why(out.contrib) + '</ul>' +
      '<h3>Care budget ' + rm(bud.total) + '</h3><ul class="budget">' + bud.items.map((it) => '<li><span>' + esc(it.label) + (it.receipt ? ' <small>(paid against receipt)</small>' : '') + '</span><span>' + rm(it.rm) + '</span></li>').join("") + '</ul>' +
      '<p class="' + (out.matchTier ? "match" : "muted") + '">' + (out.matchTier ? "In the top fifth for expected wait: gifts to this pet will be matched." : "Not in the matched group. Donors can still sponsor this pet.") + '</p>' +
      (out.problems.length ? '<p class="warn">Fixed inputs: ' + esc(out.problems.join("; ")) + '</p>' : '') +
      '<p class="fine">Prices are planning assumptions a shelter can change: RM ' + LWF.PRICES.dailyCare + ' a day for food and care, vaccination RM 60 to 80, deworming RM 15, sterilisation RM 150 to 250.</p>';
  }
  $("#petForm").addEventListener("input", (e) => { if (e.target.name === "Type") fillBreeds(); renderPreview(); });
  $("#petForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const r = formRow(); const out = LWF.predict(MODEL, r);
    const name = String(r.name || "").trim();
    if (!name) { alert("Please give the pet a name."); return; }
    const pet = Object.assign({}, out.row, { id: "u" + Date.now(), name, rescuer: String(r.rescuer || "").slice(0, 60), created: Date.now(), lockedP: out.pLong });
    S.pets.push(pet); save();
    $("#sort").value = "new"; show("board"); renderBoard();
  });

  // ---- sponsor dashboard ----
  function renderSponsor() {
    $("#sponsorName").textContent = SPONSOR.name;
    const settled = S.gifts.filter((g) => g.status === "settled"); const donors = settled.reduce((a, g) => a + g.amount, 0);
    const matched = settled.reduce((a, g) => a + g.matched, 0); const petsHelped = new Set(settled.map((g) => g.pet)).size;
    $("#kpis").innerHTML = [["Pool committed", rm(SPONSOR.pool)], ["Matched so far", rm(matched)], ["Donor money unlocked", rm(donors)], ["Pets helped", petsHelped]]
      .map(([k, v]) => '<div class="kpi"><small>' + k + '</small><b>' + v + '</b></div>').join("");
    $("#giftTable").innerHTML = settled.length ? '<table><thead><tr><th>Time</th><th>Pet</th><th>Gift</th><th>Match</th><th>Wait risk</th></tr></thead><tbody>' +
      settled.slice().reverse().slice(0, 30).map((g) => '<tr><td>' + g.t.slice(11, 19) + '</td><td>' + esc(g.petName) + '</td><td>' + rm(g.amount) + '</td><td>' + rm(g.matched) + '</td><td>' + Math.round(g.pLong * 100) + '%</td></tr>').join("") + '</tbody></table>'
      : '<p class="muted">No gifts yet. Sponsor a pet on the first tab.</p>';
    $("#abuseLog").innerHTML = S.log.length ? '<ul class="log">' + S.log.slice(0, 12).map((l) => '<li><b>' + esc(l.kind) + '</b> ' + esc(l.detail) + ' <small>' + l.t.slice(11, 19) + '</small></li>').join("") + '</ul>' : '<p class="muted">Nothing blocked yet.</p>';
  }
  $("#csvBtn").addEventListener("click", () => {
    const rows = [["time", "pet", "gift_rm", "match_rm", "p_long"]].concat(S.gifts.filter((g) => g.status === "settled").map((g) => [g.t, g.petName, g.amount, g.matched, g.pLong.toFixed(3)]));
    const blob = new Blob([rows.map((r) => r.map((x) => '"' + String(x).replace(/"/g, '""') + '"').join(",")).join("\n")], { type: "text/csv" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "long-wait-fund-impact.csv"; a.click();
  });
  $("#resetBtn").addEventListener("click", () => { if (confirm("Clear all demo gifts and listings in this browser?")) { localStorage.removeItem(KEY); S = load(); renderBoard(); renderSponsor(); } });

  function renderHow() {
    const m = MODEL;
    $("#modelCard").innerHTML = '<h3>The model</h3><p>Logistic regression on ' + m.features.length + ' inputs built from the listing form, trained on ' + (m.n_train_listings || 12161).toLocaleString('en-MY') + ' PetFinder.my listings from the 2019 Kaggle competition. It predicts the chance a pet is still unadopted after 100 days. A second model of the same kind gives the chance of each adoption-speed band, which turns into expected days of care.</p>' +
      '<p>Tested once on listings from <b>' + (m.n_test_rescuers || "1,119") + ' rescuers the model never saw</b>: AUC ' + m.test_auc.toFixed(2) + '. Pets in its top fifth waited 100+ days ' + (m.test_lift20 ? m.test_lift20.toFixed(1) + ' times' : 'about twice') + ' as often as an average listing, so a matching pool steered by it reaches long stays that much more often than an equal split.</p>' +
      '<p>Limits: it ranks pets, it does not know any single pet. It was trained on Malaysian listings from 2017 to 2018. It cannot see photos. Whether matching on expected wait raises more money than matching at random is a claim from published field experiments, not something this data can test.</p>';
  }

  // ---- navigation ----
  function show(v) { $$(".view").forEach((s) => s.classList.toggle("on", s.id === v)); $$("nav button").forEach((b) => b.classList.toggle("on", b.dataset.view === v)); if (v === "sponsor") renderSponsor(); window.scrollTo(0, 0); }
  $$("nav button").forEach((b) => b.addEventListener("click", () => { show(b.dataset.view); history.replaceState(null, "", "#" + b.dataset.view); }));
  $("#sort").addEventListener("change", renderBoard); $("#onlyMatch").addEventListener("change", renderBoard);

  fetch("model.json").then((r) => { if (!r.ok) throw new Error("model.json " + r.status); return r.json(); }).then((m) => {
    MODEL = m; if (m.n_train_listings) $("#nTrain").textContent = m.n_train_listings.toLocaleString("en-MY"); fillBreeds(); renderBoard(); renderPreview(); renderSponsor(); renderHow();
    const h = location.hash.slice(1); if (["board", "list", "sponsor", "how"].includes(h)) show(h);
  }).catch((err) => { $("#cards").innerHTML = '<p class="warn">Could not load the model (' + esc(err.message) + '). Please reload.</p>'; });
})();
