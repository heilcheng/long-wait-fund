# Turns notebook/long_wait.py (percent-cell format) into a Kaggle notebook, with DESIGN.md as an appendix.
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
src = open(os.path.join(HERE, "long_wait.py")).read()
cells = []
for block in re.split(r"^# %%", src, flags=re.M)[1:]:
    head, _, body = block.partition("\n")
    if head.strip().startswith("[markdown]"):
        text = "\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in body.strip("\n").split("\n"))
        cells.append({"cell_type": "markdown", "metadata": {}, "source": text})
    else:
        cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": body.strip("\n")})
design = open(os.path.join(ROOT, "DESIGN.md")).read()
cells.append({"cell_type": "markdown", "metadata": {}, "source": "## Appendix: DESIGN.md as committed before any model was fit\n\n" + design.replace("\n# ", "\n### ")})
nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
      "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "kaggle", "long-wait-fund.ipynb")
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(nb, open(out, "w"), indent=1)
print("wrote", out, len(cells), "cells")
