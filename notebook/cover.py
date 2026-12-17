# Cover image for the Kaggle writeup. Numbers come from results.json written by long_wait.py.
import json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, Polygon, FancyBboxPatch

OUT = sys.argv[1] if len(sys.argv) > 1 else "nb_out"
R = json.load(open(os.path.join(OUT, "results.json")))
top = R["test_top20_long_share"] * 100; base = R["test_base_rate"] * 100

W, H = 16, 8  # inches; saved at 100 dpi gives 1600 x 800 (2:1)
fig = plt.figure(figsize=(W, H), dpi=100)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
ax.add_patch(plt.Rectangle((0, 0), W, H, color="#fbf8f3"))
ax.add_patch(plt.Rectangle((0, 0), W, 0.35, color="#D55E00"))

def pet(x, y, s, col, col2, cat):
    if cat:
        ax.add_patch(Polygon([[x - 0.8 * s, y + 0.3 * s], [x - 0.55 * s, y + 1.15 * s], [x - 0.1 * s, y + 0.6 * s]], color=col))
        ax.add_patch(Polygon([[x + 0.8 * s, y + 0.3 * s], [x + 0.55 * s, y + 1.15 * s], [x + 0.1 * s, y + 0.6 * s]], color=col))
    else:
        ax.add_patch(Ellipse((x - 0.82 * s, y + 0.1 * s), 0.45 * s, 0.95 * s, color=col2))
        ax.add_patch(Ellipse((x + 0.82 * s, y + 0.1 * s), 0.45 * s, 0.95 * s, color=col2))
    ax.add_patch(Circle((x, y), 0.85 * s, color=col, ec="#00000022"))
    ax.add_patch(Ellipse((x, y - 0.35 * s), 0.8 * s, 0.6 * s, color=col2))
    eye = "#ffd75e" if col == "#2b2b2b" else "#222"
    ax.add_patch(Circle((x - 0.3 * s, y + 0.12 * s), 0.1 * s, color=eye)); ax.add_patch(Circle((x + 0.3 * s, y + 0.12 * s), 0.1 * s, color=eye))
    ax.add_patch(Ellipse((x, y - 0.2 * s), 0.26 * s, 0.18 * s, color="#222"))

ax.text(0.8, 6.6, "Long Wait Fund", fontsize=58, fontweight="bold", color="#1f2430", va="center")
ax.text(0.8, 5.6, "Sponsor matching for the pets a model expects to wait longest", fontsize=24, color="#5d6573", va="center")

# bar comparison, the one number that matters
ax.text(0.8, 4.55, "Share of matched pets still waiting after 100 days", fontsize=17, color="#1f2430")
for i, (lab, v, c) in enumerate([("Equal split", base, "#999999"), ("Model's top fifth", top, "#0072B2")]):
    y0 = 3.55 - i * 1.05
    ax.text(0.8, y0 + 0.3, lab, fontsize=17, color="#1f2430", va="center")
    ax.add_patch(FancyBboxPatch((4.0, y0), 6.5 * v / 100, 0.6, boxstyle="round,pad=0,rounding_size=0.12", color=c))
    ax.text(4.0 + 6.5 * v / 100 + 0.15, y0 + 0.3, f"{v:.0f}%", fontsize=22, fontweight="bold", color=c, va="center")
ax.text(0.8, 1.0, f"Held-out rescuers, n = {R['n_test']:,} listings  |  runs in the browser, about 9 KB of model  |  RM 0 hosting",
        fontsize=14, color="#5d6573")

pet(13.1, 4.9, 1.15, "#2b2b2b", "#2b2b2b", False)
pet(14.9, 3.4, 0.9, "#d9a441", "#efe2c4", True)
ax.add_patch(FancyBboxPatch((11.3, 1.15), 3.9, 0.8, boxstyle="round,pad=0.05,rounding_size=0.3", color="#0072B2"))
ax.text(13.25, 1.55, "Gifts doubled", fontsize=20, color="white", fontweight="bold", ha="center", va="center")

fig.savefig(os.path.join(OUT, "figures", "cover_1600x800.png"), dpi=100, facecolor="#fbf8f3")
fig.savefig(os.path.join(OUT, "figures", "cover_560x280.png"), dpi=35, facecolor="#fbf8f3")
print("cover written")
