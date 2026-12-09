# LeftOut

**Live app: https://leftout.amplify.app/**

**See who clinical trials shut out, and whether you are one of them.**

Repository: `trial-eligibility-lens` · Built for the AWS Amplify Your Ideas hackathon · Apache 2.0

> **Status (December 8, 2026):** the data pipeline works and has been run on
> lung cancer, heart failure, type 2 diabetes, Alzheimer's disease and
> depression trials. The web app is live on AWS Amplify Hosting at the link
> above. All numbers are **preliminary and not yet validated** against hand
> labels.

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
   ("adequate organ function"). Every result keeps the exact criterion text as
   evidence. Covered by 28 unit tests.
4. **Summaries** (`pipeline/leftout/summarize.py`): share of trials with each
   exclusion, with Wilson 95% confidence intervals, by phase, sponsor type,
   start period and recruiting status.
5. **Validation tools** (`make_validation_sample.py`,
   `score_validation.py`): draw a random sample for blind hand-labelling,
   then report precision, recall and F1 per category.
6. **Web app (planned):** AWS Amplify Gen 2 front end with an exclusion map,
   a trend view, a trial drill-down that highlights the matched text, and a
   private in-browser checker ("could I join?"). A scheduled AWS Lambda will
   refresh the data weekly into Amazon S3.

**How it was built:** I chose the problem, designed the exclusion taxonomy
from the FDA and ASCO guidance, set the validation approach and reviewed the
results. The pipeline code was written with Claude (Anthropic); the Amplify
app will be built with the AWS Agent Toolkit's Amplify skill.

### Run it

```bash
cd pipeline
python run.py --condition "lung cancer" --slug lung-cancer
python -m pytest -q tests
python make_validation_sample.py --slug lung-cancer --n 30
python score_validation.py --slug lung-cancer
```

Python 3.11+, standard library only (pytest for the tests).

## 3. Screenshots

*To be added once the app is live.*

| Image | What to notice |
|---|---|
| `docs/img/exclusion-map.png` | *(placeholder)* How often each group is excluded from lung cancer trials |
| `docs/img/drill-down.png` | *(placeholder)* The exact criterion text behind one trial's classification |
| `docs/img/checker.png` | *(placeholder)* The checker run on a labelled example profile |
| `docs/img/architecture.png` | *(placeholder)* The AWS architecture: Amplify, Lambda, S3, CloudFront |

## 4. What broke, and the fix

| Problem | How it showed up | Fix |
|---|---|---|
| **"EGFR" read as "eGFR."** EGFR is a lung cancer gene; eGFR is a kidney test. A case-insensitive pattern treated them as the same. | Spot-checking kidney matches turned up criteria about EGFR mutations. The kidney exclusion rate was inflated to 82%. | Made kidney test abbreviations case-sensitive. The rate fell to 67%. Added a test so it cannot come back. |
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

## 5. What I found (preliminary)

> **Every figure in this section is preliminary and not yet validated.** The
> classifier has not yet been checked against hand labels; do not cite these
> numbers.

Scope for all five conditions: interventional drug or biologic trials, phase
2 or 3, started 2015 or later, with readable eligibility sections. Data pulled
from ClinicalTrials.gov on December 8, 2026.

The table lists the three groups each condition's trials exclude most often.
Full tables for every condition are on the [live app](https://leftout.amplify.app/)
and in `data/summary/`. Oncology-only groups (brain metastases, performance
status) are not counted for the non-cancer conditions.

| Condition (trials analysed) | Excluded group | Share of trials | 95% CI | Trials excluding |
|---|---|---|---|---|
| **Lung cancer** (3,802 of 3,926 fetched) | Pregnancy or breastfeeding | 74.2% | 72.8–75.6 | 2,822 |
| | Kidney function | 67.4% | 65.9–68.9 | 2,562 |
| | Liver function | 67.2% | 65.7–68.6 | 2,554 |
| **Heart failure** (565 of 577) | Kidney function | 74.3% | 70.6–77.8 | 420 |
| | Pregnancy or breastfeeding | 61.2% | 57.2–65.2 | 346 |
| | Liver function | 44.6% | 40.6–48.7 | 252 |
| **Type 2 diabetes** (1,036 of 1,071) | Body weight or BMI | 63.7% | 60.7–66.6 | 660 |
| | Kidney function | 61.6% | 58.6–64.5 | 638 |
| | Pregnancy or breastfeeding | 59.5% | 56.4–62.4 | 616 |
| **Alzheimer's disease** (543 of 553) | Upper age limit | 72.0% | 68.1–75.6 | 391 |
| | Psychiatric history ² | 69.4% | 65.4–73.2 | 377 |
| | Substance use | 44.0% | 39.9–48.2 | 239 |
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

For lung cancer, about a third of kidney and liver exclusions give no
objective threshold, and about half of prior-cancer exclusions allow some
exceptions (usually for skin cancer or cancers treated long ago).

## 6. Note on outputs

Figures from runs before the fixes above (kidney 82%, prior cancer 51%) were
never committed and should not be cited. Cite only the current
`data/summary/` files, and only after the validation results are published
in `data/validation/`.

## Sources

- Delaye M, et al. *Cancer Medicine*. 2023;12:3172–3175. doi:10.1002/cam4.5171
- Colombijn JMT, et al. *JAMA Network Open*. 2024;7(3):e240427. doi:10.1001/jamanetworkopen.2024.0427
- Kim ES, et al. *J Clin Oncol*. 2017;35(33):3737–3744
- Jin S, Pazdur R, Sridhara R. *J Clin Oncol*. 2017;35(33):3745–3752. doi:10.1200/JCO.2017.73.4186
- US FDA. *Enhancing Participation in Clinical Trials: Eligibility Criteria, Enrollment Practices, and Trial Designs.* Guidance for Industry, Revision 1, December 2025
- Gerber DE. Clinical trials exclude too many patients. *STAT*, 2018
- ClinicalTrials.gov API v2
