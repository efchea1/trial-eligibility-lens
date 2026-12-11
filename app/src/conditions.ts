// The conditions the app shows, and what it hides or says for each.
// Shared by the React app and the build step that writes the no-JavaScript
// summary into index.html (static-summary.ts), so both rank groups the same
// way. Keep this file free of React and of imports.

export const REPO = 'https://github.com/efchea1/trial-eligibility-lens'

/** Footer line shown in the app and in the no-JavaScript summary. */
export const DISCLAIMER =
  'Independent project, not affiliated with NIH or ClinicalTrials.gov. Not medical advice.'

/** Intro under the subtitle: the app shows both sentences, the no-JavaScript summary only the first. */
export const INTRO =
  'Trial eligibility rules decide who new drugs are tested on, and who the evidence later applies to.'
export const INTRO_HOW =
  'Pick a condition to see how often its trials exclude groups like older adults or people with kidney disease, HIV or a past cancer, then open any group to read the sentences behind the number.'

/** Credit line above the footer line, followed by the links. */
export const BUILT_BY =
  'Built by Emmanuel Fle Chea, MPH, clinical data scientist and AI engineer, for the AWS Amplify Your Ideas competition'
export const AUTHOR_LINKS = [
  { label: 'GitHub', href: 'https://github.com/efchea1' },
  { label: 'LinkedIn', href: 'https://www.linkedin.com/in/emmanuel-fle-chea/' },
  { label: 'X', href: 'https://x.com/EmmanuelFleChea' },
  { label: 'Source code', href: REPO },
]

export type AccuracyInfo = {
  /** Path of the scored validation results, as written by score_validation.py. */
  file: string
  /** How the sample was drawn and labelled, shown above the table. */
  intro: string
  /** Sentences shown under the table. */
  notes: string[]
  /** Link to the full method and results. */
  more: string
}

export type Condition = {
  slug: string
  name: string
  /** Category keys not shown for this condition. */
  hidden: string[]
  /** Shown under the table. {pct:<category>} is replaced with that category's current share. */
  note?: string
  /** Set when the classifier has been checked against hand labels for this condition. */
  validation?: { headline: string; detail: string; accuracy: AccuracyInfo }
}

/** Rows that only make sense for cancer trials. */
const ONCOLOGY_ONLY = ['brain_mets', 'performance']

export const CONDITIONS: Condition[] = [
  {
    slug: 'lung-cancer',
    name: 'Lung cancer',
    hidden: [],
    validation: {
      headline: 'checked against 60 labelled lung cancer trials',
      detail:
        'On 30 trials not used for tuning, it mostly missed exclusions rather than inventing them, so these figures are more likely slightly too low than too high. See “How accurate is this?” below the table.',
      accuracy: {
        file: '/data/validation/lung-cancer.json',
        intro:
          'The classifier was checked against 30 randomly chosen lung cancer trials that were not used to tune it. Labels were drafted by Claude, and the author checked the judgement calls with AI assistance.',
        notes: [
          '30 trials is a small sample, so every range is wide. Body weight (2 trials) is barely measured, and language (no trials) is not measured.',
          'Known weakness: trials that enrol people with brain metastases can be flagged as excluding them.',
          '7 of the 30 trials were not standard lung cancer treatment trials (multi-tumour, neuroendocrine, imaging and blood-clot trials); the ClinicalTrials.gov search returns some of these, and they are counted in the figures above.',
        ],
        more: `${REPO}#6-validation`,
      },
    },
  },
  {
    slug: 'heart-failure',
    name: 'Heart failure',
    hidden: ONCOLOGY_ONLY,
    note:
      'Prior or concurrent cancer ({pct:prior_cancer}) is likely much too low for heart failure: in a blind check of 30 trials, the classifier found only 3 of 13 trials that exclude it (recall 0.23).',
    validation: {
      headline: 'checked against 30 labelled heart failure trials',
      detail:
        'On 30 randomly chosen trials, it mostly missed exclusions rather than inventing them (14 misses and 2 false flags in the groups shown), so these figures are more likely too low than too high. See “How accurate is this?” below the table.',
      accuracy: {
        file: '/data/validation/heart-failure.json',
        intro:
          "The classifier was checked against 30 randomly chosen heart failure trials. Labels were drafted by Claude in a separate chat that never saw the classifier's predictions, and the author reviewed the unsure judgement calls with that chat.",
        notes: [
          '30 trials is a small sample, so every range is wide. HIV (2 trials) and hepatitis B or C (1 trial) are barely measured.',
          'Kidney function and upper age limit were found in every trial that has them, with no false flags (precision and recall 1.00).',
          'Known weaknesses: prior cancer is usually missed (recall 0.23) when it is written without a word such as “other”, “prior” or “history of”, for example “malignant neoplasms”, “end-stage malignancy”, “cancer treatment within one year” or a named cancer such as leukaemia. A weight limit written as “Weight above 300 lbs”, “morbid obesity”, “Women of childbearing potential” and a “protocol-derived language” rule were also missed. One HIV false flag was a trial that preferentially recruits people with HIV.',
          '3 trials in the sample are not heart failure trials (dialysis patients with coronary calcification, a mechanical heart valve trial, type 1 diabetes with kidney disease) and 4 are borderline (for example people at risk of heart failure, or heart muscle damage after a heart attack); the ClinicalTrials.gov search returns them, and they are counted in the figures above.',
        ],
        more: `${REPO}#6-validation`,
      },
    },
  },
  {
    slug: 'type-2-diabetes',
    name: 'Type 2 diabetes',
    hidden: ONCOLOGY_ONLY,
    validation: {
      headline: 'checked against 30 labelled type 2 diabetes trials',
      detail:
        'On 30 randomly chosen trials, it mostly missed exclusions rather than inventing them (15 misses and 4 false flags in the groups shown), so these figures are more likely too low than too high. See “How accurate is this?” below the table.',
      accuracy: {
        file: '/data/validation/type-2-diabetes.json',
        intro:
          "The classifier was checked against 30 randomly chosen type 2 diabetes trials. Labels were drafted by Claude in a separate chat that never saw the classifier's predictions, and the author reviewed the unsure judgement calls with that chat.",
        notes: [
          '30 trials is a small sample, so every range is wide. Language (no trials) is not measured.',
          'Known weaknesses: diseases named only in a list are often missed, as are cancer written as “malignant tumors” or “neoplastic disease” (prior-cancer recall 0.58), and hepatitis or HIV written as “hepatitis A, B, or C” or “HIVAB”.',
          'Upper age limit counts a maximum age of 99 years, which usually means no limit; for type 2 diabetes this adds about 1 percentage point.',
          'Several trials in the sample are not type 2 diabetes trials (type 1 diabetes, heart failure, kidney disease); the ClinicalTrials.gov search returns them, and they are counted in the figures above.',
        ],
        more: `${REPO}#6-validation`,
      },
    },
  },
  {
    slug: 'alzheimers',
    name: "Alzheimer's disease",
    hidden: ONCOLOGY_ONLY,
    note:
      "Psychiatric history ({pct:psychiatric}) was checked on 30 labelled trials, counting only psychiatric conditions separate from Alzheimer's disease: precision 0.95 (0.75–0.99), recall 0.95 (0.75–0.99).",
    validation: {
      headline: "checked against 30 labelled Alzheimer's trials",
      detail:
        'On 30 randomly chosen trials, it mostly missed exclusions rather than inventing them (23 misses and 1 false flag in the groups shown), so these figures are more likely too low than too high. See “How accurate is this?” below the table.',
      accuracy: {
        file: '/data/validation/alzheimers.json',
        intro:
          "The classifier was checked against 30 randomly chosen Alzheimer's trials. Labels were drafted by Claude in a separate chat that never saw the classifier's predictions, and the author reviewed the unsure judgement calls with that chat.",
        notes: [
          '30 trials is a small sample, so every range is wide.',
          'Known weaknesses: language requirements and body-weight limits are often missed (recall 0.33 and 0.50), as are kidney and liver named only in a list of diseases.',
          "Some trials only refer to another study's criteria (4 of 30 here), so exclusions not written out on ClinicalTrials.gov are missed. One trial in the sample was a COVID-19 vaccine trial, which the ClinicalTrials.gov search returns; it is counted in the figures above.",
        ],
        more: `${REPO}#6-validation`,
      },
    },
  },
  {
    slug: 'depression',
    name: 'Depression',
    hidden: ONCOLOGY_ONLY,
    note:
      'Psychiatric history ({pct:psychiatric}) was checked on 30 labelled trials, counting only psychiatric conditions other than the depression itself: precision 0.96 (0.82–0.99), recall 1.00 (0.87–1.00).',
    validation: {
      headline: 'checked against 30 labelled depression trials',
      detail:
        'On 30 randomly chosen trials, it mostly missed exclusions rather than inventing them (8 misses and 2 false flags in the groups shown), so these figures are more likely too low than too high. See “How accurate is this?” below the table.',
      accuracy: {
        file: '/data/validation/depression.json',
        intro:
          "The classifier was checked against 30 randomly chosen depression trials. Labels were drafted by Claude in a separate chat that never saw the classifier's predictions, and the author reviewed the unsure judgement calls with that chat.",
        notes: [
          '30 trials is a small sample, so every range is wide. Hepatitis B or C (2 trials) and prior cancer (3 trials) are barely measured.',
          'The classifier never counted the depression itself as a psychiatric exclusion. Its one psychiatric false flag was a rule for healthy comparison subjects, which does not exclude patients.',
          'Known weaknesses: kidney and liver named only in a list of diseases are often missed (recall 0.75), as are substance rules worded as “opioid … use disorders” or “substances abuse” and a language rule worded as “as first language”. “Neuroleptic malignant syndrome”, a drug reaction, was counted as prior cancer.',
          'Two trials in the sample study bipolar depression rather than major depressive disorder; the ClinicalTrials.gov search returns them, and they are counted in the figures above.',
        ],
        more: `${REPO}#6-validation`,
      },
    },
  },
]

/** The condition's note with {pct:<category>} filled in from the data, so it stays in step. */
export function noteText(
  condition: Condition,
  categories: Record<string, { overall: { pct: number } }>,
): string | undefined {
  return condition.note?.replace(/\{pct:(\w+)\}/g, (_, key: string) => {
    const pct = categories[key]?.overall.pct
    return pct === undefined ? '?' : `${pct.toFixed(1)}%`
  })
}

type Ranked = { key: string; label: string; pct: number }

/** A condition's groups, minus hidden ones, highest share first: the order the app's table uses. */
export function rankGroups(
  condition: Condition,
  categories: Record<string, { label: string; overall: { pct: number } }>,
): Ranked[] {
  return Object.entries(categories)
    .filter(([key]) => !condition.hidden.includes(key))
    .map(([key, c]) => ({ key, label: c.label, pct: c.overall.pct }))
    .sort((a, b) => b.pct - a.pct)
}
