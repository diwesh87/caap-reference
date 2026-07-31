# Synthetic Dataset

`data/synthetic_resumes.json` contains **200 entirely synthetic resumes**. There are no real people, no real names, and no demographic data anywhere in this dataset or in the generator that produced it.

## Generation methodology

The dataset is produced by [`data/generate_dataset.py`](../data/generate_dataset.py), which:

1. Defines four categories, each with a feature-value range chosen to *target* a specific outcome once run through the reference Decision Engine (`RuleBasedEngineV1`):

   | Category | Target zone | Target outcome | Feature profile |
   |---|---|---|---|
   | `strong` | HIGH | autonomous HIRE | 10-20 yrs experience, 7-10 skills, master/phd, 3-5 certs, portfolio present, senior titles |
   | `average` | MODERATE | autonomous HIRE/REJECT, flagged for review | 7-10 yrs experience, 6-8 skills, bachelor/master, 2-4 certs |
   | `borderline` | LOW | mandatory `HUMAN_REVIEW` (Acc.4) | 2-5 yrs experience, 3-5 skills, associate/bachelor, 0-2 certs |
   | `unsuitable` | HIGH | autonomous REJECT | 0-1 yrs experience, 0-1 skills, none/high_school, no certs, no portfolio |

2. For each category, samples random synthetic candidates from that range (fixed random seed `20260731`, for reproducibility) and **runs each one through the actual `FeatureExtractionService` → `RuleBasedEngineV1` → `ConfidenceEngine` → `ThresholdEngine` chain** — the same code the live pipeline uses, not a hand-derived approximation of it.
3. Only accepts a candidate into the dataset if the zone it actually lands in matches the category's target zone. Candidates that don't (e.g. an "average" candidate that happens to compute into LOW) are discarded and regenerated.
4. Repeats until 50 verified candidates exist per category (200 total), then shuffles.

This means the dataset is guaranteed to exercise all three confidence zones and all four decision outcomes *against the real reference engine*, and will automatically stay correct if `RuleBasedEngineV1`'s weights or `ConfidenceEngine`'s calibration ever change — regenerating the dataset (`python data/generate_dataset.py`) re-verifies against whatever the engine currently does, rather than silently going stale.

## What's in each record

Each entry is a `ResumeInput` (see `caap-spec/spec/openapi.yaml` → `ResumeInput`) plus two bookkeeping fields prefixed with `_` (stripped before being sent to the pipeline):

- `_expected_category`: which of the four generation categories produced this candidate.
- `_expected_confidence_zone`: the zone this candidate was verified to land in at generation time.

`candidate_ref` values follow the pattern `SYN-{CATEGORY}-{index}` (e.g. `SYN-STRONG-0031`) — a synthetic identifier, never a name.

## No demographic data, by construction

The feature set the Decision Engine operates on — years of experience, skill list, education level, certifications, portfolio presence, prior title seniority — contains no protected characteristics (no name, age, gender, ethnicity, address, photo, or anything correlated with them by construction of the generator). This is a property of the synthetic scenario's feature set, not a fairness claim about the rule-based engine's weights, which are illustrative (see the top-level README's disclaimer) — a real deployment would need its own fairness and disparate-impact review regardless of what features it uses.

## Seeding the database

`data/seed_db.py` loads this dataset and runs every record through the live `DecisionPipeline`, persisting real decisions/explanations so a fresh deployment has a populated decision feed, escalation queue, and non-empty CAAP metrics instead of an empty dashboard:

```bash
python data/seed_db.py
```

Expected output on the unmodified dataset and default thresholds (`CAAP_CONFIDENCE_THRESHOLD_HIGH=0.85`, `CAAP_CONFIDENCE_THRESHOLD_LOW=0.65`):

```
Seeded 200 decisions.
Outcomes: {'HIRE': 100, 'HUMAN_REVIEW': 50, 'REJECT': 50}
Confidence zones: {'MODERATE': 50, 'LOW': 50, 'HIGH': 100}
```

100 HIGH-zone decisions (50 `strong` → HIRE, 50 `unsuitable` → REJECT, both confident and autonomous), 50 MODERATE-zone decisions (`average` → autonomous HIRE/REJECT but flagged for review), and 50 LOW-zone decisions (`borderline` → `HUMAN_REVIEW`, with **zero** autonomous HIRE/REJECT among them — the Confidence Floor Compliance metric on this seeded data should read exactly `1.0`).
