# Long Wait Fund

![Long Wait Fund](figures/cover_1600x800.png)

My entry for the Kaggle hackathon [PetFinder.my - AI Fur Good](https://www.kaggle.com/competitions/petfinder-ai-fur-good), which asks for a working, low-cost digital fundraising system for PetFinder.my, shelters and rescuers.

- **Live demo:** https://heilcheng.github.io/long-wait-fund/
- **Notebook (model and validation):** https://www.kaggle.com/code/haileycheng/long-wait-fund-model-and-validation
- **Demo video (2 min):** https://www.youtube.com/watch?v=qDoGGeqDoJs
- **Writeup:** https://www.kaggle.com/competitions/petfinder-ai-fur-good/writeups/long-wait-fund-sponsor-matching-for-the-pets-that (source in [writeup/WRITEUP.md](writeup/WRITEUP.md))

## The idea

About three in ten pets listed on PetFinder.my are still waiting for a home after 100 days. Those pets cost their rescuers the most, and they are the ones a browsing donor is least likely to pick. Long Wait Fund is an add-on for a listing site that does two things:

1. It gives every pet a care budget sized to how long it will probably wait: days of food and care, plus any vaccination, deworming or sterilisation still to do.
2. It steers a sponsor company's matching money to the pets a model expects to wait longest, so gifts to those pets are doubled.

The model runs in the visitor's browser from a 9 KB JSON file. There is no server-side inference, so hosting is free on any static host.

## Does the model work?

I fixed the question, the split and the decision rules in [DESIGN.md](DESIGN.md) before fitting anything. The test: using only what a rescuer types into a listing, can a model pick out, among rescuers it has never seen, the pets that will still be unadopted after 100 days?

| Model, held-out rescuers | AUC (95% interval) | Long-stay rate in top fifth vs average |
|---|---|---|
| Age and species only | 0.64 (0.60 to 0.68) | 1.43x |
| **Logistic regression, all fields (shipped)** | **0.74 (0.71 to 0.77)** | **1.94x** |
| LightGBM, all fields | 0.75 (0.72 to 0.77) | 2.05x |

In the model's top fifth, 61% of pets waited 100+ days against 31% overall, so a matching pool steered by the model reaches long-stay pets about twice as often as an equal split. LightGBM did not beat logistic regression by the margin I had set in advance, so the simpler model ships.

![Targeting](figures/fig2_targeting.png)

What this does not show: that a match raises more money or gets a pet adopted sooner. No public dataset has donations, so the fundraising numbers in the writeup are built from published studies and labelled as assumptions.

## Layout

- `DESIGN.md`: the question, split and decision rules, committed before any model was fit.
- `notebook/long_wait.py`: the analysis and model. `notebook/build_ipynb.py` turns it into the Kaggle notebook in `notebook/kaggle/`.
- `app/`: the web app (`index.html`, `app.js`, `model.js`, `pets.js`, `style.css`, `model.json`). No build step, no server code.
- `tests/parity.js`: checks that the JavaScript model gives the Python numbers on 25 held-out listings and survives bad inputs.
- `writeup/`: the writeup, rendered from a template so every number comes from `results.json`, and `gate.py`, a length and style check.
- `video/`: narration text and the Playwright scripts that record the demo and take the screenshots.
- `research/`: notes on the competition rules, past winners and the literature.

## Reproduce

```bash
python3 -m venv .venv && .venv/bin/pip install pandas numpy scikit-learn lightgbm matplotlib scipy
PF_DATA=path/to/petfinder-adoption-prediction/train/train.csv PF_OUT=nb_out .venv/bin/python notebook/long_wait.py
cp nb_out/model.json app/ && node tests/parity.js nb_out
python3 -m http.server 8765 --directory app
```

The full run takes about ten minutes on a laptop (`N_BOOT=200` for a quick one). The numbers in the writeup, `results.json`, `app/model.json` and `figures/` are the output of the public Kaggle notebook run. A local run with other library versions gives the same held-out results for the shipped model and moves the cross-validation figures in the third decimal.

## Data and what is simulated

The model is trained on the PetFinder.my Adoption Prediction data (Kaggle, 2019) under the competition's terms; the data is not in this repo. The pets in the demo are invented, the sponsor is invented, and payments are simulated. Nothing here queries the live PetFinder.my site, and this project is not affiliated with PetFinder.my.

## Licence

MIT for code, CC BY 4.0 for the writeup and figures.
