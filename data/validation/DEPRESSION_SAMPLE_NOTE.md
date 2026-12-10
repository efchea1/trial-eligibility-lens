# Depression validation sample

## Sample

- Files: `depression_tolabel.csv` (labelled), `depression_pred.csv`
- 30 trials, drawn at random with seed 2033 from the trials with readable
  criteria in `data/trials/depression.json`:

      make_validation_sample.py --slug depression --n 30 --seed 2033 \
        --name depression --split

- The classifier's predictions were committed in 71f74a7, before labelling
  began.

## Labelling

- Labels were drafted in a fresh incognito Claude chat that saw only
  `depression_tolabel.csv` and `LABEL_CHANGES.md`. Its notes on judgement
  calls are in `depression_draft_notes.csv`.
- The author reviewed the unsure judgement calls with that chat.
- Rules decided during that review, before scoring, are listed in
  `LABEL_CHANGES.md` under "Depression labelling rules". They set 4 cells
  that had been left blank in the first draft and changed no other label;
  the 4 cells are listed there.
- The author's separate Claude planning chat advised only on general rules,
  without trial IDs or labels, and did not see this sample's predictions.

## Trials that are not major depressive disorder trials

Two trials in the sample study bipolar depression (they require bipolar I
or II disorder) rather than major depressive disorder. The ClinicalTrials.gov search returns them, and
they are labelled on what is written. Whether they belong in a depression
sample is an open item in `LABEL_CHANGES.md`. The drafter's trial-level
notes (rows with `column` = `all` in `depression_draft_notes.csv`) list
them, along with other trial-level points such as repeated criteria,
incomplete text and an extension study.

## Scoring

From `pipeline/`:

    python score_validation.py --slug depression \
      --labels ../data/validation/depression_tolabel.csv \
      --pred ../data/validation/depression_pred.csv
