# Heart failure validation sample

## Sample

- Files: `heart-failure_tolabel.csv` (labelled), `heart-failure_pred.csv`
- 30 trials, drawn at random with seed 2034 from the trials with readable
  criteria in `data/trials/heart-failure.json`:

      make_validation_sample.py --slug heart-failure --n 30 --seed 2034 \
        --name heart-failure --split

- The classifier's predictions were committed in 3b09038, before labelling
  began.

## Labelling

- Labels were drafted in a fresh incognito Claude chat that saw only
  `heart-failure_tolabel.csv` and `LABEL_CHANGES.md`. Its notes on judgement
  calls are in `heart-failure_draft_notes.csv`.
- The author reviewed the unsure judgement calls with that chat.
- Rules decided during that review, before scoring, are listed in
  `LABEL_CHANGES.md` under "Heart failure labelling rules", together with
  the cells they changed or set.
- The author's separate Claude planning chat did not see this sample's
  predictions. During the review, the author shared some of the drafter's
  questions with it, including criteria text and draft labels (with trial
  IDs removed); it advised on the general rules, and the decisions were
  applied in the incognito chat.

## Trials that are not heart failure trials

Three trials in the sample are not heart failure trials and four are
borderline. The ClinicalTrials.gov search returns them; all are kept and
labelled on what is written. The drafter's trial-level notes (rows with
`column` = `all` in `heart-failure_draft_notes.csv`) list them.

## Scoring

From `pipeline/`:

    python score_validation.py --slug heart-failure \
      --labels ../data/validation/heart-failure_tolabel.csv \
      --pred ../data/validation/heart-failure_pred.csv
