# Long Wait Fund: design and pre-registered question

Fixed 2026-12-17, before any model was fit or any outcome looked at. Only class base rates and column formats had been seen. Changes after this date go in the Amendments section with a date and a reason.

## The product in one paragraph

Long Wait Fund is a sponsorship and matching add-on for PetFinder.my. A rescuer fills in the same fields they already fill in for a listing. A model running in the browser estimates how likely the pet is to still be waiting after 100 days and turns that into a care budget: days of food and shelter it will probably need, plus any vet items not yet done (vaccination, deworming, sterilisation). Donors sponsor weeks of care for a named pet. A sponsor company puts money into a matching pool, and the pool doubles gifts only for pets the model ranks as likely long stays, because those are the animals that cost rescuers the most and that a "cute pet first" browsing pattern skips. PetFinder.my keeps a small platform share. Everything runs as a static site with no server-side inference.

## Why this question

The rubric gives 30 points to data science that "solves a real part of the product" and 30 to a viable path to money. In this design the model decides where the sponsor's matching money goes and how big each pet's goal is. If the model cannot pick long stays better than chance, the product falls back to an equal split and the ML is decoration. So the question the notebook must answer is whether it can.

## Primary question

Using only fields a rescuer enters at listing time, can a model trained on PetFinder.my listings pick out, among rescuers it has never seen, the pets that will still be unadopted after 100 days (AdoptionSpeed = 4), well enough that a matching pool steered to the model's top 20% reaches long-stay pets at least 1.5 times as often as an equal split?

## Data and split

- PetFinder.my Adoption Prediction train.csv, 14,993 listings. Its test set has no labels, so it is not used.
- Rescuers post many listings and share writing style and photo habits. Every split is grouped by RescuerID so the model never sees a rescuer it is scored on.
- Final test: 20% of rescuers held out once, chosen by a fixed seed (2026), scored once at the end. Model choice uses 5-fold GroupKFold on the other 80%.
- Features allowed: Type, Age, Breed1, Breed2, Gender, Color1 to 3, MaturitySize, FurLength, Vaccinated, Dewormed, Sterilized, Health, Quantity, Fee, State, VideoAmt, PhotoAmt, and the Description text. Not allowed: RescuerID, PetID, Name as an identifier, and any count of a rescuer's listings (a new rescuer has none, and it leaks across the split).

## Pre-specified metrics

- P1. ROC AUC for AdoptionSpeed = 4 on the held-out rescuers, with a 95% interval from 2,000 bootstrap resamples of rescuers.
- P2. Targeting lift: share of long stays among the model's top 20% of held-out listings, divided by the held-out base rate. Success means lift of at least 1.5 with the lower 95% bound above 1.2.
- P3. Calibration: Brier score against the base-rate forecast, and a reliability curve.
- Baselines, scored the same way: the base rate, a logistic regression on Age and Type only, and a full logistic regression on the same features.
- Secondary: quadratic weighted kappa on the five AdoptionSpeed classes, for comparison with the 2019 competition; error analysis by species, age band, state, colour and photo count.

## Decision rules fixed now

- Model family: logistic regression and LightGBM are both fit. The deployed model is LightGBM only if its grouped-CV AUC beats logistic by 0.01 or more; otherwise logistic ships, because it is smaller and easier to audit.
- Description text (TF-IDF into a logistic score, stacked) ships only if it adds 0.01 or more grouped-CV AUC.
- If P2 fails, the writeup says so and the product uses the model only for the care budget, with the matching pool split equally.

## What the notebook cannot test

There is no donation data. The fundraising numbers (conversion, gift size, retention, match effect) come from published studies and are shown as a range with each assumption named, not as a result.

## Amendments

- 2026-12-17, after the one look at the held-out rescuers and after an internal review: the baseline for the days error is now the median of the training days rather than the mean (the best constant for absolute error). The economics section now counts sponsor money only as matches on gifts to matched pets, instead of a flat sponsor fee, and lists its sources in the notebook. Both are reporting changes: neither touches P1 to P3, the model, or any choice made with the test set.
