# Type 2 diabetes validation sample

## Sample

- Files: `type-2-diabetes_tolabel.csv` (labelled), `type-2-diabetes_pred.csv`
- 30 trials, drawn at random with seed 2032 from the trials with readable
  criteria in `data/trials/type-2-diabetes.json`:

      make_validation_sample.py --slug type-2-diabetes --n 30 --seed 2032 \
        --name type-2-diabetes --split

- The classifier's predictions were committed in aae93ce, before labelling
  began.

## Labelling

- Labels were drafted in a fresh incognito Claude chat that saw only
  `type-2-diabetes_tolabel.csv` and `LABEL_CHANGES.md`. Its notes on
  judgement calls are in `type-2-diabetes_draft_notes.csv`.
- The author reviewed the unsure judgement calls with that chat.
- Rules decided during that review, before scoring, are listed in
  `LABEL_CHANGES.md` under "Type 2 diabetes labelling rules". They set 13
  cells that had been left blank in the first draft and changed no other
  label; the 13 cells are listed there.
- The author's separate Claude planning chat advised only on general rules,
  without trial IDs or labels, and did not see this sample's predictions.

## Trials that are not type 2 diabetes trials

Several trials in the sample are not type 2 diabetes trials (type 1
diabetes, heart failure, kidney disease). The ClinicalTrials.gov search
returns them, and they are labelled on what is written. The drafter's
trial-level notes (rows with `column` = `all` in
`type-2-diabetes_draft_notes.csv`) list them.

## Scoring

From `pipeline/`:

    python score_validation.py --slug type-2-diabetes \
      --labels ../data/validation/type-2-diabetes_tolabel.csv \
      --pred ../data/validation/type-2-diabetes_pred.csv
