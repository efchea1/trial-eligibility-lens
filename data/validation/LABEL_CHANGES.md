# Label changes

Changes made to hand labels after the first labelling pass, with the reason
for each. Scores computed after a change are not independent of the
classifier and should be reported with that caveat.

## Labelling rules

How each `human_*` column is decided. Settled 2026-12-08, partly while
reviewing classifier disagreements.

- **Performance status:** 1 only if the trial accepts ECOG 0–1 and no worse.
  Trials accepting ECOG 2 or worse are 0.
- **Kidney and liver:** a vague "adequate organ function" that names no organ
  is 0. A criterion that names the organ ("renal function", "liver
  dysfunction") or sets a specific lab test (creatinine, bilirubin, urine
  protein) is 1. An organ named inside a list of excluded illnesses
  (e.g. "…renal or hepatic disease…") counts.
- **Brain metastases:** an exclusion of leptomeningeal disease alone, with no
  brain or CNS metastases mentioned, is not a brain-metastases exclusion (0).
- **Donor-only exclusions:** still count.
- **Who labelled:** labels were drafted by Claude and reviewed by the author.

## 2026-12-08: lung-cancer, `human_performance` (9 trials, 1 → 0)

**File:** `lung-cancer_labelled.csv`

**Made after seeing classifier output.** These labels were reviewed only
because the scoring run showed the classifier disagreed with them. Every
change moves the label to agree with the classifier.

**Reason:** the category is "Performance status (ECOG 0-1 only)": a trial
counts only if it excludes people with ECOG 2 or worse. Each of these trials
accepts ECOG 2 or worse, so they were labelled against a looser definition
("has any performance-status rule").

| NCT ID | Criterion |
|---|---|
| NCT03924869 | ECOG Performance Status of 0, 1, or 2 |
| NCT05800587 | ECOG performance status of 0-3 |
| NCT03366675 | ECOG performance status of 0-2 |
| NCT04284774 | Karnofsky >= 50 (> 16 years), Lansky >= 50 (<= 16 years) |
| NCT04616209 | ECOG performance status of 0, 1, or 2 |
| NCT02293005 | ECOG performance status 0-2 |
| NCT02846792 | ECOG performance status of 0 to 2 |
| NCT04292119 | ECOG performance status ≤ 2 |
| NCT02633189 | ECOG performance status 0 to 2 |

**Not changed:** NCT02786589 stays 1 ("ECGO score of 0 or 1"). The
classifier misses it because of the typo; the label is correct.

**Caveat:** only the disagreement rows were re-checked against the
definition. Rows where label and classifier already agreed were not
re-reviewed, so a matching error on both sides would not have been caught.

**Effect on score** (classifier unchanged, commit 49dfff3):

| | Before | After |
|---|---|---|
| Positives | 26 | 17 |
| TP / FP / FN | 16 / 0 / 10 | 16 / 0 / 1 |
| Precision (95% range) | 1.00 (0.81–1.00) | 1.00 (0.81–1.00) |
| Recall (95% range) | 0.62 (0.43–0.78) | 0.94 (0.73–0.99) |

Results after this change, before any classifier fixes:
`lung-cancer_results_pre-fix.json`.

## 2026-12-08: lung-cancer, classifier pattern changes (no label changes)

Changes to `pipeline/leftout/classify.py`, made after reviewing the
disagreements in this same 30-trial sample. Scores on these 30 trials after
the changes are therefore optimistic; a fresh labelled sample is needed for a
fair estimate.

1. Performance status: also read the "ECGO" typo (NCT02786589).
2. Kidney and liver: read "liver and kidney dysfunction" and similar joined
   wording (NCT04506242, liver).
3. Brain metastases: read "central nervous system (CNS) metastases" and
   "metastases to central nervous system" (NCT06517953, NCT05664971,
   NCT03912389).
4. Kidney and liver: "adequate organ function" counts only when the criterion
   names the organ (removes 5 false kidney flags and 5 false liver flags).
5. Kidney: proteinuria and urine-protein criteria count (NCT03624309).
   **Untested for false flags in this sample:** all four trials here that
   mention urine protein are labelled kidney = 1, so nothing in this sample
   can show whether the pattern flags trials it should not. The classifier
   also marks these criteria "vague", because a threshold in grams ("1.0 g")
   is not read as a lab value.

Effect on the 30 trials: 15 predictions changed, all to agree with the label;
no prediction that agreed before stopped agreeing.

| Category | Precision before → after | Recall before → after |
|---|---|---|
| Kidney function | 0.77 → 1.00 | 0.94 → 1.00 |
| Liver function | 0.73 → 0.89 | 0.94 → 1.00 |
| Brain metastases | 0.80 → 0.83 | 0.84 → 1.00 |
| Performance status (ECOG 0-1 only) | 1.00 → 1.00 | 0.94 → 1.00 |

## Known limitations

Repeated criteria: near-identical criteria from the same sponsor can repeat
across trials, so trials are not fully independent and the 95% intervals are
somewhat narrower than they should be. Examples: NCT02442765, NCT02442778 and
NCT02446132 (Otsuka, Alzheimer disease) share the same systemic-disease
exclusion; NCT02477800 and NCT02484547 (Biogen) share "Indication of impaired
renal or liver function". Shared wording also appears across sponsors:
NCT03380442 (University of Helsinki) and NCT03429075 (Imperial College London)
use nearly the same "Medically significant condition …" exclusion.

Brain metastases: four trials are still flagged that are labelled 0. A rule
for sentences that allow or only measure brain metastases was drafted but not
applied.

| NCT ID | Sentence the classifier counts | Why the label is 0 |
|---|---|---|
| NCT02308020 | "Require immediate local therapy … for treatment of brain metastases." | The trial enrols people with brain metastases. |
| NCT05800587 | "No ongoing requirement for corticosteroids as therapy for CNS disease"; "Leptomeningeal disease" | The first is a sub-bullet of "CNS metastases are eligible, provided …:" (the splitter flattens nesting); the second is leptomeningeal-only. |
| NCT04284774 | "Measurable disease in patients with CNS involvement is defined as …"; "Leptomeningeal lesions that do not meet the measurement requirements …" | These define how lesions are measured; they exclude no one. |
| NCT04292119 | "Patients with untreated, controlled asymptomatic CNS lesions are permitted to enroll … treatment of CNS lesions is required for enrollment." | Allows untreated brain lesions; requires treatment only after progression on lorlatinib. |
