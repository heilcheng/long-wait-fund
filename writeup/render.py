# Fills WRITEUP.template.md with numbers from results.json so every number traces to the notebook.
import json, re, sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else "nb_out"
R = json.load(open(os.path.join(OUT, "results.json")))
T = R["test"]; E = R["economics_per_1000_users_month"]
f2 = lambda x: f"{x:.2f}"
auc = lambda k: f"{T[k]['auc']:.2f} ({T[k]['auc_lo']:.2f} to {T[k]['auc_hi']:.2f})"
lift = lambda k: f"{T[k]['lift20']:.2f}x ({T[k]['lift_lo']:.2f} to {T[k]['lift_hi']:.2f})"
other = [e for e in R["error_analysis"] if e["group"] == "Other states"][0]
V = {
 "long_pct": f"{R['base_rate_long']*100:.0f}", "single_pct": f"{R['single_listing_rescuers']*100:.0f}", "top10_pct": f"{R['top10_rescuer_share']*100:.0f}",
 "n_test_rescuers": f"{R['n_test_rescuers']:,}", "n_test": f"{R['n_test']:,}", "n_features": str(R["n_features"]),
 "cv_gain_lgb": f"{R['cv_auc']['lgb']-R['cv_auc']['logit']:+.3f}", "cv_gain_text": f"{R['cv_auc']['logit_text']-R['cv_auc']['logit']:+.3f}",
 "model_kb": f"{R['model_json_bytes']/1000:.0f}", "top20_pct": f"{R['test_top20_long_share']*100:.0f}", "base_pct": f"{R['test_base_rate']*100:.0f}",
 "lift_logit_plain": f"{T['logit']['lift20']:.2f} times (95% interval {T['logit']['lift_lo']:.2f} to {T['logit']['lift_hi']:.2f})",
 "pool_equal": f"{R['pool_equal_to_long']:,.0f}", "pool_model": f"{R['pool_model_to_long']:,.0f}",
 "pool_model_lo": f"{R['pool_model_ci'][0]:,.0f}", "pool_model_hi": f"{R['pool_model_ci'][1]:,.0f}",
 "brier_skill_pct": f"{R['brier_skill']*100:.0f}", "mae_model": f"{R['days_mae_model']:.0f}", "mae_base": f"{R['days_mae_base']:.0f}", "qwk": f2(R["qwk_test"]),
 "auc_min": f2(min(e["auc"] for e in R["error_analysis"])), "auc_max": f2(max(e["auc"] for e in R["error_analysis"])),
 "other_obs": f"{other['long_rate']*100:.0f}", "other_pred": f"{other['mean_pred']*100:.0f}",
}
V["n_train"] = f"{R['n_train']:,}"
V["lift_age_type_plain"] = f"{T['age_type']['lift20']:.2f} times"
V["min_ratio"] = f"{min(E[c]['net_rm'] / (E[c]['fees_rm'] + (25.0 if c == 'high' else 0.0)) for c in E):.0f}"
for c in E: V[f"e_{c}_fees"] = f"{E[c]['fees_rm']:,.0f}"
V["high_ratio"] = f"{E['high']['funds_per_rm_cost']:.0f}"
V["fee_lo"] = f"{min(E[c]['fee_share'] for c in E)*100:.0f}"; V["fee_hi"] = f"{max(E[c]['fee_share'] for c in E)*100:.0f}"
for k in ["age_type", "logit", "lgb", "lgb_text"]: V["auc_" + k] = auc(k); V["lift_" + k] = lift(k)
for c in ["low", "mid", "high"]:
    V[f"e_{c}_donors"] = f"{E[c]['donors']:.0f}"; V[f"e_{c}_gifts"] = f"{E[c]['gross_rm']-E[c]['fees_rm']:,.0f}"
    V[f"e_{c}_spons"] = f"{E[c]['sponsor_rm']:,.0f}"; V[f"e_{c}_net"] = f"{E[c]['net_rm']:,.0f}"
s = open(os.path.join(os.path.dirname(__file__), "WRITEUP.template.md")).read()
missing = set(re.findall(r"\{\{(\w+)\}\}", s)) - set(V)
assert not missing, missing
s = re.sub(r"\{\{(\w+)\}\}", lambda m: V[m.group(1)], s)
open(os.path.join(os.path.dirname(__file__), "WRITEUP.md"), "w").write(s)
print("rendered")
