# %% [markdown]
# # Long Wait Fund: can listing fields pick out the pets that will wait longest?
#
# This notebook holds the model and the analysis behind Long Wait Fund, a sponsorship and matching
# add-on for PetFinder.my. The question and the decision rules were fixed on 2026-12-17 before any
# model was fit (DESIGN.md in the repo, copied at the end of this notebook).
#
# Short version of the question: using only what a rescuer types into a listing, can a model trained
# on 14,993 PetFinder.my listings find, among rescuers it has never seen, the pets that will still be
# unadopted after 100 days, well enough that a sponsor's matching pool steered by the model reaches
# those pets at least 1.5 times as often as an equal split?
#
# Every number in the writeup is printed by a cell below and saved to `results.json`.

# %%
import json, os, re, sys, time
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use(os.environ.get("MPLBACKEND", "Agg"))
import matplotlib.pyplot as plt
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import roc_auc_score, brier_score_loss, cohen_kappa_score, roc_curve
import lightgbm as lgb

SEED = 2026
B = int(os.environ.get("N_BOOT", 2000))
def _find_data():
    import glob
    hits = [h for h in glob.glob("/kaggle/input/**/train.csv", recursive=True) if "adoption-prediction" in h]
    return hits[0] if hits else "train.csv"
DATA = os.environ.get("PF_DATA") or _find_data()
OUT = os.environ.get("PF_OUT", ".")
FIG = os.path.join(OUT, "figures"); os.makedirs(FIG, exist_ok=True)
print("data:", DATA)
R = {}  # every reported number goes in here

# Okabe-Ito, safe for the common forms of colour blindness
OI = {"black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
      "yellow": "#F0E442", "blue": "#0072B2", "red": "#D55E00", "purple": "#CC79A7", "grey": "#999999"}
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 300, "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlesize": 11, "axes.titleweight": "bold",
                     "legend.frameon": False, "font.family": "DejaVu Sans"})

def save(fig, name):
    fig.savefig(os.path.join(FIG, name + ".png"), bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(FIG, name + ".pdf"), bbox_inches="tight", facecolor="white")
    plt.close(fig)

def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)

# %% [markdown]
# ## 1. Data audit

# %%
df = pd.read_csv(DATA)
df["long"] = (df.AdoptionSpeed == 4).astype(int)
R["n_listings"] = int(len(df)); R["n_rescuers"] = int(df.RescuerID.nunique())
R["base_rate_long"] = float(df.long.mean())
R["class_share"] = {int(k): float(v) for k, v in df.AdoptionSpeed.value_counts(normalize=True).sort_index().items()}
R["top10_rescuer_share"] = float(df.RescuerID.value_counts().iloc[:10].sum() / len(df))
R["single_listing_rescuers"] = float((df.RescuerID.value_counts() == 1).mean())
R["dup_descriptions"] = int(df.Description.dropna().duplicated().sum())
R["missing_description"] = int(df.Description.isna().sum())
R["no_photo_share"] = float((df.PhotoAmt == 0).mean())
R["group_listing_share"] = float((df.Quantity > 1).mean())
R["unknown_status_share"] = {c: float((df[c] == 3).mean()) for c in ["Vaccinated", "Dewormed", "Sterilized"]}
print(json.dumps({k: R[k] for k in R}, indent=1))

# %% [markdown]
# Two things in the audit shape the method. First, rescuers repeat: the ten biggest posted about an
# eighth of all listings, and they reuse wording and photo habits. A random split would let the model
# learn a rescuer's style and look better than it will on a new rescuer, so every split below is
# grouped by RescuerID. Second, AdoptionSpeed = 4 means "not adopted after 100 days", so it is censored:
# I treat it as "a long stay" and never try to guess how long beyond 100 days.

# %% [markdown]
# ## 2. Who waits? Long-stay rate by species and age

# %%
df["age_band"] = pd.cut(df.Age, [-1, 2, 5, 11, 35, 1000], labels=["0-2 mo", "3-5 mo", "6-11 mo", "1-2 y", "3 y+"])
rows = []
for t, tn in [(1, "Dog"), (2, "Cat")]:
    for b in df.age_band.cat.categories:
        s = df[(df.Type == t) & (df.age_band == b)]
        lo, hi = wilson(s.long.sum(), len(s))
        rows.append(dict(species=tn, band=b, n=len(s), rate=s.long.mean(), lo=lo, hi=hi))
who = pd.DataFrame(rows); R["long_by_age_species"] = who.round(4).to_dict("records"); print(who)

fig, ax = plt.subplots(figsize=(6.4, 3.6))
x = np.arange(5); w = 0.38
for i, (tn, col) in enumerate([("Dog", OI["blue"]), ("Cat", OI["orange"])]):
    s = who[who.species == tn]
    ax.bar(x + (i - 0.5) * w, s.rate * 100, w, color=col, label=tn)
    ax.errorbar(x + (i - 0.5) * w, s.rate * 100, yerr=[(s.rate - s.lo) * 100, (s.hi - s.rate) * 100],
                fmt="none", ecolor="black", capsize=2.5, lw=0.9)
ax.axhline(R["base_rate_long"] * 100, color=OI["grey"], ls="--", lw=1)
ax.text(4.55, R["base_rate_long"] * 100 + 1, "all listings", color="#555", ha="right", fontsize=8)
ax.set_xticks(x); ax.set_xticklabels(who.band.unique())
ax.set_xlabel("Age at listing"); ax.set_ylabel("Still unadopted after 100 days (%)")
ax.set_ylim(0, 70); ax.legend(loc="upper left")
ax.set_title("Older pets wait longest, dogs more than cats")
save(fig, "fig1_who_waits")

# %% [markdown]
# ## 3. Features
#
# Only fields a rescuer fills in at listing time. No RescuerID, no PetID, and no count of a rescuer's
# other listings, because a new rescuer has none.

# %%
def featurize(d):
    X = pd.DataFrame(index=d.index)
    X["dog"] = (d.Type == 1).astype(int)
    X["log_age"] = np.log1p(d.Age); X["age_lt3"] = (d.Age < 3).astype(int); X["age_ge36"] = (d.Age >= 36).astype(int)
    X["mixed_breed"] = ((d.Breed1 == 307) | (d.Breed2 == 307)).astype(int)
    X["pure_breed"] = ((d.Breed1 != 307) & (d.Breed2 == 0)).astype(int)
    X["two_breeds"] = ((d.Breed2 != 0) & (d.Breed2 != d.Breed1)).astype(int)
    X["male"] = (d.Gender == 1).astype(int); X["mixed_gender"] = (d.Gender == 3).astype(int)
    for c in range(1, 8): X[f"color1_{c}"] = (d.Color1 == c).astype(int)
    X["n_colors"] = (d[["Color1", "Color2", "Color3"]] > 0).sum(1)
    for m in [1, 3, 4]: X[f"size_{m}"] = (d.MaturitySize == m).astype(int)
    for f in [2, 3]: X[f"fur_{f}"] = (d.FurLength == f).astype(int)
    for c in ["Vaccinated", "Dewormed", "Sterilized"]:
        X[c.lower() + "_yes"] = (d[c] == 1).astype(int); X[c.lower() + "_unknown"] = (d[c] == 3).astype(int)
    X["injured"] = (d.Health >= 2).astype(int)
    X["log_qty"] = np.log1p(d.Quantity - 1)
    X["fee_pos"] = (d.Fee > 0).astype(int); X["log_fee"] = np.log1p(d.Fee)
    X["selangor"] = (d.State == 41326).astype(int); X["kl"] = (d.State == 41401).astype(int)
    X["log_photos"] = np.log1p(d.PhotoAmt); X["no_photo"] = (d.PhotoAmt == 0).astype(int)
    X["video"] = (d.VideoAmt > 0).astype(int)
    txt = d.Description.fillna("")
    X["log_desc_words"] = np.log1p(txt.str.split().str.len())
    return X.astype(float)

X_all = featurize(df); y_all = df.long.values; g_all = df.RescuerID.values; y5_all = df.AdoptionSpeed.values
text_all = df.Description.fillna("").str.lower().values
FEATS = list(X_all.columns); R["n_features"] = len(FEATS)

# Held-out rescuers: fixed seed, scored once at the end
gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
tr, te = next(gss.split(X_all, y_all, g_all))
R["n_train"] = int(len(tr)); R["n_test"] = int(len(te))
R["n_test_rescuers"] = int(len(set(g_all[te]))); R["test_base_rate"] = float(y_all[te].mean())
assert not set(g_all[tr]) & set(g_all[te])
print(R["n_train"], R["n_test"], R["n_test_rescuers"])

# %% [markdown]
# ## 4. Models and baselines, compared by 5-fold cross-validation grouped by rescuer

# %%
LGB_P = dict(objective="binary", learning_rate=0.03, num_leaves=15, min_child_samples=40,
             feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambda_l2=5.0, verbose=-1, seed=SEED)
N_TREES = 400

def fit_logit(X, y, C=0.3):
    sc = StandardScaler().fit(X); m = LogisticRegression(C=C, max_iter=2000).fit(sc.transform(X), y)
    return sc, m

def tfidf_fit(texts, y):
    v = TfidfVectorizer(min_df=5, max_features=3000, ngram_range=(1, 1), sublinear_tf=True,
                        token_pattern=r"(?u)\b[a-z][a-z]+\b")
    T = v.fit_transform(texts); m = LogisticRegression(C=1.0, max_iter=2000).fit(T, y)
    return v, m

def text_oof(texts, y, groups, k=5):
    """Out-of-fold text score so the stacked model never sees a text score fit on its own rescuer."""
    s = np.zeros(len(y))
    for a, b in GroupKFold(k).split(texts, y, groups):
        v, m = tfidf_fit(texts[a], y[a]); s[b] = m.decision_function(v.transform(texts[b]))
    return s

Xtr, ytr, gtr, ttr = X_all.iloc[tr].reset_index(drop=True), y_all[tr], g_all[tr], text_all[tr]
oof = {k: np.zeros(len(ytr)) for k in ["age_type", "logit", "lgb", "logit_text", "lgb_text"]}
for a, b in GroupKFold(5).split(Xtr, ytr, gtr):
    sc, m = fit_logit(Xtr.iloc[a][["log_age", "dog"]], ytr[a]); oof["age_type"][b] = m.predict_proba(sc.transform(Xtr.iloc[b][["log_age", "dog"]]))[:, 1]
    sc, m = fit_logit(Xtr.iloc[a], ytr[a]); oof["logit"][b] = m.predict_proba(sc.transform(Xtr.iloc[b]))[:, 1]
    bst = lgb.train(LGB_P, lgb.Dataset(Xtr.iloc[a], ytr[a]), N_TREES); oof["lgb"][b] = bst.predict(Xtr.iloc[b])
    ta = text_oof(ttr[a], ytr[a], gtr[a]); v, tm = tfidf_fit(ttr[a], ytr[a]); tb = tm.decision_function(v.transform(ttr[b]))
    Xa = Xtr.iloc[a].assign(text_score=ta); Xb = Xtr.iloc[b].assign(text_score=tb)
    sc, m = fit_logit(Xa, ytr[a]); oof["logit_text"][b] = m.predict_proba(sc.transform(Xb))[:, 1]
    bst = lgb.train(LGB_P, lgb.Dataset(Xa, ytr[a]), N_TREES); oof["lgb_text"][b] = bst.predict(Xb)
cv_auc = {k: float(roc_auc_score(ytr, v)) for k, v in oof.items()}
R["cv_auc"] = cv_auc; print(cv_auc)

# Decision rules fixed in DESIGN.md
use_lgb = cv_auc["lgb"] - cv_auc["logit"] >= 0.01
fam = "lgb" if use_lgb else "logit"
use_text = cv_auc[fam + "_text"] - cv_auc[fam] >= 0.01
SHIP = fam + ("_text" if use_text else "")
R["decision"] = {"family": fam, "text": bool(use_text), "shipped": SHIP}
print("shipped model:", SHIP)

# %% [markdown]
# ## 5. One look at the held-out rescuers

# %%
Xte, yte, gte, tte = X_all.iloc[te].reset_index(drop=True), y_all[te], g_all[te], text_all[te]
preds = {}
sc, m = fit_logit(Xtr[["log_age", "dog"]], ytr); preds["age_type"] = m.predict_proba(sc.transform(Xte[["log_age", "dog"]]))[:, 1]
sc, m = fit_logit(Xtr, ytr); preds["logit"] = m.predict_proba(sc.transform(Xte))[:, 1]; logit_full = (sc, m)
bst = lgb.train(LGB_P, lgb.Dataset(Xtr, ytr), N_TREES); preds["lgb"] = bst.predict(Xte); lgb_full = bst
t_tr = text_oof(ttr, ytr, gtr); v_full, tm_full = tfidf_fit(ttr, ytr); t_te = tm_full.decision_function(v_full.transform(tte))
sc, m = fit_logit(Xtr.assign(text_score=t_tr), ytr); preds["logit_text"] = m.predict_proba(sc.transform(Xte.assign(text_score=t_te)))[:, 1]; logit_text_full = (sc, m)
bst = lgb.train(LGB_P, lgb.Dataset(Xtr.assign(text_score=t_tr), ytr), N_TREES); preds["lgb_text"] = bst.predict(Xte.assign(text_score=t_te)); lgb_text_full = bst
p = preds[SHIP]

rng = np.random.default_rng(SEED)
resc = pd.Series(gte).astype("category"); codes = resc.cat.codes.values; nres = codes.max() + 1
idx_by = [np.where(codes == r)[0] for r in range(nres)]
def boot(stat):
    out = []
    for _ in range(B):
        pick = rng.integers(0, nres, nres); ii = np.concatenate([idx_by[r] for r in pick])
        out.append(stat(ii))
    return np.percentile(out, [2.5, 97.5])

def lift_at(pp, yy, frac=0.2):
    k = max(1, int(round(frac * len(pp)))); top = np.argsort(-pp)[:k]
    return yy[top].mean() / yy.mean()

res = {}
for k in preds:
    auc = roc_auc_score(yte, preds[k]); ci = boot(lambda ii: roc_auc_score(yte[ii], preds[k][ii]))
    lf = lift_at(preds[k], yte); lci = boot(lambda ii: lift_at(preds[k][ii], yte[ii]))
    res[k] = dict(auc=auc, auc_lo=ci[0], auc_hi=ci[1], lift20=lf, lift_lo=lci[0], lift_hi=lci[1])
R["test"] = {k: {a: float(b) for a, b in v.items()} for k, v in res.items()}
k20 = int(round(0.2 * len(p))); top20 = np.argsort(-p)[:k20]
R["test_top20_long_share"] = float(yte[top20].mean())
R["brier_model"] = float(brier_score_loss(yte, p)); R["brier_base"] = float(brier_score_loss(yte, np.full(len(yte), ytr.mean())))
R["brier_skill"] = 1 - R["brier_model"] / R["brier_base"]
R["P2_pass"] = bool(res[SHIP]["lift20"] >= 1.5 and res[SHIP]["lift_lo"] > 1.2)
print(pd.DataFrame(res).T.round(3)); print("P2 pass:", R["P2_pass"], " Brier skill:", round(R["brier_skill"], 3))

# %% [markdown]
# ### Figure 2: discrimination and targeting on held-out rescuers

# %%
names = {"age_type": "Age + species only", "logit": "Logistic, all fields", "lgb": "LightGBM, all fields",
         "logit_text": "Logistic + description", "lgb_text": "LightGBM + description"}
show = ["age_type", SHIP] + [k for k in ["lgb_text"] if k != SHIP]  # the most complex candidate, for contrast
cols = {"age_type": OI["grey"], "logit": OI["blue"], "lgb": OI["sky"], "logit_text": OI["sky"], "lgb_text": OI["orange"]}
fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.8))
ax = axs[0]
for k in show:
    f, t, _ = roc_curve(yte, preds[k])
    ax.plot(f, t, color=cols[k], lw=1.8, label=f"{names[k]}  AUC {res[k]['auc']:.2f} ({res[k]['auc_lo']:.2f} to {res[k]['auc_hi']:.2f})")
ax.plot([0, 1], [0, 1], color="#bbb", lw=0.8, ls=":")
ax.set_xlabel("False positive rate (pets adopted within 100 days, flagged)"); ax.set_ylabel("True positive rate (long stays flagged)")
ax.set_title("A. Ranking long stays"); ax.legend(loc="lower right", fontsize=7.5)
ax = axs[1]
fr = np.linspace(0.05, 1.0, 20)
for k in show:
    sh = [yte[np.argsort(-preds[k])[:max(1, int(round(f_ * len(yte))))]].mean() * 100 for f_ in fr]
    ax.plot(fr * 100, sh, color=cols[k], lw=1.8, label=names[k])
# interval for the shipped model by rescuer bootstrap
lo, hi = [], []
for f_ in fr:
    c = boot(lambda ii: yte[ii][np.argsort(-p[ii])[:max(1, int(round(f_ * len(ii))))]].mean() * 100) if B >= 200 else (np.nan, np.nan)
    lo.append(c[0]); hi.append(c[1])
ax.fill_between(fr * 100, lo, hi, color=cols[SHIP], alpha=0.18, lw=0, label="95% interval (rescuer bootstrap)")
ax.axhline(yte.mean() * 100, color="black", ls="--", lw=1); ax.text(99, yte.mean() * 100 - 3.5, "equal split", ha="right", fontsize=8)
ax.axvline(20, color="#bbb", lw=0.8, ls=":")
ax.set_xlabel("Share of listings that get the match, ranked by model (%)"); ax.set_ylabel("Matched listings that wait 100+ days (%)")
ax.set_title("B. Where the matching pool lands"); ax.set_ylim(0, 90); ax.legend(loc="upper right", fontsize=7.5)
save(fig, "fig2_targeting")

# %% [markdown]
# ### Figure 3: calibration

# %%
bins = np.quantile(p, np.linspace(0, 1, 11)); bins[0], bins[-1] = 0, 1
bi = np.clip(np.digitize(p, bins[1:-1]), 0, 9)
cal = []
for b_ in range(10):
    m_ = bi == b_; k_, n_ = yte[m_].sum(), m_.sum(); lo_, hi_ = wilson(k_, n_)
    cal.append(dict(pred=p[m_].mean(), obs=k_ / n_, lo=lo_, hi=hi_, n=int(n_)))
cal = pd.DataFrame(cal); R["calibration"] = cal.round(4).to_dict("records")
fig, ax = plt.subplots(figsize=(4.4, 4.0))
ax.plot([0, 100], [0, 100], color="#888", ls=":", lw=1, label="perfect calibration")
ax.errorbar(cal.pred * 100, cal.obs * 100, yerr=[(cal.obs - cal.lo) * 100, (cal.hi - cal.obs) * 100], fmt="o",
            color=OI["blue"], ecolor="black", capsize=2.5, ms=5, lw=0.9)
ax.set_xlabel("Predicted chance of waiting 100+ days (%)"); ax.set_ylabel("Observed share waiting 100+ days (%)")
ax.set_xlim(0, 85); ax.set_ylim(0, 85)
ax.set_title("Predicted chances match observed rates")
ax.text(3, 78, f"Held-out rescuers, deciles of prediction\nBrier skill vs base rate {R['brier_skill']:.2f}", fontsize=8, va="top")
save(fig, "fig3_calibration")

# %% [markdown]
# ## 6. Expected days of care, for the care budget
#
# The budget needs days, not a yes or no. A five-class model gives the chance of each AdoptionSpeed
# class; I turn that into expected days of care within a 100-day horizon using the class midpoints
# (0.5, 4, 18.5, 60 and 100 days; the last class is censored at 100). Same features and family as the
# shipped model. The QWK is reported for comparison with the 2019 competition only.

# %%
MID = np.array([0.5, 4.0, 18.5, 60.0, 100.0])
def fit5(X, y):
    if fam == "lgb":
        P5 = dict(LGB_P, objective="multiclass", num_class=5); return ("lgb", lgb.train(P5, lgb.Dataset(X, y), N_TREES))
    sc = StandardScaler().fit(X); return ("logit", (sc, LogisticRegression(C=0.3, max_iter=3000).fit(sc.transform(X), y)))
def pred5(mod, X):
    kind, m = mod
    return m.predict(X) if kind == "lgb" else m[1].predict_proba(m[0].transform(X))
y5tr, y5te = y5_all[tr], y5_all[te]
Xtr5 = Xtr.assign(text_score=t_tr) if use_text else Xtr; Xte5 = Xte.assign(text_score=t_te) if use_text else Xte
m5 = fit5(Xtr5, y5tr); P5te = pred5(m5, Xte5)
ed = P5te @ MID; true_d = MID[y5te]
R["days_mae_model"] = float(np.abs(ed - true_d).mean()); R["days_mae_base"] = float(np.abs(np.median(MID[y5tr]) - true_d).mean())  # best constant for absolute error is the median
# QWK via thresholds on expected class fit on training OOF
oof5 = np.zeros((len(y5tr), 5))
for a, b in GroupKFold(5).split(Xtr5, y5tr, gtr):
    oof5[b] = pred5(fit5(Xtr5.iloc[a], y5tr[a]), Xtr5.iloc[b])
ec_tr = oof5 @ np.arange(5); ec_te = P5te @ np.arange(5)
cuts = np.quantile(ec_tr, np.cumsum(np.bincount(y5tr, minlength=5) / len(y5tr))[:-1])
R["qwk_test"] = float(cohen_kappa_score(y5te, np.digitize(ec_te, cuts), weights="quadratic"))
R["days_corr"] = float(np.corrcoef(ed, true_d)[0, 1])
print({k: round(R[k], 3) for k in ["days_mae_model", "days_mae_base", "qwk_test", "days_corr"]})

# %% [markdown]
# ## 7. Error analysis by group (held-out rescuers)

# %%
dte = df.iloc[te].reset_index(drop=True).assign(p=p)
groups = {"Dogs": dte.Type == 1, "Cats": dte.Type == 2, "Under 6 months": dte.Age < 6, "6 months and older": dte.Age >= 6,
          "Black or mostly black": dte.Color1 == 1, "Other colours": dte.Color1 != 1,
          "Selangor": dte.State == 41326, "Kuala Lumpur": dte.State == 41401, "Other states": ~dte.State.isin([41326, 41401]),
          "1 to 2 photos": dte.PhotoAmt <= 2, "3+ photos": dte.PhotoAmt >= 3,
          "Group listings": dte.Quantity > 1, "Single animal": dte.Quantity == 1}
ea = []
for nm, msk in groups.items():
    ii_all = np.where(msk.values)[0]
    if len(set(yte[ii_all])) < 2: continue
    auc = roc_auc_score(yte[ii_all], p[ii_all])
    sub_codes = codes[ii_all]; uniq = np.unique(sub_codes); by = {r: ii_all[sub_codes == r] for r in uniq}
    bs = []
    for _ in range(min(B, 1000)):
        pick = rng.choice(uniq, len(uniq)); ii = np.concatenate([by[r] for r in pick])
        if len(set(yte[ii])) == 2: bs.append(roc_auc_score(yte[ii], p[ii]))
    lo_, hi_ = np.percentile(bs, [2.5, 97.5])
    ea.append(dict(group=nm, n=int(len(ii_all)), long_rate=float(yte[ii_all].mean()), mean_pred=float(p[ii_all].mean()), auc=auc, lo=lo_, hi=hi_))
ea = pd.DataFrame(ea); R["error_analysis"] = ea.round(4).to_dict("records"); print(ea.round(3))

fig, axs = plt.subplots(1, 2, figsize=(9.6, 4.4), sharey=True, gridspec_kw={"width_ratios": [1.2, 1]})
yy = np.arange(len(ea))[::-1]
axs[0].errorbar(ea.auc, yy, xerr=[ea.auc - ea.lo, ea.hi - ea.auc], fmt="o", color=OI["blue"], ecolor="black", capsize=2.5, ms=5, lw=0.9)
axs[0].axvline(res[SHIP]["auc"], color=OI["grey"], ls="--", lw=1); axs[0].axvline(0.5, color="#ddd", lw=0.8)
axs[0].set_yticks(yy); axs[0].set_yticklabels([f"{g} (n={n})" for g, n in zip(ea.group, ea.n)])
axs[0].set_xlabel("AUC within group (95% interval)"); axs[0].set_title("A. Ranking quality by group")
axs[1].scatter(ea.long_rate * 100, yy, marker="o", color=OI["orange"], label="observed", zorder=3)
axs[1].scatter(ea.mean_pred * 100, yy, marker="x", color=OI["blue"], label="predicted", zorder=3)
for a_, b_, y_ in zip(ea.long_rate, ea.mean_pred, yy): axs[1].plot([a_ * 100, b_ * 100], [y_, y_], color="#999", lw=0.8)
axs[1].set_xlabel("Share waiting 100+ days (%)"); axs[1].set_title("B. Observed vs predicted"); axs[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
save(fig, "fig4_error_analysis")

# %% [markdown]
# ## 8. Does steering the pool change where the money goes?
#
# A sponsor puts RM 10,000 into a matching pool for the held-out listings. Rule A splits it equally
# across every listing. Rule B gives it only to the model's top 20%. I count how much reaches pets
# that, in the data, really waited 100+ days, with a rescuer bootstrap interval. This is the targeting
# claim only; it says nothing yet about whether donors give more, which no dataset here can test.

# %%
POOL = 10000.0
def pool_to_long(pp, yy, frac):
    k = max(1, int(round(frac * len(pp))));
    if frac >= 1: return POOL * yy.mean()
    top = np.argsort(-pp)[:k]; return POOL * yy[top].mean()
R["pool_equal_to_long"] = float(pool_to_long(p, yte, 1.0)); R["pool_model_to_long"] = float(pool_to_long(p, yte, 0.2))
R["pool_model_ci"] = [float(v) for v in boot(lambda ii: pool_to_long(p[ii], yte[ii], 0.2))]
R["pool_equal_ci"] = [float(v) for v in boot(lambda ii: pool_to_long(p[ii], yte[ii], 1.0))]
print(R["pool_equal_to_long"], R["pool_model_to_long"], R["pool_model_ci"])

# %% [markdown]
# ## 9. Funds raised against running cost, per 1,000 active users
#
# None of these are measured here; no dataset in this competition has donations. The low and high cases
# bracket published figures. "Active user" means a visitor who opens at least one pet page in a month.
#
# - Share who give: M+R Benchmarks 2025 report 8% (mobile) to 11% (desktop) of donation-page visitors give;
#   most visitors never reach that page, so I use 0.5%, 1.0% and 1.6% of all active users.
# - Gift size: M+R put the animal-welfare average at USD 61 one-time and USD 18 monthly for US donors. I found
#   no Malaysian figure, so I use RM 20, 30 and 50.
# - Monthly giving: M+R 2026 report 71% one-year retention for monthly donors.
# - Match effect: Karlan and List (2007), about 50,000 donors, match offer raised revenue per letter by 19%.
#   I use 0, 10 and 20% on matched pets only.
# - Sponsor money is paid only as matches, so it equals the gift money that lands on matched pets:
#   20, 30 or 40% of gifts (matched pets are 20% of the board but carry a badge and sort first).
# - Fees: Stripe Malaysia, 3% plus RM 1 per card or FPX payment.
# - Hosting: Cloudflare Pages serves static files free; a production ledger on Workers and D1 fits the
#   free tier (100,000 requests a day) at this scale. The high case adds the USD 5 Workers paid plan.

# %%
CASES = {
    "low":  dict(conv=0.005, gift=20.0, monthly_share=0.10, match_uplift=0.00, matched_share=0.20),
    "mid":  dict(conv=0.010, gift=30.0, monthly_share=0.20, match_uplift=0.10, matched_share=0.30),
    "high": dict(conv=0.016, gift=50.0, monthly_share=0.30, match_uplift=0.20, matched_share=0.40)}
FEE_PCT, FEE_FIX = 0.03, 1.00
PLATFORM_SHARE = 0.05
RETENTION_12 = 0.71
HOST_RM = {"low": 0.0, "mid": 0.0, "high": 25.0}
econ = {}
for nm, c in CASES.items():
    donors = 1000 * c["conv"]
    one_time = donors * (1 - c["monthly_share"]) * c["gift"]
    monthly = donors * c["monthly_share"] * c["gift"] * (1 + RETENTION_12) / 2  # average month in year one
    base = one_time + monthly
    gross = base * (1 + c["match_uplift"] * c["matched_share"])
    fees = base / c["gift"] * FEE_FIX + gross * FEE_PCT
    sponsor = gross * c["matched_share"]
    net = gross - fees + sponsor
    econ[nm] = dict(donors=donors, gross_rm=gross, fees_rm=fees, fee_share=fees / gross, sponsor_rm=sponsor, net_rm=net,
                    to_rescuers_rm=net * (1 - PLATFORM_SHARE), to_petfinder_rm=net * PLATFORM_SHARE, cost_rm=HOST_RM[nm],
                    funds_per_rm_cost=(net / HOST_RM[nm]) if HOST_RM[nm] > 0 else None)
R["economics_per_1000_users_month"] = {k: {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()} for k, v in econ.items()}
print(pd.DataFrame(econ).T.round(2))

fig, ax = plt.subplots(figsize=(6.4, 3.4))
cs = list(econ); xx = np.arange(len(cs))
don = [econ[c]["net_rm"] - econ[c]["sponsor_rm"] for c in cs]; spo = [econ[c]["sponsor_rm"] for c in cs]
ax.bar(xx - 0.2, don, 0.38, color=OI["blue"], label="Donor gifts after card fees")
ax.bar(xx - 0.2, spo, 0.38, bottom=don, color=OI["sky"], label="Sponsor matches")
ax.bar(xx + 0.2, [econ[c]["cost_rm"] for c in cs], 0.38, color=OI["red"], label="Hosting and inference")
for i, c in enumerate(cs):
    ax.text(i - 0.2, econ[c]["net_rm"] + 15, f"RM {econ[c]['net_rm']:.0f}", ha="center", fontsize=8)
    ax.text(i + 0.2, econ[c]["cost_rm"] + 15, f"RM {econ[c]['cost_rm']:.0f}", ha="center", fontsize=8)
ax.set_xticks(xx); ax.set_xticklabels([f"{c} case" for c in cs])
ax.set_ylabel("RM per 1,000 active users per month"); ax.legend(loc="upper left", fontsize=8)
ax.set_title("Running cost is near zero in every case")
save(fig, "fig5_economics")

# %% [markdown]
# ## 10. Export the shipped model for the browser
#
# The web app runs the model in JavaScript, so the exact model scored above is written to JSON.

# %%
def export():
    out = {"features": FEATS, "shipped": SHIP, "test_auc": res[SHIP]["auc"], "base_rate": float(ytr.mean()),
           "top20_threshold": float(np.quantile(oof[SHIP], 0.8)), "mid_days": MID.tolist(),
           "n_test_rescuers": R["n_test_rescuers"], "test_lift20": res[SHIP]["lift20"], "n_train_listings": R["n_train"]}
    if use_text:
        out["text"] = {"vocab": {w: int(i) for w, i in v_full.vocabulary_.items()}, "idf": v_full.idf_.tolist(),
                       "coef": tm_full.coef_[0].tolist(), "intercept": float(tm_full.intercept_[0])}
    if fam == "logit":
        sc, m = logit_text_full if use_text else logit_full
        out["binary"] = {"kind": "logit", "mean": sc.mean_.tolist(), "scale": sc.scale_.tolist(), "coef": m.coef_[0].tolist(), "intercept": float(m.intercept_[0])}
        kind, mm = m5
        out["days"] = {"kind": "logit5", "mean": mm[0].mean_.tolist(), "scale": mm[0].scale_.tolist(), "coef": mm[1].coef_.tolist(), "intercept": mm[1].intercept_.tolist()}
    else:
        out["binary"] = {"kind": "lgb", "model": (lgb_text_full if use_text else lgb_full).dump_model()}
        out["days"] = {"kind": "lgb5", "model": m5[1].dump_model()}
    with open(os.path.join(OUT, "model.json"), "w") as f: json.dump(out, f)
    # a few reference cases so the JS port can be checked against Python
    ref = df.iloc[te[:25]]
    cases = []
    for i, (_, r) in enumerate(ref.iterrows()):
        cases.append({"row": {c: (None if pd.isna(r[c]) else (r[c].item() if hasattr(r[c], "item") else r[c])) for c in
                              ["Type", "Age", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3", "MaturitySize", "FurLength",
                               "Vaccinated", "Dewormed", "Sterilized", "Health", "Quantity", "Fee", "State", "VideoAmt", "PhotoAmt", "Description"]},
                      "p_long": float(preds[SHIP][i]), "exp_days": float(ed[i])})
    with open(os.path.join(OUT, "reference_cases.json"), "w") as f: json.dump(cases, f)
    return os.path.getsize(os.path.join(OUT, "model.json"))
R["model_json_bytes"] = int(export()); print(R["model_json_bytes"])

# %%
with open(os.path.join(OUT, "results.json"), "w") as f: json.dump(R, f, indent=1, default=float)
print("saved results.json")
