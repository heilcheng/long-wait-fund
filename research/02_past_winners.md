# Past winners: comparable hackathons and earlier PetFinder.my competitions

Research date 2026-12-17. Sources are Google blog posts, NVIDIA and Zenn write-ups, news reports and search snippets. Kaggle pages were not read directly (JS rendering), so Kaggle-side details are marked unverified where needed. Google's posts name almost no authors and give almost no judging criteria; "why it won" lines are my inference unless the post quotes the judges.

## Part A. Product plus writeup plus video hackathons

### A1. Google, The Gemma 3n Impact Challenge (2025, winners announced 10 Dec 2025)
Over 600 projects were submitted. Eight winners were announced. Teams are not named in the post.

| Prize | Title | What was built | Judging strengths shown | Why it won |
|---|---|---|---|---|
| 1st | Gemma Vision | Chest-worn phone camera assistant for blind users, controlled by a handheld controller or voice, Gemma 3n via MediaPipe, Flutter app | Real user (builder's blind brother) shaped features; also took the Google AI Edge technology prize; a working device | Named real user, hands-free design, runs on device |
| 2nd | Vite Vere Offline | Turns photos into spoken step-by-step instructions for people with cognitive disabilities | Moved from a cloud API to fully offline Gemma 3n and local text-to-speech (cost and privacy story) | Clear user group, offline, cheap to run |
| 3rd | 3VA | Pictogram-to-expression communication aid for one named person with cerebral palsy | Fine-tuned locally with Apple MLX as a low-cost route to personalised AAC | Single real beneficiary plus a documented fine-tuning method |
| 4th | Sixth Sense for Security Guards | YOLO-NAS motion detector gating Gemma 3n to classify threats | Reported real-time handling of many camera feeds (post claims up to 16 cameras; unverified) | Clean two-stage pipeline |
| Unsloth | Dream Assistant | Voice assistant fine-tuned on one person's impaired speech | Per-user fine-tune with Unsloth | Personalisation with measurable benefit |
| Ollama | LENTERA | Offline WiFi microserver hosting an education hub on cheap hardware | Low-cost deployment story | Operating cost and reach |
| LeRobot | Graph-based Cost Learning and Gemma 3n for Sensing | Robot exploration planner with learned sensing-latency model (IGMC) | Technical depth | Novel ML component |
| NVIDIA Jetson | My (Jetson) Gemma | CPU-GPU hybrid voice interface on Jetson Orin | Energy and latency engineering | Hardware-efficient demo |

Source: Google blog "These developers are changing lives with Gemma 3n". Judging criteria were not stated in the post.

### A2. Google, MedGemma Impact Challenge (announced 2026)
Over 850 teams. Main track winners (judges' reasons not stated in the post):
- 1st EpiCast: mobile-first demo turning community health workers' local-language observations into structured WHO outbreak signals, fine-tuned MedGemma plus MedSigLIP and HeAR.
- 2nd Sunny: private skin-change self-check app producing structured reports from photos.
- 3rd FieldScreen AI: on-device TB screening combining chest X-ray and cough audio.
- 4th Tracer: reconciles physician-note hypotheses with test results and flags discrepancies for human review, with confidence scores.
- Special prizes: ClinicDx (offline, integrated into OpenMRS, queries 160+ WHO and MSF guidelines), UniRad3s, BridgeDx (edge), CaseTwin and BigTB6 (agentic workflows).
Why they won (inference): each is a deployable workflow for a named user (community health worker, rural clinic), fine-tuned or adapted model, mobile or offline demo, and integration with an existing system (OpenMRS, WHO schema). The post says they were "demos".

### A3. Google, Gemma 4 Good Challenge (winners announced Aug 2026)
Unlike the other two posts, this one quotes the judges:
- 1st GEM-4: elderly-care robot assistant; judges praised a closed-loop data engine (a large Gemma labels clips, a small fine-tuned Gemma controls the robot).
- 2nd Trido: voice-controlled whiteboard for educators with disabilities; "deep user empathy and robust offline fallback loop."
- 3rd PenguinAgent: offline wildlife analysis dashboard; "technical thoroughness and RAG-grounded scientific reporting."
- 4th DEMENTOR: dementia companion; hardware integration, edge orchestration, data privacy.
- Prizes: Gem-Care (word error rate 19.0 percent versus 32.7 percent for the base model, a reported before/after metric), CodeBuddy ("masterclass in offline edge AI design", teacher dashboard), Project Rosie (non-hallucinatory design, deterministic templates for the risky part), MindBridge (TestFlight-ready build, on-device benchmarks), PreVillage (7.5 tokens per second on a Raspberry Pi 5, self-healing RAG loop), KawanIsyarat (memory-aware routing, latency tuning), PathOS (RL alignment, complete on-device pipeline).
Why they won: judges rewarded user empathy, offline robustness, a quantified benchmark, and a second surface for a second stakeholder (teacher dashboard).

### A4. Google, Unlock Global Communication with Gemma (2025)
Google developers blog "Multilingual innovation in LLMs: How open models help unlock global communication" profiles projects from this challenge. I did not read it in full; contents of that post are unverified here. Treat as same pattern: fine-tuning for a low-resource language plus a usable demo.

### A5. DEV Community Gemma 4 Challenge
A DEV post "Congrats to the Gemma 4 Challenge winners" exists in search results. Not read; unverified. It is a post-based challenge and less comparable.

## Part B. Earlier PetFinder.my competitions

### B1. PetFinder.my Adoption Prediction (2019)
- Task: predict adoption speed in 5 classes, metric quadratic weighted kappa (QWK). Data: tabular listing fields, free-text descriptions, images, sentiment metadata.
- Winner: team "Bestpetting" (Pavel Pleskov), $10,000 first prize announced April 2019. They were later disqualified for hiding scraped data inside the model, discovered by a volunteer (reported as sixth-place finisher Benjamin Minixhofer by Vice; another source spells the name differently) when integrating solutions into the PetFinder.my site. The team apologised and offered to refund (outcome of refund unverified). Sources: Vice, The Register, hyper.ai, Habr.
- Lesson for us: the sponsor actually tried to put winning code into production. Solutions that are reproducible, small and clean are the ones that can be integrated. Do not use hidden or scraped data.
- 2nd place write-up (slides by upura, Speaker Deck; slides partly garbled): LightGBM was the strongest single model, plus XGBoost, a neural network, and a Ridge stacker. Features: all tabular columns, per-RescueID aggregates, TF-IDF and word embeddings reduced by SVD, pretrained CNN image embeddings reduced by SVD, image size, duplicate-image hashes (test rows matching train images get the train label). Rank averaging, tuned class thresholds, seed averaging, adversarial validation (helped public, unclear on private). Private QWK roughly 0.447 to 0.455 across seed runs. This puts the top of the leaderboard in the mid 0.45 range (the exact 1st place score is unverified).
- Take-away: top QWK was only about 0.45, so the task is noisy; text and image embeddings plus gradient boosting and threshold tuning were the shared recipe.

### B2. PetFinder.my Pawpularity Contest (2021 to 2022)
- Task: predict Pawpularity score (1 to 100) from a photo and 12 binary metadata flags, metric RMSE. 3,537 teams.
- 1st place, Gilberto Titericz (NVIDIA KGMON): frozen pretrained transformer and CNN embeddings concatenated and fed to RAPIDS cuML SVR as the regression head; hill climbing to choose which model features to combine; also used OpenAI CLIP-derived metadata (finer tags like breed or "sleeping dog" instead of the 12 flags). Sources: NVIDIA blog, Zenn summary. Official private RMSE was not found in any source I read (unverified; the leaderboard top is roughly 17.0 to 17.2 from memory, unverified).
- Other top solutions (Zenn summary): BEiT was the best single model for the 1st and 6th place solutions; ConvNeXt and Swin also used; center crop to keep aspect ratio improved CV; DLDL (label distribution learning) in 9th; MixOut; the 6th place solution found that adding dog/cat as an input did not help but predicting dog/cat as an auxiliary target did.
- Metadata lesson: the 12 hand-labelled flags carry almost no signal. A tutorial EDA reports RMSE about 20.9 for predicting the training mean and about 20.7 when predicting by cat versus dog. The PETS-SWINF paper (arXiv 2201.06061) reports test RMSE about 17.72 with metadata and about 17.76 without it (from a search snippet; verify before quoting). Image-derived features did all the work.
- Duplicate-image "Pet1" leak trick was reported on the discussion board; the 1st, 3rd and 6th place solutions reportedly did not use it.

## Patterns that win
- Name one real beneficiary and show them. Gemma Vision, 3VA and Dream Assistant each centre a named person or user group; Gemma 4 judges praised "deep user empathy".
- Show the system working end to end in the video: a real phone, device or deployed URL, not slides. Many winners are described as demos running on actual hardware.
- Quantify the ML. Gem-Care quoted 19.0 percent versus 32.7 percent word error rate; PathOS, PreVillage and MindBridge shipped on-device benchmarks. We should put a before/after number (QWK or RMSE versus a mean baseline) in the first 30 seconds of the video.
- Fine-tune or adapt for the niche, and say how (Unsloth, MLX, GRPO, RAG). A documented method is cheap evidence for the Data Science score.
- Make operating cost visible: offline, small model, cheap hardware (LENTERA, Raspberry Pi demos). This maps straight to the Operating Cost criterion.
- Add a second stakeholder view (teacher dashboard, clinician review, human-in-the-loop flags). Judges singled these out.
- Constrain the risky part with deterministic logic or retrieval grounding (Project Rosie, PenguinAgent RAG) so the system does not hallucinate.
- Integrate with something that exists (OpenMRS, WHO schemas, WhatsApp, TestFlight build). Viability reads as higher when a real channel is used.
- For the data science half: simple robust recipes beat novelty. Frozen embeddings plus SVR or GBM, careful CV, stacking and threshold or ensemble tuning won both PetFinder competitions. Do not lean on the metadata flags; use image or text embeddings.
- Keep the data clean. The 2019 winner was disqualified for hidden scraped data; reproducibility matters because the sponsor reads the code.

## References
- https://blog.google/technology/developers/developers-changing-lives-with-gemma-3n/ (read)
- https://blog.google/innovation-and-ai/technology/developers-tools/winning-entries-gemma-4-good-challenge/ (read)
- https://blog.google/innovation-and-ai/technology/health/med-gemma-impact-challenge/ (read)
- https://developers.googleblog.com/en/unlock-global-communication-gemma-projects/ (search result only, unread)
- https://dev.to/devteam/congrats-to-the-gemma-4-challenge-winners-4fgc (search result only, unread)
- https://developer.nvidia.com/blog/fast-fine-tuning-of-ai-transformers-using-rapids-machine-learning/ (read, limited)
- https://zenn.dev/kohecchi/articles/efc6d291dec289 (read)
- https://speakerdeck.com/upura/kaggle-petfinder-2nd-place-solution (read, garbled)
- https://arxiv.org/pdf/2201.06061 (snippet only)
- https://opassos.github.io/blog/tutorial/eda/2021/10/22/EDA-PetFinder.html (snippet only)
- https://www.github.com/atfortes/Pawpularity (bronze Swin plus XGBoost, snippet only)
- https://www.vice.com/en/article/kaggle-data-science-community-rocked-by-pet-adoption-contest-cheating-scandal (snippet only)
- https://www.theregister.com/2020/01/21/ai_kaggle_cheat/ (snippet only)
- https://hyper.ai/en/news/10449 and https://habr.com/ru/post/484264 (snippets only)
- https://www.petfinder.my/Kaggle (snippet only)

## Unverified and gaps
- Official final scores for the 2019 and 2021 winners.
- Winning team names for the three Google hackathons (not in the posts; see each Kaggle writeup).
- Actual judging rubrics for the Google hackathons.
- Whether judges shortlisted on video alone in those competitions.
