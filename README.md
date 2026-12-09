# trial-eligibility-lens

**LeftOut: see who clinical trials shut out, and whether you are one of them.**
Built for the AWS Amplify Your Ideas hackathon.

LeftOut reads the eligibility criteria of registered clinical trials, detects
which common groups each trial excludes (older adults, people with kidney or
liver disease, HIV, a past cancer, brain metastases and more), and shows how
often each exclusion happens. A checker then tells a person which trials no
checked rule excludes them from.

> Status: early build. The data pipeline below works; the web app (AWS Amplify)
> is not built yet. Numbers are **not yet validated** against hand labels.

## Data pipeline (`pipeline/`)

Plain Python 3.11+, standard library only (pytest for tests).

```bash
cd pipeline
python run.py --condition "lung cancer" --slug lung-cancer   # fetch + classify + summarize
python -m pytest -q tests                                     # classifier tests
python make_validation_sample.py --slug lung-cancer --n 30    # sample for hand-labelling
python score_validation.py --slug lung-cancer                 # precision / recall after labelling
```

**Scope:** interventional drug or biologic trials, phase 2 or 3, start date
2015 or later, from the public ClinicalTrials.gov API v2.

**Outputs (`data/`):**

| Path | Contents |
|---|---|
| `raw/{slug}.json.gz` | Raw API records (not committed) |
| `trials/{slug}.json` | One record per trial: each category's result, whether it is conditional, kidney and liver thresholds defined or vague, and the matched criterion text |
| `summary/{slug}.json` | Share of trials with each exclusion, with Wilson 95% intervals, by phase, sponsor type, start period and recruiting status |
| `validation/` | Hand-labelling sample and accuracy results |

**Categories:** upper age limit, kidney function, liver function, HIV,
hepatitis B or C, prior or concurrent cancer, brain metastases, performance
status (ECOG 0–1 only), body weight or BMI, psychiatric history, substance
use, pregnancy or breastfeeding, language.

**How it works:** criteria are split into inclusion and exclusion items.
A category counts when it appears in an exclusion item, or in an inclusion item
that restricts entry (for example "creatinine clearance ≥ 60 mL/min" or
"ECOG 0–1"). Allowances ("patients with treated brain metastases are
eligible") do not count; exclusions with exceptions ("unless", "except") are
flagged as conditional. Kidney and liver rules are marked vague when no
objective threshold is given anywhere in the criteria.

**Known limitations:** registry criteria are usually shorter than the full
protocol; rules are pattern-based and miss unusual phrasings; broad
"investigator judgement" clauses can trigger the psychiatric category.
Accuracy will be reported per category after hand-labelling.

## Licence

Apache 2.0
