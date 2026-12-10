# Alzheimer's validation sample

Two draws were discarded before any labelling began. After each draw, the
Claude Code interface's changed-files view showed the prediction file, and
that output was shared with the label drafter, so labels made on either
draw would not be blind. Their tolabel files are kept in the repo only as a
record. Do not label or score them.

## Discarded draws

1. Seed 2029, predictions committed in d3ad243
   - Files: `alzheimers_tolabel.csv`, `alzheimers_pred.csv`
   - `make_validation_sample.py --slug alzheimers --n 30 --seed 2029 --name alzheimers --split`
2. Seed 2030, predictions committed in d9715d8
   - Files: `alzheimers-redraw_tolabel.csv`, `alzheimers-redraw_pred.csv`
   - `make_validation_sample.py --slug alzheimers --n 30 --seed 2030 --exclude ../data/validation/alzheimers_tolabel.csv --name alzheimers-redraw --split`

## The sample in use: alzheimers-final (seed 2031)

- Files: `alzheimers-final_tolabel.csv` (to label), `alzheimers-final_pred.csv`
- Drawn with:

      make_validation_sample.py --slug alzheimers --n 30 --seed 2031 \
        --exclude ../data/validation/alzheimers_tolabel.csv \
        --exclude ../data/validation/alzheimers-redraw_tolabel.csv \
        --name alzheimers-final --split

- Both earlier draws' 60 trials were excluded, so it shares no trials with
  them.
- Its predictions were not shared with the label drafter.

### Labelling

- Labels were drafted in a fresh incognito Claude chat that saw only
  `alzheimers-final_tolabel.csv` and `LABEL_CHANGES.md`. Its notes on
  judgement calls are in `alzheimers-final_draft_notes.csv`.
- The author reviewed all the unsure judgement calls with that chat.
- Rules decided during that review, before scoring, are listed in
  `LABEL_CHANGES.md` under "Alzheimer's labelling rules"; they changed 5
  cells, listed there.
- The author's separate Claude planning chat (not this Claude Code session)
  had seen prediction files, because Claude Code's changed-files view
  displayed them and that output was pasted into it; it advised only on
  general rules, without trial IDs or labels.

To score it, from `pipeline/`:

    python score_validation.py --slug alzheimers-final \
      --labels ../data/validation/alzheimers-final_tolabel.csv \
      --pred ../data/validation/alzheimers-final_pred.csv
