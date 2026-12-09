# LeftOut

**Live app: https://leftout.amplify.app/**

**See who clinical trials shut out, and whether you are one of them.**

Repository: `trial-eligibility-lens` · Built for the AWS Amplify Your Ideas hackathon · Apache 2.0

> **Status (December 9, 2026):** the data pipeline works and has been run on
> lung cancer, heart failure, type 2 diabetes, Alzheimer's disease and
> depression trials. The web app is live on AWS Amplify Hosting at the link
> above. For each condition it shows the share of trials that exclude each
> group; each group opens to show breakdowns by phase, sponsor, start date
> and recruiting status, and example sentences. All numbers are
> **preliminary**. The lung cancer classifier has been checked against 60
> hand-labelled trials in two samples (section 6), and the app's "How
> accurate is this?" panel shows the scores; the other four conditions have
> not been validated. A weekly data refresh with safety checks is built, but
> **scheduled refreshes are switched off until judging ends (February 12,
> 2027)**, so the live figures match this submission; section 5 will be
> updated to the latest figures at submission. Weekly refreshes resume after
> judging.

---

## 1. The problem

Clinical trials decide who gets early access to new treatments, and their
results decide how drugs are used for everyone afterwards. But trial
eligibility rules routinely exclude older adults, people with kidney or liver
disease, people living with HIV and people who have had cancer before, often
because rules are copied from one trial to the next rather than for safety.
The patients most likely to take a drug after approval are often the ones
least likely to have been studied.

The evidence:

- **69%** of 268 randomized phase 3 trials in prostate, breast, lung and
  colorectal cancer had a kidney-related exclusion, and **63%** of those gave
  no objective threshold (Delaye et al., *Cancer Medicine* 2023;12:3172).
- **74%** of 1,194 cardiovascular drug trials (2000–2021) excluded people with
  chronic kidney disease, rising from 66% to 79%, and **72%** excluded more of
  them than safety required (Colombijn et al., *JAMA Netw Open* 2024;7:e240427).
- **84%** of 297 cancer protocols submitted to FDA in 2015 excluded people
  with known HIV (Jin et al., *J Clin Oncol* 2017;35:3745).
- FDA's current guidance (*Enhancing Participation in Clinical Trials*,
  December 2025) says some eligibility criteria have become templates that
  exclude older adults, people with prior cancers or HIV, and others without
  strong justification. ASCO and Friends of Cancer Research made the same case
  for oncology in 2017 (Kim et al., *J Clin Oncol* 2017;35:3737).

In 2018, a lung cancer specialist described a healthy, active retiree with
newly diagnosed lung cancer who was turned away from every trial his cancer
centre had, because of an early prostate cancer treated four years earlier
(Dr. David Gerber, commentary in *STAT*, 2018). LeftOut asks whether that is
still happening, and for whom.

The data to answer that is public, but it is buried in free text across
thousands of registry records. Nobody can see the pattern without reading
them all.

## 2. What I built

1. **Fetcher** (`pipeline/leftout/fetch.py`): pulls trial records from the
   public ClinicalTrials.gov API v2. Scope: interventional drug or biologic
   trials, phase 2 or 3, start date 2015 or later.
2. **Criteria parser** (`pipeline/leftout/criteria.py`): splits each trial's
   eligibility text into inclusion and exclusion items.
3. **Exclusion classifier** (`pipeline/leftout/classify.py`): rule-based
   detection of 13 categories (upper age limit, kidney function, liver
   function, HIV, hepatitis B or C, prior cancer, brain metastases,
   performance status, body weight, psychiatric history, substance use,
   pregnancy, language). It handles inclusion rules that act as exclusions
   ("creatinine clearance ≥ 60 mL/min", "ECOG 0–1"), allowances ("treated
   brain metastases are eligible"), exceptions ("unless", "except"), and marks
   kidney and liver rules as **defined** (a numeric threshold) or **vague**
   (the organ is named but no threshold is given, such as "adequate renal
   function"). A generic "adequate organ function" that names no organ is not
   counted as a kidney or liver exclusion. Every result keeps the exact
   criterion text as evidence. Covered by unit tests (67 across the
   pipeline, including the refresh check).
4. **Summaries** (`pipeline/leftout/summarize.py`): share of trials with each
   exclusion, with Wilson 95% confidence intervals, by phase, sponsor type,
   start period and recruiting status.
5. **Validation tools** (`make_validation_sample.py`,
   `score_validation.py`): draw a random sample for blind hand-labelling,
   then report precision, recall and F1 per category.
6. **Web app** (`app/`): a static React + Vite site on AWS Amplify Gen 3
   Hosting. It shows, for each condition, the share of trials excluding each
   group with its 95% CI, read from the summary files in `app/public/data/`.
   Each group opens to show its breakdowns by phase, sponsor, start date and
   recruiting status, and 5 example sentences chosen at random
   (`app/public/data/examples/`, made by `make_app_examples.py`). Lung cancer
   has a "How accurate is this?" panel with the v2 validation scores
   (section 6). Extra files load only when opened. **The examples are not
   refreshed yet:** they come from the December 8, 2026 data and are
   generated by hand; they will join the weekly refresh after judging.
   Without JavaScript (link previews, crawlers, AI tools), the page shows a
   plain-HTML summary of each condition's top three groups, notes and
   caveats, written into `index.html` from the data at build time; a check
   after every build (`app/scripts/check-static-summary.mjs`) fails the build,
   and so any refresh or deploy, if that summary is missing or out of step.
   Planned: a trend view, a full trial-by-trial drill-down, and a private
   in-browser checker ("could I join?").
7. **Weekly data refresh** (`.github/workflows/refresh.yml`): a GitHub
   Actions job, Mondays 06:17 UTC. It fetches fresh records, re-runs the
   classifier and summaries, and runs `pipeline/check_refresh.py`, which
   blocks publishing if a summary is malformed or impossible, trial counts
   drop by more than 10%, any figure moves by more than 5 points, the unit
   tests fail or the app build fails. On a pass it commits the new summaries
   to `main`, and Amplify's git deploy publishes them. On a block the
   published data stays live, the reason is logged in
   `data/REFRESH_LOG.md`, an issue is opened and the run fails. Amplify Gen 3
   has no scheduled functions, so the schedule runs in GitHub; it needs no
   AWS credentials. A manual run can allow a large change, with a recorded
   reason, for an intended classifier change. Scheduled runs are skipped
   while the repository variable `REFRESH_ENABLED` is `false`, and always
   from January 14 to February 13, 2027 (UTC) as a backstop for judging.

**How it was built:** I chose the problem, designed the exclusion taxonomy
from the FDA and ASCO guidance, set the validation approach and reviewed the
results. The Amplify Gen 3 app was set up and deployed with Claude Code using
the AWS Agent Toolkit's aws-amplify skill (December 8–9, 2026): the skill
guided creating the app in us-east-2, connecting this GitHub repo with `app/`
as the root directory, and checking deployments and build logs. It also
shaped the refresh design: Amplify Gen 3 has no scheduled functions, so the
weekly refresh runs on GitHub Actions and redeploys through a git push. The
application code was written with Claude (Anthropic): the pipeline and
classifier, and the React front end in Claude Code. Timeline:
[`docs/agent-toolkit-usage.md`](docs/agent-toolkit-usage.md).

### Run it

```bash
cd pipeline
python run.py --condition "lung cancer" --slug lung-cancer
python run.py --condition "lung cancer" --slug lung-cancer --use-cache   # reuse data/raw; stops if missing
python -m pytest -q tests
python make_validation_sample.py --slug lung-cancer --n 30
python score_validation.py --slug lung-cancer
python score_validation.py --slug lung-cancer-v2 --labels ../data/validation/lung-cancer-v2_tolabel.csv \
  --pred ../data/validation/lung-cancer-v2_pred.csv   # labels and predictions in separate files
python check_refresh.py --help   # the refresh safety check
python make_app_examples.py --data-date 2026-12-08   # example sentences for the app (by hand, not refreshed)
```

Python 3.11+, standard library only (pytest for the tests).

## 3. Screenshots

*To be added once the app is live.*

| Image | What to notice |
|---|---|
| `docs/img/exclusion-map.png` | *(placeholder)* How often each group is excluded from lung cancer trials |
| `docs/img/drill-down.png` | *(placeholder)* The exact criterion text behind one trial's classification |
| `docs/img/checker.png` | *(placeholder)* The checker run on a labelled example profile |
| `docs/img/architecture.png` | *(placeholder)* The architecture: the static site on Amplify Gen 3 Hosting, deployed from `main`, and the weekly GitHub Actions refresh |

## 4. What broke, and the fix

| Problem | How it showed up | Fix |
|---|---|---|
| **"EGFR" read as "eGFR."** EGFR is a lung cancer gene; eGFR is a kidney test. A case-insensitive pattern treated them as the same. | Spot-checking kidney matches turned up criteria about EGFR mutations. The kidney exclusion rate was inflated to 82%. | Made kidney test abbreviations case-sensitive. The rate fell to 67%. Added a test so it cannot come back. (It is now 53.6%, after the validation changes in section 6.) |
| **The fix broke something else.** Making abbreviations case-sensitive also made "Creatinine clearance" (capital C) stop matching. | An existing unit test failed immediately. | Kept only the abbreviations case-sensitive; full phrases stay case-insensitive. |
| **Prior-cancer rules missed many phrasings**, such as "other previous/current malignancy", "secondary malignancy" and "malignant diseases other than NSCLC". | Listing exclusion lines that mention malignancy in trials the classifier had not flagged. | Widened the patterns and added tests for each phrasing. The rate rose from 51% to 65%. |
| **Wider patterns created false positives**, such as "prior cancer therapy" or "other investigational agents for the treatment of cancer". | Anticipated while widening the patterns, then checked with negative tests. | Blocked matches followed by words like therapy, treatment or agent, and stopped the pattern from spanning words like "for" and "of". |
| **"Asymptomatic" matched "symptomatic."** A rule that *allowed* asymptomatic brain metastases was counted as an exclusion. | Reading a sample of brain-metastases matches. | Added word boundaries so allowances are recognised. |
| **"ECOG 0, 1, or 2" read as "0 or 1."** The comma before "or" was not handled, which would have overstated restrictive performance-status rules. | Spotted while reviewing the parser, before the first full run. | Fixed the list parser and added a test. |
| **"Creatinine ≤ 1.5 ULN" marked vague** because it lacked an "×". | Reading vague kidney matches. | Accepted thresholds with or without "×", and "UNL" as a variant. |
| **The pipeline crashed on Windows when saving results.** Output files were written in the system's default cp1252 encoding, which cannot store characters such as "≥" from trial criteria. | Running heart failure on Windows stopped with a `UnicodeEncodeError` while saving its results, leaving an empty trials file. | Wrote output files as UTF-8 (`encoding="utf-8"` in `run.py`). Rerunning without any special settings produced identical files. |

Still open: broad "investigator judgement" clauses can trigger the
psychiatric category, and registry criteria are shorter than full protocols,
so some exclusions are missed and vagueness may be overstated. Both will be
measured in the hand-labelled validation.

## 5. What I found (preliminary, as of 2026-12-09)

> **Every figure in this section is preliminary.** Only lung cancer has been
> checked against hand labels, on a small sample (section 6); the other four
> conditions have not. Do not cite these numbers yet.
>
> These figures are a snapshot from the December 9, 2026 refresh (identical
> to the December 8 pull), and will be updated to the latest figures at
> submission. Scheduled refreshes are switched off until
> judging ends (February 12, 2027), so the live app shows the same figures as
> this section; `data/REFRESH_LOG.md` records every refresh.

Scope for all five conditions: interventional drug or biologic trials, phase
2 or 3, with readable eligibility sections and a start date of January 2015
or later, as recorded when the data was last refreshed from
ClinicalTrials.gov on December 9, 2026. 61 of the 6,400 analysed trials
(about 1%) have start dates after December 9, 2026, so those dates are
planned. Trials of every status are counted, including 273 withdrawn trials
(4.3%) that never enrolled anyone, as well as terminated, suspended and
unknown-status trials. The start-date and status counts were computed from
the December 8 pull, which had the same trial counts.

The table lists the three groups each condition's trials exclude most often.
Full tables for every condition are on the [live app](https://leftout.amplify.app/)
and in `data/summary/`. Oncology-only groups (brain metastases, performance
status) are not counted for the non-cancer conditions.

| Condition (trials analysed) | Excluded group | Share of trials | 95% CI | Trials excluding |
|---|---|---|---|---|
| **Lung cancer** (3,802 of 3,926 fetched) | Pregnancy or breastfeeding | 74.2% | 72.8–75.6 | 2,822 |
| | Prior or concurrent cancer | 65.3% | 63.8–66.8 | 2,483 |
| | Performance status (ECOG 0–1 only) | 64.8% | 63.3–66.3 | 2,464 |
| **Heart failure** (565 of 577) | Kidney function | 74.2% | 70.4–77.6 | 419 |
| | Pregnancy or breastfeeding | 61.2% | 57.2–65.2 | 346 |
| | Liver function | 46.0% | 41.9–50.1 | 260 |
| **Type 2 diabetes** (1,036 of 1,071) | Body weight or BMI | 63.7% | 60.7–66.6 | 660 |
| | Kidney function | 61.9% | 58.9–64.8 | 641 |
| | Pregnancy or breastfeeding | 59.5% | 56.4–62.4 | 616 |
| **Alzheimer's disease** (543 of 553) | Upper age limit | 72.0% | 68.1–75.6 | 391 |
| | Psychiatric history ² | 69.4% | 65.4–73.2 | 377 |
| | Kidney function ³ | 44.4% | 40.3–48.6 | 241 |
| **Depression** (454 of 466) ¹ | Upper age limit | 88.3% | 85.0–91.0 | 401 |
| | Pregnancy or breastfeeding | 70.9% | 66.6–74.9 | 322 |
| | Substance use | 59.0% | 54.4–63.5 | 268 |

Caveats:

1. **Psychiatric history is hidden for depression.** In depression trials,
   psychiatric rules mix two things the classifier cannot yet tell apart:
   rules that define who the trial is for, and rules that exclude people with
   other conditions such as bipolar disorder or psychosis. It is left out of
   the ranking above and of the app.
2. **The Alzheimer's psychiatric figure (69.4%) has the same problem and is
   under review.** The classifier cannot yet tell apart psychiatric rules that
   relate to the disease being studied from rules that exclude people with a
   separate psychiatric condition.
3. **Alzheimer's third place is effectively a tie.** Kidney function (44.4%)
   and substance use (44.0%, 239 trials) differ by two trials, and their 95%
   intervals almost completely overlap.

For lung cancer, about a fifth of kidney and liver exclusions name the organ
but give no objective threshold, and about half of prior-cancer exclusions
allow some exceptions (usually for skin cancer or cancers treated long ago).

## 6. Validation

The lung cancer classifier has been checked against two hand-labelled samples
of 30 trials each. The second sample (v2) is the main result: it was drawn
after the classifier fixes and was not used to change the classifier. The
first sample (v1) is kept below as the earlier result.

### Main result: second sample (v2), not used for tuning

**Sample:** 30 lung cancer trials
(`data/validation/lung-cancer-v2_tolabel.csv`), a simple random sample
without stratification from the 3,802 trials with readable inclusion and
exclusion sections, leaving out the 30 v1 trials (3,772 eligible). To
reproduce it, from `pipeline/`:

```bash
python make_validation_sample.py --slug lung-cancer --seed 2027 \
  --exclude ../data/validation/lung-cancer_labelled.csv --name lung-cancer-v2 --split
```

**How it was labelled:**

- The classifier's answers (`data/validation/lung-cancer-v2_pred.csv`) were
  committed before labelling began, in a separate file. The file given for
  labelling had no prediction columns.
- The classifier was not changed between the Dec 8 fixes and scoring.
- Labels were drafted by Claude. The judgement calls were listed in
  [`data/validation/lung-cancer-v2_draft_notes.csv`](data/validation/lung-cancer-v2_draft_notes.csv),
  and the author checked each one with AI assistance. No labels changed in
  that review.
- The labelling rules are the same as for v1
  ([`LABEL_CHANGES.md`](data/validation/LABEL_CHANGES.md)).

Scored with `score_validation.py --labels ... --pred ...`, which joins the two
files on `nct_id`. Results: `data/validation/lung-cancer-v2_results.json`.
"Positive trials" is the number of trials the labels mark as excluding the
group.

| Category | Positive trials | Precision | 95% range | Recall | 95% range |
|---|---|---|---|---|---|
| Upper age limit | 11 | 1.00 | 0.74–1.00 | 1.00 | 0.74–1.00 |
| Kidney function | 15 | 1.00 | 0.80–1.00 | 1.00 | 0.80–1.00 |
| Liver function | 14 | 1.00 | 0.78–1.00 | 1.00 | 0.78–1.00 |
| HIV | 15 | 1.00 | 0.80–1.00 | 1.00 | 0.80–1.00 |
| Hepatitis B or C | 16 | 1.00 | 0.80–1.00 | 0.94 | 0.72–0.99 |
| Prior or concurrent cancer | 19 | 1.00 | 0.82–1.00 | 0.95 | 0.75–0.99 |
| Brain metastases | 19 | 0.94 | 0.73–0.99 | 0.84 | 0.62–0.94 |
| Performance status (ECOG 0–1 only) | 19 | 1.00 | 0.82–1.00 | 0.95 | 0.75–0.99 |
| Body weight or BMI | 2 | 1.00 | 0.34–1.00 | 1.00 | 0.34–1.00 |
| Psychiatric history | 11 | 1.00 | 0.72–1.00 | 0.91 | 0.62–0.98 |
| Substance use | 5 | 1.00 | 0.44–1.00 | 0.60 | 0.23–0.88 |
| Pregnancy or breastfeeding | 17 | 1.00 | 0.82–1.00 | 1.00 | 0.82–1.00 |
| Language | 0 | – | – | – | – |

**What it shows:**

- **Kidney and liver made no errors on v2.** Before the fixes, the v1 sample
  had kidney and liver precision of 0.77 and 0.73. With 14–15 positives, the
  lower ends of the ranges are still about 0.8.
- **Brain metastases has some false flags left and misses more.** Precision
  is 0.94 on v2, against 0.80 on v1 before the fixes; recall is 0.84 on
  both. The 95% ranges overlap (0.73–0.99 and 0.58–0.92), so 30 trials
  cannot show a real change.
- **Substance use misses 2 of 5.** With so few positives the range is wide
  (0.23–0.88).
- **The classifier mostly errs by missing exclusions, not by inventing
  them.** Of 390 labels, 10 disagree: 9 misses and 1 false flag. So for lung
  cancer, section 5's percentages for these categories are more likely
  slightly too low than too high.
- **Language had no positive trials** in either sample, so its accuracy is
  unmeasured. Body weight has 3 positives across both samples, so its
  accuracy is also barely measured.

**v2 disagreements**, with the criteria sentence (kept as known limitations;
the classifier was not changed for them):

| Trial | Category | Error | Criteria sentence |
|---|---|---|---|
| NCT02504346 | Brain metastases | Missed | "Spinal cord compression or brain metastases unless asymptomatic and on stable steroid dosage for at least 2 weeks prior to start of study treatment." |
| NCT04893785 | Brain metastases | Missed | "Known brain metastases or cranial epidural disease unless adequately treated with radiotherapy and/or surgery and stable for at least 3 months before study entry" |
| NCT05703971 | Brain metastases | Missed | "Asymptomatic brain metastases must meet ALL criteria of the following (a-d)", e.g. "Must be off steroids administered because of brain metastases or related symptoms for ≥7 days." |
| NCT04905550 | Brain metastases | False flag | "Patients with neuromeningeal disease but no intracranial metastases confirmed by MRI and/or CSF malignancy." and "Previous radiotherapy for CNS metastases, …" (the trial requires brain metastases) |
| NCT05703971 | Hepatitis B or C | Missed | "Known human immunodeficiency virus (HIV) infection or has active hepatitis infection." |
| NCT07912593 | Prior or concurrent cancer | Missed | "Has history (within ≤2 years before screening) of a solid tumor or hematological malignancy that is histologically distinct from the cancers being studied." |
| NCT07636785 | Performance status | Missed | "Eastern Cooperative Oncology Group (ECOG) Performance Status 0, or 1." |
| NCT03083041 | Psychiatric history | Missed | "Mental diseases and psychotropic substances abuse." |
| NCT03083041 | Substance use | Missed | Same sentence as above. |
| NCT07636785 | Substance use | Missed | "Participants with active alcohol and/or substances abuse, Phosphatidylethanol (Peth) must be <50 ng/mL)." |

### Earlier result: first sample (v1)

**Sample:** 30 lung cancer trials (`data/validation/lung-cancer_labelled.csv`),
a simple random sample without stratification from the 3,802 trials with
readable inclusion and exclusion sections. `make_validation_sample.py`
shuffles that list with Python's `random.Random(2026)` (the script's default
seed) and takes the first 30; rerunning it with the same trials file
reproduces the same 30 trials in the same order. Labels were drafted by
Claude; the author's checks are described under Known limitations. The
labelling rules are in
[`data/validation/LABEL_CHANGES.md`](data/validation/LABEL_CHANGES.md).
Nine performance-status labels were corrected after the classifier's output
had been seen; that file records each one.

**Scores before the classifier fixes**
(`data/validation/lung-cancer_results_pre-fix.json`). These use the corrected
labels and the classifier as it stood before it was changed in response to
this sample.

| Category | Positive trials | Precision | 95% range | Recall | 95% range |
|---|---|---|---|---|---|
| Upper age limit | 11 | 1.00 | 0.74–1.00 | 1.00 | 0.74–1.00 |
| Kidney function | 18 | 0.77 | 0.57–0.90 | 0.94 | 0.74–0.99 |
| Liver function | 17 | 0.73 | 0.52–0.87 | 0.94 | 0.73–0.99 |
| HIV | 19 | 0.95 | 0.76–0.99 | 1.00 | 0.83–1.00 |
| Hepatitis B or C | 21 | 1.00 | 0.83–1.00 | 0.90 | 0.71–0.97 |
| Prior or concurrent cancer | 23 | 0.95 | 0.78–0.99 | 0.91 | 0.73–0.98 |
| Brain metastases | 19 | 0.80 | 0.58–0.92 | 0.84 | 0.62–0.94 |
| Performance status (ECOG 0–1 only) | 17 | 1.00 | 0.81–1.00 | 0.94 | 0.73–0.99 |
| Body weight or BMI | 1 | 1.00 | 0.21–1.00 | 1.00 | 0.21–1.00 |
| Psychiatric history | 9 | 1.00 | 0.70–1.00 | 1.00 | 0.70–1.00 |
| Substance use | 4 | 1.00 | 0.51–1.00 | 1.00 | 0.51–1.00 |
| Pregnancy or breastfeeding | 21 | 1.00 | 0.85–1.00 | 1.00 | 0.85–1.00 |
| Language | 0 | – | – | – | – |

**After the classifier fixes: tuned on the same sample, so optimistic.**
The fixes were written while looking at these 30 trials, so these scores
overstate how well the classifier does on trials it has not seen; v2 above is
the fair estimate. Only the categories that changed are shown.

| Category | Positive trials | Precision | 95% range | Recall | 95% range |
|---|---|---|---|---|---|
| Kidney function | 18 | 1.00 | 0.82–1.00 | 1.00 | 0.82–1.00 |
| Liver function | 17 | 0.89 | 0.69–0.97 | 1.00 | 0.82–1.00 |
| Brain metastases | 19 | 0.83 | 0.63–0.93 | 1.00 | 0.83–1.00 |
| Performance status (ECOG 0–1 only) | 17 | 1.00 | 0.82–1.00 | 1.00 | 0.82–1.00 |

### Known limitations

- Only lung cancer is validated, on 60 trials in two samples of 30. Heart
  failure, type 2 diabetes, Alzheimer's disease and depression are not.
- **Missed exclusions in v2** (table above):
  - Brain-metastasis rules worded as "unless treated/asymptomatic and
    stable", or set out as conditions brain metastases must meet.
  - Hepatitis named without a letter ("active hepatitis infection").
  - A prior-cancer rule worded as "a solid tumor or hematological
    malignancy that is histologically distinct".
  - ECOG written as "0, or 1".
  - "Mental diseases" (psychiatric).
  - "Substances abuse" and "psychotropic substances abuse" (substance use).
- **One brain-metastases false flag in v2:** sentences in a trial that
  requires brain metastases. v1 had the same problem.
- **Remaining v1 false flags after the fixes:** four brain-metastases flags
  (sentences that allow brain metastases, only say how lesions are measured,
  or come from a trial that enrols people with brain metastases) and two
  liver flags (liver tests mentioned inside a hepatitis criterion).
- **The "lung cancer" search also returns trials that are not standard lung
  cancer treatment trials,** so section 5's lung cancer figures include
  some. In v2, 7 of 30 were not:
  - three multi-tumour basket trials (NCT07912593, NCT07636785,
    NCT07629960);
  - two neuroendocrine tumour trials covering lung and gut/pancreas
    (NCT04893785, NCT03901378);
  - an imaging study in EGFR-positive cancers (NCT04235114);
  - a blood-clot treatment trial in people with cancer (NCT02073682).

  In v1, 4 of 30 were not lung cancer trials: mesothelioma (NCT02293005,
  NCT03048474), COVID-19 pneumonia in people with cancer (NCT05758571) and a
  paediatric solid-tumour trial (NCT04284774). That makes 11 of 60 across
  both samples.

  Outside the samples, the search also returns clearly off-topic trials,
  such as traumatic brain injury (NCT04063215) and bile-duct cancer
  (NCT07691515, NCT07962617). Tightening the search is planned after
  judging, since it would change the figures and the v2 check.
- **Body weight is falsely flagged when a kidney formula mentions body
  weight,** such as the Cockcroft-Gault creatinine clearance formula
  (e.g. NCT05989542: "(140 - age[yr]) × body weight (kg) × 1.23 …"). In a
  rough check, 25 of the 195 lung cancer trials flagged for body weight have
  only a creatinine or Cockcroft-Gault formula as evidence.
- The proteinuria pattern for kidney is untested for false flags: every
  trial in either sample that mentions urine protein is labelled kidney = 1.
- Near-identical criteria from the same sponsor repeat across trials, so
  trials are not fully independent and the 95% intervals in section 5 are
  somewhat too narrow.
- Labels in both samples were drafted by Claude, which could share blind
  spots with a classifier built with Claude. For v1, the author reviewed the
  12 judgement-call notes, spot-checked 8 other trials and checked the
  psychiatric column; for v2, the author checked the 27 judgement-call notes
  with AI assistance.

Details, labelling rules and the v1 trial-by-trial list:
[`data/validation/LABEL_CHANGES.md`](data/validation/LABEL_CHANGES.md).
v2 judgement calls:
[`data/validation/lung-cancer-v2_draft_notes.csv`](data/validation/lung-cancer-v2_draft_notes.csv).

## 7. Note on outputs

Figures from runs before the fixes above (kidney 82%, prior cancer 51%) were
never committed and should not be cited. Earlier committed figures for lung
cancer kidney (67.4%) and liver (67.2%) were superseded on December 8, 2026,
when generic "adequate organ function" stopped counting. Cite only the
current `data/summary/` files.

## Sources

- Delaye M, et al. *Cancer Medicine*. 2023;12:3172–3175. doi:10.1002/cam4.5171
- Colombijn JMT, et al. *JAMA Network Open*. 2024;7(3):e240427. doi:10.1001/jamanetworkopen.2024.0427
- Kim ES, et al. *J Clin Oncol*. 2017;35(33):3737–3744
- Jin S, Pazdur R, Sridhara R. *J Clin Oncol*. 2017;35(33):3745–3752. doi:10.1200/JCO.2017.73.4186
- US FDA. *Enhancing Participation in Clinical Trials: Eligibility Criteria, Enrollment Practices, and Trial Designs.* Guidance for Industry, Revision 1, December 2025
- Gerber DE. Clinical trials exclude too many patients. *STAT*, 2018
- ClinicalTrials.gov API v2
