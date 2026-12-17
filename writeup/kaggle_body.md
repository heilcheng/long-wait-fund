**Live demo:** https://heilcheng.github.io/long-wait-fund/ | **Notebook:** https://www.kaggle.com/code/haileycheng/long-wait-fund-model-and-validation | **Code (MIT):** https://github.com/heilcheng/long-wait-fund | **Video:** in the media gallery

## The problem

In the 14,993 PetFinder.my listings from the 2019 Kaggle data, 28% of pets were still unadopted after 100 days. Those pets cost rescuers the most, since food and vet bills run every day they wait, and they are the ones a browsing donor skips: the kitten gets the click, the five-year-old black dog does not.

Long Wait Fund is an add-on for the listing site. It sizes each pet's care budget to how long it will probably wait, and uses a sponsor's money to double gifts for the pets most likely to wait longest. The model decides who gets the match and how big each goal is.

![fig1_who_waits](https://raw.githubusercontent.com/heilcheng/long-wait-fund/main/figures/fig1_who_waits.png)

*Figure 1. Share still unadopted after 100 days by species and age, 95% Wilson intervals. Pets six months and older wait 100+ days about twice as often as young ones.*

## What it does

1. **List a pet.** A rescuer fills in the usual fields. As they type, the model shows the chance of still waiting after 100 days, the expected days of care, and the inputs pushing the estimate most. That becomes a care budget: RM 8 a day for the expected days, plus vaccination, deworming, sterilisation or an injury check if not done yet.
2. **Sponsor a pet.** Donors see named pets sorted by expected wait, each with a progress bar. Pets in the model's top fifth carry a "Gifts doubled" badge. Default asks are one week and one month of that pet's care.
3. **Sponsor dashboard.** The matching sponsor (invented for the demo) sees its pool, what it unlocked, a log of blocked abuse, and a CSV impact report.

![screenshot_list](https://raw.githubusercontent.com/heilcheng/long-wait-fund/main/figures/screenshot_list.png)

![screenshot_board](https://raw.githubusercontent.com/heilcheng/long-wait-fund/main/figures/screenshot_board.png)

## Who pays, and how money reaches rescuers

| Step | Who pays or gets paid | In the demo |
|---|---|---|
| Donor sponsors a named pet, minimum RM 10 | Pet lovers | Simulated checkout (Stripe Checkout in production) |
| Sponsor adds the same amount for top-fifth pets, up to RM 300 per pet and RM 100 per donor a month | Pet food, insurance or clinic brands | Invented sponsor, RM 5,000 pool |
| 95% to the rescuer as a care grant, 5% to the platform | Rescuers and PetFinder.my | Shown, not moved |
| Food money released weekly, vet items against a clinic receipt | Rescuers | Described, not built |

A sponsor buys a visible placement beside pet stories plus a report of which animals it fed, and pays only when a real gift lands on a matched pet. Donors respond to matches: in a field experiment with about 50,000 donors, a match offer raised revenue per letter by 19% (Karlan and List, 2007).

## The model and how I tested it

Before fitting anything I fixed the question, split and decision rules in a dated commit (DESIGN.md, copied into the notebook): using only the listing form, can a model pick out, among rescuers it has never seen, the pets still waiting after 100 days, so that a pool given to its top fifth reaches them at least 1.5 times as often as an equal split?

Rescuers reuse wording and photo habits, and the ten biggest posted 13% of all listings, so a random split would flatter the model. I trained on 12,161 listings and held out 20% of rescuers (1,119 rescuers, 2,832 listings), scored once at the end. Model choice used 5-fold cross-validation grouped by rescuer; no rescuer ID is an input.

| Model, held-out rescuers | AUC (95% interval) | Long-stay rate in top fifth vs average |
|---|---|---|
| Age and species only | 0.64 (0.60 to 0.68) | 1.43x (1.25 to 1.60) |
| **Logistic regression, all fields (shipped)** | **0.74 (0.71 to 0.77)** | **1.94x (1.76 to 2.11)** |
| LightGBM, all fields | 0.75 (0.72 to 0.77) | 2.05x (1.86 to 2.19) |
| LightGBM plus description text | 0.75 (0.72 to 0.78) | 1.97x (1.82 to 2.13) |

The rules were to ship LightGBM only if it beat logistic regression by 0.01 AUC in cross-validation, and to add description text only if it added 0.01. Neither did (-0.002 and +0.009), so I shipped a logistic regression that gives identical numbers in JavaScript and Python.

The pre-registered test passed. In the model's top fifth, 61% of held-out pets waited 100+ days, against 31% overall: a lift of 1.94 times (95% interval 1.76 to 2.11). A simple rule on age and species alone reaches 1.43 times, so the other fields add real targeting, not just "older pets wait longer".

![fig2_targeting](https://raw.githubusercontent.com/heilcheng/long-wait-fund/main/figures/fig2_targeting.png)

*Figure 2. Left: ranking on held-out rescuers. Right: long-stay share among matched listings as the matched share grows, 95% rescuer-bootstrap band.*

The probabilities are usable as shown: the Brier score is 17% better than forecasting the base rate, and the reliability plot sits near the diagonal (Figure 3). The days estimate is rougher: mean absolute error 32 days against 37 for a constant guess, and quadratic weighted kappa 0.38 on the five bands. The budget covers 100 days and renews if the pet is still waiting.

![fig3_calibration](https://raw.githubusercontent.com/heilcheng/long-wait-fund/main/figures/fig3_calibration.png)

*Figure 3. Predicted against observed long-stay rate by decile, held-out rescuers, 95% Wilson intervals.*

## Where the model is wrong

Ranking holds across species, ages, coat colours and photo counts, with AUC between about 0.70 and 0.80 in every group (Figure 4). The clearest miss is geography: outside Selangor and Kuala Lumpur, 41% of pets waited 100+ days but the model predicted 34%, so rescuers in smaller states would get fewer matches than they should. A per-state correction would fix that.

![fig4_error_analysis](https://raw.githubusercontent.com/heilcheng/long-wait-fund/main/figures/fig4_error_analysis.png)

*Figure 4. AUC by group with rescuer-bootstrap intervals (left); observed against predicted long-stay rate (right).*

## Safeguards against bots and abuse

- The match is paid only on a settled payment, so clicks, shares and fake accounts unlock nothing. A bot can move at most as much sponsor money as it spends.
- Gifts under RM 10 are refused. Stripe Malaysia charges 3% plus RM 1, and tiny charges are the signature of card testing.
- More than three gifts a minute from one device is blocked.
- Each pet's match is capped at RM 300 and each donor's at RM 100 a month. Gifts from a rescuer's own payout card to their own pets are not matched, and matches are held 14 days so a chargeback reverses them. Vet items are paid only against a receipt.
- The match decision is locked at publishing and an edit can only lower it, so a rescuer cannot edit a listing into a match. A match is paid out only after a clinic visit or PetFinder.my's listing moderation confirms the pet's age and vet status. In production these rules run on the payment server.

## Cost against money raised, per 1,000 active users a month

The app is static files plus a 9 KB model, and inference runs on the visitor's phone. The demo is hosted free on GitHub Pages; in production Cloudflare Pages is also free, and a gift ledger on Workers and D1 fits its free tier at this scale; I add RM 25 a month for the paid Workers plan in the high case.

| Case | Donors | Card fees | Sponsor matches | Net raised | Hosting and inference |
|---|---|---|---|---|---|
| Low | 5 | RM 8 | RM 20 | RM 110 | RM 0 |
| Mid | 10 | RM 19 | RM 90 | RM 371 | RM 0 |
| High | 16 | RM 40 | RM 331 | RM 1,117 | RM 25 |

Assumptions, sourced in the notebook: 0.5%, 1.0% or 1.6% of active users give in a month; gifts of RM 20, 30 or 50; 10 to 30% give monthly, with 71% retained after a year; a 0, 10 or 20% uplift on matched pets; 20, 30 or 40% of gift money landing on matched pets. Counting card fees as cost, every case raises at least 14 ringgit per ringgit spent. Fees are 5 to 8% of gifts, which is why the minimum gift is RM 10.

![fig5_economics](https://raw.githubusercontent.com/heilcheng/long-wait-fund/main/figures/fig5_economics.png)

*Figure 5. Raised against running cost per 1,000 active users a month.*

## Limits

- The lift shows who waits, not that a match helps them. No data here contains donations, so the money figures come from published studies. The first thing I would run with PetFinder.my is an A/B test of matched against unmatched pets, measuring money raised and days to adoption.
- The training data is from 2017 to 2018, so the model needs refitting before launch.
- Payments and the sponsor are simulated. Steering a match can feel unfair to the pets it skips, so every pet stays on the board and the rule is stated on the page.

## References

Karlan and List (2007), *American Economic Review* 97(5). M+R Benchmarks 2025. Stripe Malaysia pricing. Cloudflare Pages documentation. PetFinder.my Adoption Prediction (Kaggle, 2019).
