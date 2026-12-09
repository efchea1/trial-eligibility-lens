// The conditions the app shows, and what it hides or says for each.
// Shared by the React app and the build step that writes the no-JavaScript
// summary into index.html (static-summary.ts), so both rank groups the same
// way. Keep this file free of React and of imports.

export const REPO = 'https://github.com/efchea1/trial-eligibility-lens'

export type AccuracyInfo = {
  /** Path of the scored validation results, as written by score_validation.py. */
  file: string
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
      headline: 'checked against 60 hand-labelled lung cancer trials',
      detail:
        'On 30 trials not used for tuning, it mostly missed exclusions rather than inventing them, so these figures are more likely slightly too low than too high. See “How accurate is this?” below the table.',
      accuracy: {
        file: '/data/validation/lung-cancer.json',
        notes: [
          '30 trials is a small sample, so every range is wide. Body weight (2 trials) is barely measured, and language (no trials) is not measured.',
          'Known weakness: trials that enrol people with brain metastases can be flagged as excluding them.',
          '7 of the 30 trials were not standard lung cancer treatment trials (multi-tumour, neuroendocrine, imaging and blood-clot trials); the ClinicalTrials.gov search returns some of these, and they are counted in the figures above.',
        ],
        more: `${REPO}#6-validation`,
      },
    },
  },
  { slug: 'heart-failure', name: 'Heart failure', hidden: ONCOLOGY_ONLY },
  { slug: 'type-2-diabetes', name: 'Type 2 diabetes', hidden: ONCOLOGY_ONLY },
  {
    slug: 'alzheimers',
    name: "Alzheimer's disease",
    hidden: ONCOLOGY_ONLY,
    note:
      'The psychiatric history figure ({pct:psychiatric}) is under review. The classifier cannot yet tell apart psychiatric rules that relate to the disease being studied from rules that exclude people with a separate psychiatric condition.',
  },
  {
    slug: 'depression',
    name: 'Depression',
    hidden: [...ONCOLOGY_ONLY, 'psychiatric'],
    note:
      'Psychiatric history is not shown for depression. In these trials, psychiatric rules mix two things the classifier cannot yet tell apart: rules that define who the trial is for, and rules that exclude people with other conditions such as bipolar disorder or psychosis.',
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
