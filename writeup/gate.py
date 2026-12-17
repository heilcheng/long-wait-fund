# Automated gate for the writeup: word limit, required sections, figures present, and style rules.
import re, sys, os, json
p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "WRITEUP.md")
s = open(p, encoding="utf-8").read()
fails, notes = [], []

body = re.sub(r"\[IMAGE:[^\]]*\]", " ", s)
body = re.sub(r"\[(\w+_URL)\]", " ", body)
words = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'.,%/+-]*", body))
notes.append(f"words={words}")
if words > 1500: fails.append(f"over 1,500 words ({words})")

imgs = re.findall(r"\[IMAGE: ([^\]]+)\]", s); notes.append(f"images={len(imgs)}")
for im in imgs:
    if not any(os.path.exists(os.path.join(d, im)) for d in ["figures", "nb_out/figures", "video/out"]):
        notes.append(f"image file not found yet: {im}")

style = {"em dash": "—", "en dash": "–", "arrow ->": "->", "arrow =>": "=>", "unicode arrow": "→", "double hyphen": " -- "}
for k, v in style.items():
    if v in s: fails.append(f"style: {k} present")
for w in ["delve", "tapestry", "showcase", "leverage", "seamless", "robust", "cutting-edge", "game-changer", "in conclusion", "it's worth noting", "furthermore", "moreover"]:
    if re.search(r"\b" + re.escape(w) + r"\b", s, re.I): fails.append(f"style: '{w}'")
for sec in ["Who pays", "how I tested", "Safeguards", "Cost against money raised", "Limits"]:
    if sec.lower() not in s.lower(): fails.append(f"missing section about: {sec}")
for k in ["simulated", "per 1,000"]:
    if k not in s: fails.append(f"missing required mention: {k}")
if re.search(r"\{\{\w+\}\}", s): fails.append("unfilled template field")
# first person voice: at least a few uses of I
if len(re.findall(r"\bI\b", s)) < 4: fails.append("first-person voice too thin")
print(json.dumps({"pass": not fails, "fails": fails, "notes": notes}, indent=1))
sys.exit(1 if fails else 0)
