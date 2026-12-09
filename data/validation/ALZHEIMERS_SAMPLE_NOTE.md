# Alzheimer's validation sample

## First draw: discarded

- Files: `alzheimers_tolabel.csv`, `alzheimers_pred.csv`
- Drawn with `make_validation_sample.py --slug alzheimers --n 30 --seed 2029 --name alzheimers --split`
- Predictions committed in d3ad243

This draw was discarded before any labelling began. Its predictions were
displayed in the session and seen by the label drafter, so labels made on it
would not be blind. `alzheimers_tolabel.csv` is kept in the repo only as a
record. Do not label or score it.

## Redraw: the sample in use

- Files: `alzheimers-redraw_tolabel.csv` (to label), `alzheimers-redraw_pred.csv`
- Drawn with `make_validation_sample.py --slug alzheimers --n 30 --seed 2030 --exclude ../data/validation/alzheimers_tolabel.csv --name alzheimers-redraw --split`
- The first draw's 30 trials were excluded, so the two draws share no trials.

Score the redraw once it is labelled. From `pipeline/`:

    python score_validation.py --slug alzheimers-redraw \
      --labels ../data/validation/alzheimers-redraw_tolabel.csv \
      --pred ../data/validation/alzheimers-redraw_pred.csv
