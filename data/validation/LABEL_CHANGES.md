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

## Alzheimer's labelling rules (decided during review, before scoring)

Settled 2026-12-09 while reviewing judgement calls on `alzheimers-final_tolabel.csv`.
Labels were drafted by Claude and reviewed by the author. Every decision used only
the rules and the criteria text; no classifier output was seen or considered.

### General principles
- The group must be named, or the limit actually stated. Vague wording = 0.
- Conditional exclusions count ("X unless controlled" = 1).
- Inclusion rules that keep people out count (= 1).

### Rules added
- **Upper age:** means a stated maximum age only (the max_age field or an explicit
  upper age in the criteria). Limits relative to something else, such as predicted
  age of onset, = 0.
- **Brain metastases:** "space-occupying lesion", "mass", "neoplasm" or "brain tumor"
  with no metastases or cancer spread named = 0.
- **Weight:** "morbid obesity" = 1 (it is a defined BMI threshold).
- **HIV / hepatitis:** a broad category that would include them but doesn't name them
  ("immunocompromised state", "immunodeficiency", "active infection") = 0. "AIDS" names
  HIV disease (= 1); "active hepatitis" names hepatitis (= 1).
- **Liver:** a hepatitis exclusion alone does not set liver = 1; it is scored only in
  the hepatitis column.
- **Prior cancer:** excluding a therapy ("cytotoxic therapy") without naming cancer = 0.
- **Substance:** a required clean drug or alcohol screen = 1 (same logic as a required
  negative pregnancy test).
- **Language:** 1 if a criterion requires ability in a particular language, named or
  not ("approved language", "the language of the assessments"); 0 for general
  understanding or communication.
- **Required caregiver or study partner:** a requirement on them counts as excluding
  the patient, because the patient cannot enrol without them. Note that it applies to
  the caregiver.
- **Psychiatric:** excluding suicidal ideation or behaviour (e.g. C-SSRS) = 1. A named
  psychiatric illness or disorder = 1 even when the sentence is framed around
  compliance; only a "psychological/familial/social condition" = 0.

### Cells changed from the first draft (5)

| NCT ID | Column | Change | Rule |
|---|---|---|---|
| NCT02884492 | human_weight | 0 → 1 | Morbid obesity = 1 |
| NCT05552157 | human_weight | 0 → 1 | Morbid obesity = 1 |
| NCT02831283 | human_weight | 0 → 1 | Morbid obesity = 1 |
| NCT05552157 | human_age_upper | 1 → 0 | Upper age = stated maximum age only |
| NCT06519357 | human_language | 0 → 1 | Required caregiver requirement counts |

All other rules confirmed the draft labels without changing a cell.

### Open items
- NCT04840992 is a COVID-19 vaccine trial, not an Alzheimer's trial.
- NCT03503331, NCT02434666, NCT02406027 and NCT04314934 refer to another study's
  criteria that are not in the text; they are labelled only on what is written.

## Type 2 diabetes labelling rules (decided during review, before scoring)

Settled 2026-12-09 while reviewing unsure cases on `type-2-diabetes_tolabel.csv`.
Labels were drafted by Claude and reviewed by the author. Every decision used only
the rules and the criteria text; no classifier output was seen or considered.

### Rules added
1. **Upper age:** a max_age of 99 or above = 0. It bars nobody; it is a placeholder for no limit.
2. **Kidney:** a named kidney treatment (dialysis, kidney transplant) = 1.
3. **Liver:** a named non-viral liver disease (cirrhosis, liver failure) = 1. Viral hepatitis stays in the hepatitis column only.
4. **Condition required at inclusion:** a trial that requires the condition (e.g. CKD or proteinuria) = 0 for that column. It enrols that group rather than excluding it.
5. **Substance:** smoking, tobacco and caffeine restrictions = 0. The column means alcohol or drug misuse.
6. **Prior cancer:** "active malignancy" or "active/untreated cancer" = 1. The column covers prior or concurrent cancer.
7. **Pregnancy:** a contraception requirement that doesn't exclude pregnancy = 0.
8. **Psychiatric:** "disordered eating behaviour" = 1, because eating disorders are psychiatric conditions and conditional exclusions count. Drug exclusions such as antidepressants = 0.
9. **Liver (biliary):** bile-duct disease (e.g. "biliary duct obstruction") is not liver disease = 0, because the group must be named. This confirmed the draft label for NCT04632862 and changed no cell.

### Cells set by these rules (13)

| NCT ID | Column | Label | Rule |
|---|---|---|---|
| NCT02681094 | human_age_upper | 0 | 1 |
| NCT02735837 | human_kidney | 1 | 2 |
| NCT06051565 | human_liver | 1 | 3 |
| NCT06051565 | human_kidney | 0 | 4 |
| NCT04531163 | human_kidney | 0 | 4 |
| NCT02735837 | human_substance | 0 | 5 |
| NCT03449251 | human_substance | 0 | 5 |
| NCT02274740 | human_substance | 0 | 5 |
| NCT04531163 | human_substance | 0 | 5 |
| NCT03449251 | human_prior_cancer | 1 | 6 |
| NCT04450407 | human_prior_cancer | 1 | 6 |
| NCT02681094 | human_pregnancy | 0 | 7 |
| NCT05368402 | human_psychiatric | 1 | 8 |

These cells were blank in the first draft and were filled by the rules. No cell
that already had a label changed.

## Depression labelling rules (decided during review, before scoring)

Settled 2026-12-10 while reviewing unsure cases on `depression_tolabel.csv`.
Labels were drafted by Claude and reviewed by the author. Every decision used only
the rules and the criteria text; no classifier output was seen or considered.

### Rules added
1. **Psychiatric (depression trials):** the depression itself (diagnosis, severity,
   scores, duration, treatment history such as ECT) is not a psychiatric exclusion.
   Count 1 only for a separate psychiatric condition or for suicidality as defined in
   the Alzheimer's rules.
2. **Substance use disorder vs psychiatric:** a substance use disorder alone sets
   human_substance = 1 and human_psychiatric = 0; they are separate groups, with no
   double counting. If a sentence names both a psychiatric condition and substance
   use, both are 1.
3. **Psychiatric (dementia):** dementia and other cognitive impairment are
   neurocognitive, not psychiatric = 0.
4. **Control-only criteria:** a criterion that applies only to healthy control
   subjects does not exclude patients = 0. This is distinct from donor-only
   exclusions and the caregiver rule, which both decide whether the patient can
   enrol.
5. **Weight:** any lower or upper weight or BMI limit = 1, because it shuts some
   people out by weight. T2D rule 4 (condition required at inclusion = 0) covers
   required diseases or conditions, not weight cut-offs.
   **Applies from the depression sample onwards.** Earlier samples were labelled
   before this rule and were not re-checked against it, so their committed scores
   stand.
6. **Prior cancer:** needs cancer, malignancy or neoplastic disease named, or
   something clearly malignant. An unqualified "tumor" (e.g. "tumor of the central
   nervous system") may be benign = 0. Matches the Alzheimer's
   "space-occupying lesion" rule.

### Cells set by these rules (4)

| NCT ID | Column | Label | Rule |
|---|---|---|---|
| NCT07845604 | human_psychiatric | 0 | 2 |
| NCT03430869 | human_psychiatric | 0 | 2, 3, 4 |
| NCT04466345 | human_weight | 1 | 5 |
| NCT03726658 | human_prior_cancer | 0 | 6 |

These cells were blank in the first draft and were filled by the rules. No cell
that already had a label changed. Rule 1 was applied throughout the first draft
(e.g. NCT07458022 human_psychiatric = 0). Rules 2 and 3 confirmed existing labels:
NCT03265808 and NCT07523048 name a psychiatric condition and substance use in one
sentence (both columns 1), and NCT07963748 keeps psychiatric = 1 from bipolar and
psychotic disorder, not from dementia.

### Open items
- NCT02600507 and NCT03692910 are bipolar depression trials (bipolar disorder
  required). Decide whether they belong in a depression sample.
- NCT03487198 human_pregnancy = 1 reads "breast-feeding or lactating and who have a
  positive pregnancy test" as "or".
- NCT03380442 is also named in Known limitations; check whether it appeared in an
  earlier labelled sample.
- NCT05061719 is an extension study whose lead-in criteria are not in the text;
  labelled only on what is written.
- Not yet settled, no cell depends on it: whether intellectual disability, autism
  and other neurodevelopmental disorders count as psychiatric, and whether "MDD with
  psychotic features" counts as psychosis. Every trial that names these also
  excludes another named psychiatric disorder.
