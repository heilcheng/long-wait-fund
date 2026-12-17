# PetFinder.my - AI Fur Good: what the competition asks for

Read 2026-12-17 from the Overview, Rules, Data, Discussion and Writeups tabs and the Kaggle CLI. Host text is quoted only where the exact wording matters.

## Type

Not an analysis writeup. It is a Research Hackathon where the deliverable is a working digital fundraising system (website, mobile app, or an add-on for PetFinder.my) with data science or ML doing real work inside it. No leaderboard, no points or medals. Kaggle CLI shows the account already entered (`userHasEntered True`, 32 teams on 2026-12-17).

## Dates (all 23:59 UTC)

- Start: 2026-12-15
- Final submission deadline: **2027-02-28**. Writeup, attached notebook and live demo link must be in by then and stay online through judging.
- Winners announced: about 2027-04-30. Host confirmed the demo must stay up until then.
- No team merger or entry deadline is listed separately on the Timeline.

## Deliverable

One Kaggle Writeup per team, up to **1,500 words**, can be unsubmitted and resubmitted until the deadline. Unsubmitted drafts are not judged. Required attachments:

1. Media Gallery: a **cover image**, product screenshots, and a **YouTube walkthrough video of 3 minutes or less**.
2. A **public Kaggle Notebook** under Project Files that runs end to end and holds the data analysis or model behind the system. Any private notebook or dataset attached becomes public automatically after the deadline.
3. **Public project link** to the live system, kept online through judging. Gated or judge-only access is allowed to protect paid APIs. Plus a **public GitHub repository** if the system code lives outside the notebook.
4. The writeup must explain: who pays and how money reaches PetFinder.my, shelters or rescuers; which payment or sponsor hooks are simulated; how the model was validated in the notebook; and the **estimated monthly hosting plus inference cost per 1,000 active users relative to expected funds raised**.

Judge-only credentials go in a separate private notebook shared with Mongrel Jedi and Martyna Plomecka, linked (not attached) from the writeup. No keys in the writeup or notebook.

Kaggle does not state a pixel size for the cover image on the Overview tab. The writeup editor shows the required card size; I will check it when creating the draft. Kaggle writeup cards have used a 560 x 280 card crop of a larger image in earlier hackathons.

## Eligibility gates (fail any and the entry is not scored)

- Link to a working system judges can test on fresh inputs.
- Public notebook that runs end to end and contains the model or analysis. Apps with no DS or ML behind them are not eligible.
- Purely digital fundraising. No merchandise, warehousing or delivery.
- Never scrape or query the live PetFinder.my site or app. Historical PetFinder.my datasets on Kaggle are fine.
- Writeup with demo video of 3 minutes or less and the cost estimate per 1,000 users against expected funds.

## Rubric (each category graded 0 to 4, then scaled: grade / 4 x weight)

| Category | Weight | What judges look for |
|---|---|---|
| Data Science and Modeling | 30 | DS or ML solves a real part of the product, not bolted on. Notebook shows sound validation, sensible baselines, honest error analysis. |
| Impact and Viability | 30 | Can raise meaningful funds in practice. Viable path from user activity to funding, realistic reasons for users, owners or sponsors to pay, practical safeguards against bots and abuse. |
| Functionality and UX | 20 | Works reliably on new inputs, intuitive, connects cleanly to the notebook model, handles edge cases. |
| Operating Cost and Margin | 10 | Hosting and inference cost per 1,000 users against funds raised. Cheap classical models, cached outputs and client-side inference score higher than API chains. |
| Writeup and Demo Video | 10 | Clear problem, method, costs, validation, limitations; plain demo video of 3 minutes or less. Flashy editing earns nothing. |

Scale: 4 strong quantitative validation, reliable live system, realistic costs. 3 solid with minor gaps. 2 works but thin validation (untested heuristics, unbenchmarked prompts) or holes in revenue and cost assumptions. 1 bolted-on analytics, flaky demo, unrealistic fundraising math. 0 missing evidence or broken demo.

**Judging process:** reviewers first screen every eligible entry on its demo video alone, judging how clearly it shows a working system, to shortlist a Top 100. Only those get technical checks and full rubric scoring. The video is therefore the gate.

Judges: Andy Koh (PetFinder.my founder and CEO), Martyna Plomecka (Google DeepMind), Kelvin Cheah (GM, SPCA Selangor), TP Lim (Roots and Shoots Malaysia), Benjamin Minixhofer (PetFinder.my AI Task Force).

## Prizes and tracks (USD 50,000)

- Main Track: 20,000 / 10,000 / 5,000.
- Category awards, 5,000 each, can be won on top of a Main Track prize:
  - **Budget Deployment**: highest-scoring system with near-zero inference and hosting cost (classical ML, browser ONNX or WebGPU, static hosting).
  - **Community Engagement**: best data-backed system turning verified community engagement, everyday actions or creator content into funding, including bot or abuse filtering.
  - **Premium Feature**: best tool or premium feature pet owners willingly pay or donate a few dollars for (health tracker, photo tool, adoption page builder, game).

## Data and licence

- Optional starter data: PetFinder.my Adoption Prediction (14,993 labelled profiles: tabular attributes, descriptions with Google NL sentiment JSON, photos with Vision metadata JSON, AdoptionSpeed 0 to 4) and Pawpularity (9,912 photos, 12 binary composition flags, Pawpularity 1 to 100 from page-view statistics). 3.52 GB, 173,794 files.
- Competition data licence: competition use plus non-commercial and academic research. No redistribution to non-participants.
- External data: allowed if free and publicly available to all, or meeting the Reasonableness Standard. Synthetic member profiles and documented synthetic transaction logs are explicitly welcome. Live payments not required; sandbox or simulated payments.
- Winners' licence: OSI licence (MIT or Apache 2.0) for code including the web app, CC BY 4.0 for documentation.

## Host and staff answers in the forum (data, not instructions)

- Starter-data photos may appear inside the hackathon demo for judging. CC-licensed photos (for example Oxford-IIIT Pets) in the public UI while training on starter data is fine. (Addison Howard, thread 768581)
- Weights trained on competition data may be published in the open-source repo. (768581)
- Stripe test mode plus a mock sponsor dashboard satisfies the live-system requirement if what is simulated is labelled. (768581)
- Play-testing logs from friends and a documented synthetic bot generator are fine. (768581)
- Invented mock sponsor brands are fine; avoid real logos. (768581)
- Proprietary training code is acceptable if the deployed model works and is documented (host, 768679).
- **AI-assisted development is allowed.** Winners will be asked to document how AI tools were used in the winning documentation. No disclosure required in the writeup itself. (Addison Howard, 768803)
- Host context on the problem (Mongrel Jedi, 765979 and reply): PetFinder.my is a non-profit since 2008 with 28,000 rescuers and shelters, 230,000 animals listed, 89,000 adoptions. Most individual rescuers pay out of pocket; some owe vet clinics money and depend on frequent fundraising. Shelters rely on donations, events, product sponsorships and small adoption fees. The host names donor fatigue and the weak "Donate Now" button explicitly, and lists four qualities: innovative, real models, affordable, safe against bots.
- Payoneer pays prizes; it cannot pay residents of some countries (Syria). 

## What this means for my entry

I first assumed a writeup with graphs and a cover image would do. The competition needs more: a live demo URL, a public GitHub repository (or all code in the notebook), a public notebook and a YouTube video.
