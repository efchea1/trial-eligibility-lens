# LeftOut

**Live app: https://leftout.amplify.app/**

**See who clinical trials shut out.**

Repository: `trial-eligibility-lens` · Built for the AWS Amplify Your Ideas hackathon · Apache 2.0

> **Status (December 10, 2026):** the data pipeline works and has been run on
> lung cancer, heart failure, type 2 diabetes, Alzheimer's disease and
> depression trials. The web app is live on AWS Amplify Hosting at the link
> above. For each condition it shows the share of trials that exclude each
> group; each group opens to show breakdowns by phase, sponsor, start date
> and recruiting status, and example sentences. All numbers are
> **preliminary**. The classifier has been checked against 60 hand-labelled
> lung cancer trials in two samples, and against 30 hand-labelled trials
> each for heart failure, Alzheimer's disease, type 2 diabetes and
> depression in blind samples (section 6); the app's "How accurate is
> this?" panel shows the scores. All five conditions have now been checked,
> on small samples. A weekly data refresh with
> safety checks is built, but **scheduled refreshes are switched off until
> judging ends (February 12, 2027)**, so the live figures match this
> submission; section 5 will be updated to the latest figures at submission.
> Weekly refreshes resume after judging.

---

## 1. The problem

Clinical trials decide who gets early access to new treatments, and their
results decide how drugs are used for everyone afterwards. But trial
eligibility rules routinely exclude older adults, people with kidney or liver
disease, people living with HIV and people who have had cancer before. FDA
itself notes that some eligibility criteria have become "commonly accepted
over time or used as a template across trials", excluding groups such as older
adults and people with cancer or HIV "without strong clinical or
scientific justification"
([FDA guidance, December 2025](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/enhancing-participation-clinical-trials-eligibility-criteria-enrollment-practices-and-trial-designs),
p. 4). The patients most likely to take a drug after approval are often the ones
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
  December 2025) says eligibility criteria should be broadened as safety
  experience with a drug grows, and that "any remaining exclusions should be
  justified" (p. 4). ASCO and Friends of Cancer Research made the same case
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
   trials, phase 2 or 3 (including phase 1/2 and 2/3), start date 2015 or
   later.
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
   (`app/public/data/examples/`, made by `make_app_examples.py`). Each
   condition has a "How accurate is this?" panel with its validation scores
   (section 6). Extra files load only when opened. **The examples are not
   refreshed yet:** they come from the December 8, 2026 data and are
   generated by hand; they will join the weekly refresh after judging.
   Without JavaScript (link previews, crawlers, AI tools), the page shows a
   plain-HTML summary of each condition's excluded groups, notes and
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

The app, from `app/`:

```bash
npm run build          # type-check, build, and check the no-JavaScript summary
npm run lint
npm run check:switch   # after a build: switches condition in headless Chrome and
                       # fails if old tables stay on the page (set CHROME_PATH if needed)
```

## 3. Screenshots

Taken from the [live app](https://leftout.amplify.app/): the main table on
December 10, 2026, the other two on December 9.

**The main table:** for lung cancer, the share of 3,802 trials that exclude
each group, with 95% intervals and the validation banner.

![The lung cancer page: banner, condition picker and the table of excluded groups](docs/img/main-table.png)

**One group opened:** "Prior or concurrent cancer", broken down by phase,
lead sponsor, start date and recruiting status, with example sentences
linked to their trials.

![Prior or concurrent cancer opened, showing breakdowns and example sentences](docs/img/group-opened.png)

**"How accurate is this?":** precision and recall for each group, from the
lung cancer validation sample (section 6).

![The How accurate is this? box for lung cancer](docs/img/accuracy.png)

**Architecture:**

```mermaid
flowchart TD
    API["ClinicalTrials.gov API v2"]
    subgraph PIPE["Python pipeline: pipeline/run.py"]
        FETCH["Fetch trial records<br/>(leftout/fetch.py)"]
        PARSE["Split eligibility criteria into items<br/>(leftout/criteria.py)"]
        CLASSIFY["Classify exclusions for 13 groups<br/>(leftout/classify.py)"]
        SUM["Shares with Wilson 95% intervals<br/>(leftout/summarize.py)"]
        FETCH --> PARSE --> CLASSIFY --> SUM
    end
    JSON["JSON summaries<br/>data/summary/, copied to app/public/data/"]
    APP["React app on AWS Amplify Hosting<br/>(auto-deploys from main)"]
    REFRESH["Weekly GitHub Actions refresh<br/>paused until Feb 12, 2027 (judging)"]
    API --> FETCH
    SUM --> JSON --> APP
    REFRESH -. "runs the pipeline and checks,<br/>then commits to main" .-> PIPE
```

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
so some exclusions are missed and vagueness may be overstated. The
psychiatric category was measured in the hand-labelled validation (section
6); the effect of shorter registry criteria was not.

## 5. What I found (preliminary, as of 2026-12-09)

> **Every figure in this section is preliminary.** All five conditions have
> been checked against hand labels, but only on small samples (section 6).
> Do not cite these numbers yet.
>
> These figures are a snapshot from the December 9, 2026 refresh (identical
> to the December 8 pull), and will be updated to the latest figures at
> submission. Scheduled refreshes are switched off until
> judging ends (February 12, 2027), so the live app shows the same figures as
> this section; `data/REFRESH_LOG.md` records every refresh.

Scope for all five conditions: interventional drug or biologic trials, phase
2 or 3 (including phase 1/2 and 2/3), with readable eligibility sections and
a start date of January 2015 or later, as recorded when the data was last
refreshed from ClinicalTrials.gov on December 9, 2026. 61 of the 6,400 analysed trials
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
| **Depression** (454 of 466) | Psychiatric history ¹ | 97.6% | 95.7–98.6 | 443 |
| | Upper age limit | 88.3% | 85.0–91.0 | 401 |
| | Pregnancy or breastfeeding | 70.9% | 66.6–74.9 | 322 |

Caveats:

1. **The depression psychiatric figure (97.6%) has been checked.** On 30
   hand-labelled depression trials, counting only psychiatric conditions
   other than the depression itself (such as bipolar disorder or psychosis),
   precision was 0.96 (0.82–0.99) and recall 1.00 (0.87–1.00); see section
   6. The classifier never counted the depression itself. Until that check,
   this group was hidden for depression.
2. **The Alzheimer's psychiatric figure (69.4%) has been checked.** On 30
   hand-labelled Alzheimer's trials, counting only psychiatric conditions
   separate from Alzheimer's disease (not symptoms of the dementia itself),
   precision was 0.95 (0.75–0.99) and recall 0.95 (0.75–0.99); see section 6.
3. **Alzheimer's third place is effectively a tie.** Kidney function (44.4%)
   and substance use (44.0%, 239 trials) differ by two trials, and their 95%
   intervals almost completely overlap.
4. **Kidney figures can include trials that require kidney disease** (the
   trial enrols those patients) and a known "adrenal" matching bug; in the
   type 2 diabetes check these caused 3 false flags, partly offset by 2 misses
   (section 6).
5. **Heart failure prior cancer (20.2%, 114 trials; not in the table above)
   is likely much too low:** in a blind check of 30 trials, the classifier
   found only 3 of 13 trials that exclude it (recall 0.23). See section 6.

For lung cancer, about a fifth of kidney and liver exclusions name the organ
but give no objective threshold, and about half of prior-cancer exclusions
allow some exceptions (usually for skin cancer or cancers treated long ago).

## 6. Validation

Lung cancer has been checked against two hand-labelled samples of 30 trials
each, and Alzheimer's disease, type 2 diabetes, depression and heart failure
against one blind sample of 30 each, so all five conditions have now been
checked. For lung cancer, the second sample (v2) is the main result: it was
drawn after the classifier fixes and was not used to change the classifier.
The first sample (v1) is kept below as the earlier result. The Alzheimer's,
type 2 diabetes, depression and heart failure results follow.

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

### Alzheimer's disease: one blind sample

**Sample:** 30 Alzheimer's trials
(`data/validation/alzheimers-final_tolabel.csv`), a simple random sample
without stratification from the 543 trials with readable inclusion and
exclusion sections, leaving out the 60 trials of two discarded draws (483
eligible). To reproduce it, from `pipeline/`:

```bash
python make_validation_sample.py --slug alzheimers --n 30 --seed 2031 \
  --exclude ../data/validation/alzheimers_tolabel.csv \
  --exclude ../data/validation/alzheimers-redraw_tolabel.csv \
  --name alzheimers-final --split
```

**Sample history:** two earlier draws were discarded before any labelling
(seed 2029, commit `d3ad243`; seed 2030, commit `d9715d8`). After each draw,
Claude Code's changed-files view showed the prediction file, and that output
was pasted to the label drafter, so labels on those draws would not have been
blind. Their files are kept for the record; see
[`ALZHEIMERS_SAMPLE_NOTE.md`](data/validation/ALZHEIMERS_SAMPLE_NOTE.md).

**How it was labelled:**

- The classifier's answers (`data/validation/alzheimers-final_pred.csv`)
  were committed before labelling began, in a separate file.
- Labels were drafted by Claude in a fresh incognito chat that saw only the
  file to label and
  [`LABEL_CHANGES.md`](data/validation/LABEL_CHANGES.md), never the
  classifier's predictions. Its judgement calls are in
  [`alzheimers-final_draft_notes.csv`](data/validation/alzheimers-final_draft_notes.csv).
- The author reviewed the unsure judgement calls with that chat. Rules
  decided in that review, before scoring, are in `LABEL_CHANGES.md` under
  "Alzheimer's labelling rules"; they changed 5 cells.
- The author's separate planning chat had seen prediction files (pasted from
  the changed-files view); it advised only on general rules, without trial
  IDs or labels.
- Labels were committed (`3981da0`) before scoring. No labels and no
  classifier code changed after scoring. Results:
  `data/validation/alzheimers-final_results.json`.

| Category | Positive trials | Precision | 95% range | Recall | 95% range |
|---|---|---|---|---|---|
| Upper age limit | 23 | 1.00 | 0.86–1.00 | 1.00 | 0.86–1.00 |
| Kidney function | 18 | 1.00 | 0.80–1.00 | 0.83 | 0.61–0.94 |
| Liver function | 16 | 1.00 | 0.77–1.00 | 0.81 | 0.57–0.93 |
| HIV | 8 | 1.00 | 0.68–1.00 | 1.00 | 0.68–1.00 |
| Hepatitis B or C | 7 | 1.00 | 0.57–1.00 | 0.71 | 0.36–0.92 |
| Prior or concurrent cancer | 17 | 1.00 | 0.77–1.00 | 0.76 | 0.53–0.90 |
| Body weight or BMI | 6 | 1.00 | 0.44–1.00 | 0.50 | 0.19–0.81 |
| Psychiatric history | 19 | 0.95 | 0.75–0.99 | 0.95 | 0.75–0.99 |
| Substance use | 15 | 1.00 | 0.78–1.00 | 0.93 | 0.70–0.99 |
| Pregnancy or breastfeeding | 18 | 1.00 | 0.82–1.00 | 1.00 | 0.82–1.00 |
| Language | 9 | 1.00 | 0.44–1.00 | 0.33 | 0.12–0.65 |

Brain metastases and performance status are not shown for Alzheimer's (they
are oncology-only). No trial in the sample excluded either, but the
classifier flagged brain metastases in 5 trials (below).

**What it shows:**

- **The classifier mostly misses exclusions; it rarely invents them.** Of
  390 labels, 29 disagree: 23 misses and 6 false flags. Five of the false
  flags are brain metastases, which is hidden for Alzheimer's, so in the
  groups shown it is 23 misses against 1 false flag. Section 5's Alzheimer's
  figures are therefore more likely too low than too high.
- **4 of the 23 misses come from rules added during review, before
  scoring:** three "morbid obesity" cells (body weight) and one caregiver
  language requirement. The classifier was written before these rules.
- **Language (recall 0.33) and body weight (0.50) miss the most.** Their
  ranges are wide (9 and 6 positive trials).
- **Psychiatric history**, the figure that was under review, scored 0.95
  precision and 0.95 recall, counting only psychiatric conditions separate
  from Alzheimer's disease.

**Disagreements** (kept as known limitations; the classifier was not
changed for them):

| Trial | Category | Error | Criteria sentence |
|---|---|---|---|
| NCT03919669 | Kidney, liver | Missed | "Evidence of unstable or untreated clinically significant gastrointestinal, cardiovascular, hepatic, renal, … disorder or disease." |
| NCT05552157 | Kidney, liver | Missed | "Hepatic or renal abnormalities that in the opinion of the investigator would interfere with participation in or analysis of the trial." |
| NCT03435861 | Kidney, liver | Missed | "Significant cardiovascular, pulmonary, renal, liver, infectious disease, … that would preclude treatment with p38 MAP kinase inhibitor …" |
| NCT04263519 | Hepatitis B or C | Missed | "… any active infection, active malignancy except non-melanomatous skin cancers, cirrhosis, active hepatitis, …" |
| NCT03435861 | Hepatitis B or C | Missed | "Infection with hepatitis A, B or C or HIV." |
| NCT05578443 | Prior or concurrent cancer | Missed | "… Presence of malignant tumor" |
| NCT06432166 | Prior or concurrent cancer | Missed | "Has had a history within the last 5 years of a primary or recurrent malignant disease with the exception of non-melanoma skin cancers, …" |
| NCT03919669 | Prior or concurrent cancer | Missed | "… unstable or untreated clinically significant … neoplastic … disorder or disease. Stable, treated … non-metastatic dermatologic or prostatic cancer, etc. are acceptable" |
| NCT06254469 | Prior or concurrent cancer | Missed | "Preexisting major neurologic or other physical illness that could confound results (e.g., multiple sclerosis, diabetes, cancer)" |
| NCT04592874 | Brain metastases | False flag | "History or evidence of clinically significant brain disease other than AD." |
| NCT02246075 | Brain metastases | False flag | "Specific degenerative CNS disease diagnosis other than AD (eg, Huntington's disease, …)" |
| NCT04263519 | Brain metastases | False flag | "Any specific CNS disease other than suspected AD, such as major clinical stroke, brain tumor, …" |
| NCT06519357 | Brain metastases | False flag | "Other central nervous system diseases that may cause cognitive impairment (e.g., … brain tumor, …)." |
| NCT07367815 | Brain metastases | False flag | "Brain disease (other than AD) that may cause dementia" |
| NCT02884492 | Body weight or BMI | Missed | "Conditions precluding entry into the scanners (e.g. morbid obesity, claustrophobia, etc.)." |
| NCT05552157 | Body weight or BMI | Missed | "Morbid obesity with significant comorbidities or that would preclude MRI imaging." |
| NCT02831283 | Body weight or BMI | Missed | "Conditions precluding entry into the scanners (e.g., morbid obesity, claustrophobia, etc.)." |
| NCT05578443 | Psychiatric history | Missed | "… and the total score of HAMD (24-item version) ≤20 points" (an inclusion cut-off on a depression scale) |
| NCT02246075 | Psychiatric history | False flag | "Antipsychotics; low doses … are allowed only if given for sleep disturbances, agitation and/or aggression, …" (a drug rule, not a psychiatric condition) |
| NCT02246075 | Substance use | Missed | "Clinically significant urine drug screen (UDS) or serum alcohol test result in the judgment of the investigator (including medical marijuana)" |
| NCT02884492 | Language | Missed | "Written and oral fluency in English or Spanish." |
| NCT02831283 | Language | Missed | "Written and oral fluency in English or Spanish." |
| NCT05552157 | Language | Missed | "Fluency in DIAN-TU trial approved language …" |
| NCT02246075 | Language | Missed | "Fluency (oral and written) in the language in which the standardized tests will be administered" |
| NCT04263519 | Language | Missed | "Education level, English language skills and literacy indicates subject will be able to complete all assessments." |
| NCT06519357 | Language | Missed | Caregiver requirement: "Can read, understand, and speak the designated language at the study center." |

Rows with two categories count as two disagreements (29 in all).

### Type 2 diabetes: one blind sample

**Sample:** 30 type 2 diabetes trials
(`data/validation/type-2-diabetes_tolabel.csv`), a simple random sample
without stratification from the 1,036 trials with readable inclusion and
exclusion sections. To reproduce it, from `pipeline/`:

```bash
python make_validation_sample.py --slug type-2-diabetes --n 30 --seed 2032 \
  --name type-2-diabetes --split
```

**How it was labelled** (details in
[`TYPE2_DIABETES_SAMPLE_NOTE.md`](data/validation/TYPE2_DIABETES_SAMPLE_NOTE.md)):

- The classifier's answers (`data/validation/type-2-diabetes_pred.csv`)
  were committed before labelling began (`aae93ce`), in a separate file.
- Labels were drafted by Claude in a fresh incognito chat that saw only the
  file to label and
  [`LABEL_CHANGES.md`](data/validation/LABEL_CHANGES.md), never the
  classifier's predictions. Its judgement calls are in
  [`type-2-diabetes_draft_notes.csv`](data/validation/type-2-diabetes_draft_notes.csv).
- The author reviewed the unsure judgement calls with that chat. Rules
  decided in that review, before scoring, are in `LABEL_CHANGES.md` under
  "Type 2 diabetes labelling rules"; they set 13 cells that had been left
  blank and changed no other label.
- Labels were committed (`8ea9f7f`) before scoring. No labels and no
  classifier code changed after scoring. Results:
  `data/validation/type-2-diabetes_results.json`.
- Several trials in the sample are not type 2 diabetes trials (type 1
  diabetes, heart failure, kidney disease). The search returns them, and
  they are labelled on what is written.

| Category | Positive trials | Precision | 95% range | Recall | 95% range |
|---|---|---|---|---|---|
| Upper age limit | 17 | 1.00 | 0.82–1.00 | 1.00 | 0.82–1.00 |
| Kidney function | 19 | 0.85 | 0.64–0.95 | 0.89 | 0.69–0.97 |
| Liver function | 16 | 1.00 | 0.78–1.00 | 0.88 | 0.64–0.97 |
| HIV | 7 | 1.00 | 0.61–1.00 | 0.86 | 0.49–0.97 |
| Hepatitis B or C | 10 | 1.00 | 0.65–1.00 | 0.70 | 0.40–0.89 |
| Prior or concurrent cancer | 12 | 1.00 | 0.65–1.00 | 0.58 | 0.32–0.81 |
| Body weight or BMI | 15 | 1.00 | 0.80–1.00 | 1.00 | 0.80–1.00 |
| Psychiatric history | 8 | 1.00 | 0.61–1.00 | 0.75 | 0.41–0.93 |
| Substance use | 6 | 1.00 | 0.61–1.00 | 1.00 | 0.61–1.00 |
| Pregnancy or breastfeeding | 14 | 0.93 | 0.70–0.99 | 1.00 | 0.78–1.00 |
| Language | 0 | – | – | – | – |

Brain metastases and performance status are not shown for type 2 diabetes
(they are oncology-only). No trial in the sample excluded either; the
classifier flagged brain metastases in 1 trial (below).

**What it shows:**

- **The classifier mostly misses exclusions; it rarely invents them.** Of
  390 labels, 20 disagree: 15 misses and 5 false flags. One false flag is
  brain metastases, which is hidden for type 2 diabetes, so in the groups
  shown it is 15 misses against 4 false flags.
- **3 of the 4 false flags in the groups shown come from labelling rules 4
  and 7, decided after the classifier was built:** a trial that requires
  kidney disease or proteinuria at inclusion enrols that group (kidney = 0),
  and a contraception requirement alone does not exclude pregnancy.
- **The fourth is a pattern bug:** "renal" matches inside "adrenal", so
  "History of adrenal insufficiency" was read as renal insufficiency. It is
  not fixed, to keep this validation blind.
- **Prior cancer misses the most** (recall 0.58).

**Disagreements** (kept as known limitations; the classifier was not
changed for them):

| Trial | Category | Error | Criteria sentence |
|---|---|---|---|
| NCT05144984 | Kidney, liver | Missed | "Presence or history of any clinically relevant respiratory, metabolic, renal, hepatic cardiovascular, gastrointestinal, or endocrinological conditions (except conditions associated with T2D)" |
| NCT03170518 | Kidney | Missed | "History of hereditary glucose-galactose malabsorption or primary renal glucosuria" |
| NCT04556760 | Kidney | False flag | "History of adrenal insufficiency." ("renal" matched inside "adrenal") |
| NCT06051565 | Kidney | False flag | "Patients who have been diagnosed with chronic kidney disease (CKD) …" (inclusion; the trial enrols this group) |
| NCT04531163 | Kidney | False flag | "Patients with proteinuria ≥ 30 mg /dl." (inclusion; the trial enrols this group) |
| NCT04531163 | Liver | Missed | "Presence of liver and heart diseases." |
| NCT04314622 | HIV | Missed | "Positive test results in HBsAg, HCVAB, HIVAB or TPAB." |
| NCT04556760 | Hepatitis B or C | Missed | "… known significant infection or positivity at Visit 1, including hepatitis A, B, or C, HIV, tuberculosis …" |
| NCT02561078 | Hepatitis B or C | Missed | "… liver disease (except nonalcoholic fatty liver disease), cirrhosis, acute or chronic hepatitis, or alanine aminotransferase …" |
| NCT04450407 | Hepatitis B or C | Missed | "Have acute or chronic hepatitis, or obvious clinical signs or symptoms of any other liver disease" |
| NCT03172494 | Prior or concurrent cancer | Missed | "Personal or family history of medullary thyroid carcinoma (MTC) or multiple endocrine neoplasia type 2 (MEN2)" |
| NCT07843862 | Prior or concurrent cancer | Missed | "Personal or family history of medullary thyroid carcinoma (MTC) or Multiple Endocrine Neoplasia type 2 (MEN2)" |
| NCT02943486 | Prior or concurrent cancer | Missed | "Previous or current diagnoses with one of the following: cancer, symptomatic coronary artery disease, brain disease, kidney failure, blood disorders" |
| NCT06731075 | Prior or concurrent cancer | Missed | "Patient has active or history of neoplastic disease (except for adequately treated non-invasive basal cell …) within the past 5 years …" |
| NCT04314622 | Prior or concurrent cancer | Missed | "History of the severe cardiovascular conditions, gastrointestinal diseases, blood system diseases, pancreatitis, or malignant tumors." |
| NCT02943486 | Brain metastases | False flag | The same "… brain disease …" list (no metastases named) |
| NCT03449251 | Psychiatric history | Missed | "Needle phobia" |
| NCT05368402 | Psychiatric history | Missed | "any condition, including unstable diet and disordered eating behaviour, that in the judgment of the investigator will adversely affect …" |
| NCT02681094 | Pregnancy or breastfeeding | False flag | "Women of childbearing potential (WOCBP) must be using an acceptable method of contraception to avoid pregnancy …" (contraception only) |

Rows with two categories count as two disagreements (20 in all).

### Depression: one blind sample

**Sample:** 30 depression trials (`data/validation/depression_tolabel.csv`),
a simple random sample without stratification from the 454 trials with
readable inclusion and exclusion sections. To reproduce it, from
`pipeline/`:

```bash
python make_validation_sample.py --slug depression --n 30 --seed 2033 \
  --name depression --split
```

**How it was labelled** (details in
[`DEPRESSION_SAMPLE_NOTE.md`](data/validation/DEPRESSION_SAMPLE_NOTE.md)):

- The classifier's answers (`data/validation/depression_pred.csv`) were
  committed before labelling began (`71f74a7`), in a separate file.
- Labels were drafted by Claude in a fresh incognito chat that saw only the
  file to label and
  [`LABEL_CHANGES.md`](data/validation/LABEL_CHANGES.md), never the
  classifier's predictions. Its judgement calls are in
  [`depression_draft_notes.csv`](data/validation/depression_draft_notes.csv).
- Psychiatric history counts only psychiatric conditions other than the
  depression itself; the diagnosis, its severity scores and treatment
  history (such as ECT) are not exclusions.
- The author reviewed the unsure judgement calls with that chat. Rules
  decided in that review, before scoring, are in `LABEL_CHANGES.md` under
  "Depression labelling rules" (substance use disorder alone is not
  psychiatric, dementia is not psychiatric, rules for healthy control
  subjects only do not exclude patients, any weight or BMI bound counts, an
  unqualified "tumor" is not cancer); they set 4 cells that had been left
  blank and changed no other label.
- Labels were committed (`abb0053`) before scoring. No labels and no
  classifier code changed after scoring. Results:
  `data/validation/depression_results.json`.
- Two trials in the sample study bipolar depression (they require bipolar I
  or II disorder) rather than major depressive disorder. The search returns
  them, and they are labelled on what is written.

| Category | Positive trials | Precision | 95% range | Recall | 95% range |
|---|---|---|---|---|---|
| Upper age limit | 26 | 1.00 | 0.87–1.00 | 1.00 | 0.87–1.00 |
| Kidney function | 8 | 1.00 | 0.61–1.00 | 0.75 | 0.41–0.93 |
| Liver function | 8 | 1.00 | 0.61–1.00 | 0.75 | 0.41–0.93 |
| HIV | 4 | 1.00 | 0.51–1.00 | 1.00 | 0.51–1.00 |
| Hepatitis B or C | 2 | 1.00 | 0.34–1.00 | 1.00 | 0.34–1.00 |
| Prior or concurrent cancer | 3 | 0.75 | 0.30–0.95 | 1.00 | 0.44–1.00 |
| Body weight or BMI | 5 | 1.00 | 0.51–1.00 | 0.80 | 0.38–0.96 |
| Psychiatric history | 26 | 0.96 | 0.82–0.99 | 1.00 | 0.87–1.00 |
| Substance use | 23 | 1.00 | 0.85–1.00 | 0.91 | 0.73–0.98 |
| Pregnancy or breastfeeding | 22 | 1.00 | 0.85–1.00 | 1.00 | 0.85–1.00 |
| Language | 6 | 1.00 | 0.57–1.00 | 0.83 | 0.44–0.97 |

Brain metastases and performance status are not shown for depression (they
are oncology-only). No trial in the sample excluded either; the classifier
flagged brain metastases in 1 trial (below).

**What it shows:**

- **The classifier mostly misses exclusions; it rarely invents them.** Of
  390 labels, 11 disagree: 8 misses and 3 false flags. One false flag is
  brain metastases, which is hidden for depression, so in the groups shown
  it is 8 misses against 2 false flags.
- **Psychiatric history scored precision 0.96 and recall 1.00.** The
  classifier never counted the depression itself as a psychiatric
  exclusion. Its one psychiatric false flag is a criterion for healthy
  comparison subjects, labelled 0 under the control-only rule decided in
  review. On this check, the group is shown for depression again.
- **Kidney and liver named in a list of diseases are missed again** (4 of
  the 8 misses, in 2 trials), as in the Alzheimer's and type 2 diabetes
  samples.
- **The other false flag in the groups shown is a pattern bug:**
  "malignant" matches inside "neuroleptic malignant syndrome", a drug
  reaction, so it was read as prior cancer. Like the "adrenal" bug, it is
  not fixed, to keep this validation blind.

**Disagreements** (kept as known limitations; the classifier was not
changed for them):

| Trial | Category | Error | Criteria sentence |
|---|---|---|---|
| NCT07458022 | Kidney, liver | Missed | "… have comorbid conditions such as liver, renal, cardiovascular, neurological, or endocrine, or respiratory problems …" |
| NCT03430869 | Kidney, liver | Missed | "Any subject has clinically significant or unstable medical diseases including metabolic, renal, liver, lung or cardiovascular disorders …" |
| NCT03487198 | Prior or concurrent cancer | False flag | "Subjects with a history of neuroleptic malignant syndrome (NMS) or 5-HT syndrome." ("malignant" matched; a drug reaction) |
| NCT04509882 | Brain metastases | False flag | "… any history of seizures or other organic brain diseases." (no metastases named) |
| NCT07523048 | Body weight or BMI | Missed | "Weight\> 440 lbs" |
| NCT03430869 | Psychiatric history | False flag | "Comparison subjects evaluated for lifetime absence of psychiatric illness by MINI interview …" (applies only to healthy comparison subjects) |
| NCT05686408 | Substance use | Missed | "… lifetime opioid or lifetime sedative-hypnotic use disorders, as confirmed by the MINI 7.0.2." |
| NCT03430869 | Substance use | Missed | "Any subject has current alcohol or other substances abuse and/ or dependence within the recent one year …" |
| NCT03715127 | Language | Missed | "Normal level of language comprehension and German or Swiss-German as first language" |

Rows with two categories count as two disagreements (11 in all).

### Heart failure: one blind sample

**Sample:** 30 heart failure trials
(`data/validation/heart-failure_tolabel.csv`), a simple random sample
without stratification from the 565 trials with readable inclusion and
exclusion sections. To reproduce it, from `pipeline/`:

```bash
python make_validation_sample.py --slug heart-failure --n 30 --seed 2034 \
  --name heart-failure --split
```

**How it was labelled** (details in
[`HEART_FAILURE_SAMPLE_NOTE.md`](data/validation/HEART_FAILURE_SAMPLE_NOTE.md)):

- The classifier's answers (`data/validation/heart-failure_pred.csv`) were
  committed before labelling began (`3b09038`), in a separate file.
- Labels were drafted by Claude in a fresh incognito chat that saw only the
  file to label and
  [`LABEL_CHANGES.md`](data/validation/LABEL_CHANGES.md), never the
  classifier's predictions. Its judgement calls are in
  [`heart-failure_draft_notes.csv`](data/validation/heart-failure_draft_notes.csv).
- Heart failure itself, its type, severity, ejection fraction or NYHA class
  is not one of the groups.
- The author reviewed the unsure judgement calls with that chat. Rules
  decided in that review, before scoring, are in `LABEL_CHANGES.md` under
  "Heart failure labelling rules" (a body-size limit with no weight number,
  such as fitting in a scanner, does not count; "mental condition" with no
  psychiatric illness named is not psychiatric; excluding all women of
  childbearing potential counts as a pregnancy exclusion; a trial that
  requires kidney disease but also excludes dialysis, kidney transplant or
  a lower eGFR counts as a kidney exclusion; a catch-all that names
  psychiatric conditions counts). They changed 2 cells and set 2 that had
  been left blank.
- The author's separate Claude planning chat did not see this sample's
  predictions. During the review, the author shared some of the drafter's
  questions with it, including criteria text and draft labels (with trial
  IDs removed); it advised on the general rules, and the decisions were
  applied in the incognito chat.
- Labels were committed (`353755c`) before scoring. No labels and no
  classifier code changed after scoring. Results:
  `data/validation/heart-failure_results.json`.
- 3 trials in the sample are not heart failure trials (haemodialysis
  patients with coronary artery calcification, mechanical aortic valve
  anticoagulation, type 1 diabetes with kidney disease) and 4 are
  borderline (dyspnoea with no diagnosis named, V-A ECMO, heart muscle
  damage after a heart attack, people at risk of heart failure). The search
  returns them; all are kept and labelled on what is written.

| Category | Positive trials | Precision | 95% range | Recall | 95% range |
|---|---|---|---|---|---|
| Upper age limit | 14 | **1.00** | 0.78–1.00 | **1.00** | 0.78–1.00 |
| Kidney function | 23 | **1.00** | 0.86–1.00 | **1.00** | 0.86–1.00 |
| Liver function | 8 | 1.00 | 0.68–1.00 | 1.00 | 0.68–1.00 |
| HIV | 2 | 0.67 | 0.21–0.94 | 1.00 | 0.34–1.00 |
| Hepatitis B or C | 1 | 1.00 | 0.21–1.00 | 1.00 | 0.21–1.00 |
| Prior or concurrent cancer | 13 | 1.00 | 0.44–1.00 | **0.23** | 0.08–0.50 |
| Body weight or BMI | 11 | 0.90 | 0.60–0.98 | 0.82 | 0.52–0.95 |
| Psychiatric history | 3 | 1.00 | 0.44–1.00 | 1.00 | 0.44–1.00 |
| Substance use | 5 | 1.00 | 0.57–1.00 | 1.00 | 0.57–1.00 |
| Pregnancy or breastfeeding | 20 | 1.00 | 0.83–1.00 | 0.95 | 0.76–0.99 |
| Language | 3 | 1.00 | 0.34–1.00 | 0.67 | 0.21–0.94 |

Brain metastases and performance status are not shown for heart failure
(they are oncology-only). No trial in the sample excluded either, and the
classifier flagged neither.

**What it shows:**

- **The classifier mostly misses exclusions; it rarely invents them.** Of
  390 labels, 16 disagree: 14 misses and 2 false flags, all in the groups
  shown.
- **Kidney function and upper age limit, two of heart failure's four most
  common groups, scored 1.00 for both precision and recall.** All 23 kidney
  and 14 upper-age trials were found, with no false flags. This includes
  the two trials that require kidney disease (both also exclude dialysis,
  a kidney transplant or a lower eGFR, so they count as kidney exclusions).
- **Prior or concurrent cancer is badly missed (recall 0.23):** 10 of the
  13 trials that exclude it were not found. The prior-cancer patterns only
  match cancer words with a qualifier such as "other", "prior", "history
  of" or "active", or "malignancy" followed by "other than" or "within".
  They do not match bare "malignancy" or "malignant neoplasms", "end-stage
  malignancy", "cancer treatment" (excluded on purpose, to skip cancer
  therapies), "neoplastic disease", or a named cancer such as leukaemia or
  carcinoma. So heart failure's prior-cancer figure in section 5 (20.2%) is
  likely much too low.
- **The rest are single misses and false flags:** a weight limit written as
  "Weight above 300 lbs", "morbid obesity", "Women of childbearing
  potential" and a "protocol-derived language" rule were missed; a BMI
  bound that is one of five optional features was flagged; and a trial
  that preferentially recruits people with HIV was read as excluding them.
  The pregnancy miss comes from a rule decided in review (excluding all
  women of childbearing potential counts); no other disagreement depends
  on a heart failure review rule.

**Disagreements** (kept as known limitations; the classifier was not
changed for them):

| Trial | Category | Error | Criteria sentence |
|---|---|---|---|
| NCT04551222 | Prior or concurrent cancer | Missed | "History of blood diseases in the past year: Aplastic anemia, … Thrombocytopenia or leukemia." |
| NCT03629340 | Prior or concurrent cancer | Missed | "11. End-stage malignancy; …" |
| NCT05084235 | Prior or concurrent cancer | Missed | "Cancer treatment within one year beside prostate cancer and basal cell carcinoma" |
| NCT03159988 | Prior or concurrent cancer | Missed | "Any other neurological, psychiatric, or medical illness … expected to interfere with cognitive function or memory including … brain cancer …" |
| NCT02900378 | Prior or concurrent cancer | Missed | "… limited physical activity and/or fatigue due to medical conditions other than HF, such as … malignant disease …" |
| NCT07855692 | Prior or concurrent cancer | Missed | "14. Patients with malignant neoplasms." |
| NCT07738276 | Prior or concurrent cancer | Missed | "Personal or first-degree family history of medullary thyroid carcinoma or multiple endocrine neoplasia type 2" |
| NCT06217302 | Prior or concurrent cancer | Missed | "Cancer treatment (excluding non-melanoma skin cancer …, resected non-metastatic breast or prostate cancer) within one year of screening." |
| NCT02502747 | Prior or concurrent cancer | Missed | "Known hematologic and neoplastic diseases"; "Life expectancy of less than 2 years from any non-cardiac cause or neoplastic disease" |
| NCT05093621 | Prior or concurrent cancer | Missed | "Malignancy or other non-cardiac condition limiting life expectancy to \<12 months" |
| NCT02966028 | Body weight or BMI | Missed | "Weight above 300 lbs (136 kg)" |
| NCT02923609 | Body weight or BMI | Missed | "diminished functional capacity due to non-cardiac co-morbidities (COPD, PAOD, morbid obesity)" |
| NCT03629340 | Body weight or BMI | False flag | "Body Mass Index (BMI) ≥ 30 kg/m² …" (one of five metabolic-syndrome features, three required) |
| NCT03102827 | Pregnancy or breastfeeding | Missed | "Women of childbearing potential" (exclusion) |
| NCT02966028 | Language | Missed | "… inability to speak and read in the protocol-derived language of that patient's clinical site …" |
| NCT06029712 | HIV | False flag | "… the investigators will preferentially recruit the following patient groups: people with HIV for a recruitment subgroup …" |

16 disagreements in all.

### Known limitations

- Lung cancer is validated on 60 trials (two samples of 30), and heart
  failure, Alzheimer's disease, type 2 diabetes and depression on 30 each
  (one sample each). All five conditions are checked, but every sample is
  small.
- **Prior cancer without a qualifier is missed** (heart failure recall
  0.23). The patterns need a word such as "other", "prior", "history of" or
  "active" before the cancer word, or "other than" or "within" after
  "malignancy". Missed in the heart failure sample: "Patients with
  malignant neoplasms", "Malignancy or other non-cardiac condition
  limiting life expectancy", "End-stage malignancy", "Cancer treatment
  within one year" ("cancer treatment" is skipped on purpose, to avoid
  matching cancer therapies), "malignant disease", "brain cancer",
  "neoplastic diseases", "leukemia" and "medullary thyroid carcinoma".
  Type 2 diabetes and Alzheimer's had similar misses. Prior-cancer patterns
  were written for cancer trials, which usually say "other malignancy".
  Non-cancer trials usually name cancer plainly, so prior-cancer figures for
  the four non-cancer conditions are likely too low; measured recall was
  lung cancer 0.95, Alzheimer's 0.76, type 2 diabetes 0.58, depression 1.00
  (only 3 trials) and heart failure 0.23. Not fixed, to keep the
  validations blind; planned after judging with fresh samples.
- **Registry entries sometimes list an inclusion rule under Exclusion
  Criteria.** For example, NCT06128980 lists "18 years or older and able to
  consent" as an exclusion, so the classifier reads it as an upper age
  limit. This trial is the upper-age example shown on the live heart
  failure page, and it is wrongly counted in heart failure's upper-age
  figure (40.2%). It was not in the validation sample, so the sample's
  1.00/1.00 upper-age score does not reflect it. Across all five
  conditions, 5 analysed trials are flagged for upper age only because of
  an exclusion line containing "or older", "or over" or "and over": lung
  cancer 4, heart failure 1, type 2 diabetes 0, Alzheimer's 0, depression
  0. All 5 are wrong: four are minimum ages ("19 years of age or older",
  "18 years or older at the time of screening") and one is a definition of
  childbearing potential ("… 12 months if aged 56 years or older"). This
  changes lung cancer's upper-age figure by about 0.1 percentage point and
  heart failure's by about 0.2. Not fixed, to keep the validations blind.
- **"Preferentially recruit … people with HIV" was read as an HIV
  exclusion** in a heart failure trial. The sentence is an inclusion
  criterion, but it also contains "not" ("do not use bubble packs and do
  not have daily medication support"), and the classifier counts an inclusion
  criterion that mentions HIV and contains a negation word as an
  exclusion.
- **Heart failure misses:** a weight limit written as "Weight above 300
  lbs (136 kg)" ("above" is not one of the comparison words the weight
  pattern accepts; the depression sample missed "Weight\> 440 lbs"),
  "morbid obesity" as a weight limit (as in Alzheimer's), "Women of
  childbearing potential" as an exclusion, and "inability to speak and read
  in the protocol-derived language" (language).
- **Placeholder maximum ages count as upper age limits.** The classifier
  ignores a maximum age of 100 years or more, but counts "99 Years", which
  usually means no limit. 64 analysed trials have it: lung cancer 43, type 2
  diabetes 11, heart failure 8, Alzheimer's 1, depression 1. Upper-age
  figures may therefore be up to about 1 percentage point too high. Not
  fixed.
- **Type 2 diabetes misses:**
  - Diseases named in a list: kidney and liver in "…respiratory, metabolic,
    renal, hepatic cardiovascular… conditions", "primary renal glucosuria",
    "liver and heart diseases".
  - Cancer written as "malignant tumors" or "neoplastic disease", or listed
    among other diseases (prior-cancer recall 0.58).
  - "HIVAB" (an HIV antibody test) and "hepatitis A, B, or C".
- **"renal" matches inside "adrenal":** "History of adrenal insufficiency"
  was flagged as a kidney exclusion. This is a known pattern bug, not fixed,
  to keep the validation blind.
- **"malignant" matches inside "neuroleptic malignant syndrome":** this
  drug reaction was flagged as prior cancer in a depression trial. Like the
  "adrenal" bug, it is a known pattern bug, not fixed, to keep the
  validation blind.
- **Criteria about healthy control subjects can be read as excluding
  patients.** In a depression imaging study that also enrols healthy
  comparison subjects, "Comparison subjects evaluated for lifetime absence
  of psychiatric illness" was flagged as a psychiatric exclusion, though it
  applies only to the comparison subjects.
- **Depression misses:** "lifetime opioid or lifetime sedative-hypnotic use
  disorders" and "substances abuse" (substance use; lung cancer v2 missed
  "substances abuse" too), "German or Swiss-German as first language"
  (language) and an upper weight limit written as "Weight\> 440 lbs".
- **3 type 2 diabetes false flags come from labelling rules 4 and 7,**
  decided after the classifier was built: a trial that requires kidney
  disease or proteinuria at inclusion enrols that group, and a contraception
  requirement alone does not exclude pregnancy. The classifier counts both.
- **Planned after judging:** fixing the kidney pattern so that it no longer
  matches inside "adrenal" and no longer counts trials that require kidney
  disease at inclusion. Both fixes will be checked on fresh validation
  samples, because the current samples were used to find them.
- **Judgement calls the type 2 diabetes drafter flagged:** needle phobia counted as psychiatric, medullary thyroid
  carcinoma as prior cancer, and generic "hepatitis" as hepatitis B or C.
  Other readings would change a few cells.
- **Alzheimer's: language and body weight are often missed.** Language
  recall is 0.33: requirements naming a language ("fluency in English or
  Spanish", "English language skills"), naming none ("approved language",
  "the language in which the standardized tests will be administered") or
  set on the caregiver are not read. Body-weight recall is 0.50: "morbid
  obesity" is not read as a weight limit.
- **Organs named in a list of diseases are missed** for kidney and liver
  ("…hepatic, renal, hematological… disorder", "Hepatic or renal
  abnormalities"): 3 Alzheimer's trials, 6 cells. The depression sample
  missed them again ("comorbid conditions such as liver, renal …",
  "medical diseases including metabolic, renal, liver …"): 2 trials, 4
  cells.
- **Brain-metastases false flags on broad "other brain disease" rules:** 5
  of 30 Alzheimer's trials ("Brain disease (other than AD) that may cause
  dementia", lists that include "brain tumor"). The group is hidden for
  Alzheimer's, so the app's figures are not affected, but the same wording
  could appear in cancer trials.
- **Other Alzheimer's misses:** hepatitis without "B or C" ("active
  hepatitis", "hepatitis A, B or C"; lung cancer v2 had the same miss);
  prior cancer worded as "malignant tumor", "neoplastic … disorder" or
  "cancer" given as an example; a depression-scale cut-off in an inclusion
  rule (HAMD ≤20); a required drug or alcohol screen. One false flag: an
  antipsychotic-drug rule read as a psychiatric exclusion.
- **Some trials only refer to another study's criteria** (4 of 30 in the
  Alzheimer's sample: NCT03503331, NCT02434666, NCT02406027, NCT04314934),
  so exclusions that are not written out on ClinicalTrials.gov are missed by
  the classifier and the labels alike. This is another reason the figures
  may be too low.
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
  (NCT07691515, NCT07962617). The Alzheimer's search has the same problem:
  its sample included a COVID-19 vaccine trial (NCT04840992). So does the
  type 2 diabetes search: its sample included type 1 diabetes, heart failure
  and kidney disease trials. The depression sample included two bipolar
  depression trials rather than major depressive disorder trials. The heart
  failure sample included 3 trials that are not heart failure trials
  (haemodialysis with coronary calcification, mechanical aortic valve,
  type 1 diabetes with kidney disease) and 4 borderline ones. Tightening the
  searches is planned after judging, since it would change the figures and
  the validation checks.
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
  with AI assistance. The Alzheimer's, type 2 diabetes, depression and heart
  failure labels were also drafted by Claude, each in a separate chat that
  never saw the classifier's predictions, and the author reviewed the unsure
  judgement calls with that chat. 4 Alzheimer's misses rest on rules added in that review (morbid
  obesity, a caregiver's language).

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

## Data and disclaimer

- **Data source:** trial records from ClinicalTrials.gov, run by the U.S. National Library of Medicine (NLM), used under its [terms and conditions](https://clinicaltrials.gov/about-site/terms-conditions). The date the data was pulled is shown in the app and in section 5.
- **Not affiliated:** LeftOut is an independent project. It is not affiliated with or endorsed by NLM, NIH, FDA, ClinicalTrials.gov or any trial sponsor. Listing a study on ClinicalTrials.gov does not mean the U.S. government has evaluated it.
- **Not medical advice:** LeftOut reports how often trial rules exclude groups of people. It cannot tell anyone whether they qualify for a trial. Only the trial team can decide that; talk to your doctor about trial options.
- **Preliminary figures:** the classifier makes mistakes (section 6). Check the original trial record before relying on any single result.

## Sources

- Delaye M, et al. *Cancer Medicine*. 2023;12:3172–3175. doi:10.1002/cam4.5171
- Colombijn JMT, et al. *JAMA Network Open*. 2024;7(3):e240427. doi:10.1001/jamanetworkopen.2024.0427
- Kim ES, et al. *J Clin Oncol*. 2017;35(33):3737–3744
- Jin S, Pazdur R, Sridhara R. *J Clin Oncol*. 2017;35(33):3745–3752. doi:10.1200/JCO.2017.73.4186
- US FDA. *Enhancing Participation in Clinical Trials — Eligibility Criteria, Enrollment Practices, and Trial Designs.* Guidance for Industry, Revision 1, December 2025. Docket FDA-2019-D-1264. [Guidance page](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/enhancing-participation-clinical-trials-eligibility-criteria-enrollment-practices-and-trial-designs); [PDF](https://www.fda.gov/media/190162/download). The "template" wording is in section II, p. 4.
- Gerber DE. Clinical trials exclude too many patients. *STAT*, 2018
- ClinicalTrials.gov API v2
