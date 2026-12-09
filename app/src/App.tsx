import { useEffect, useState } from 'react'
import { Accuracy, type AccuracyInfo } from './Accuracy'

type Estimate = { k: number; n: number; pct: number; ci95: [number, number] }

type Summary = {
  condition: string
  n_trials: number
  refreshed: string
  scope: string
  categories: Record<string, { label: string; overall: Estimate }>
}

type Condition = {
  slug: string
  name: string
  /** Category keys not shown for this condition. */
  hidden: string[]
  note?: string
  /** Set when the classifier has been checked against hand labels for this condition. */
  validation?: { headline: string; detail: string; accuracy: AccuracyInfo }
}

/** Rows that only make sense for cancer trials. */
const ONCOLOGY_ONLY = ['brain_mets', 'performance']

const CONDITIONS: Condition[] = [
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
        more: 'https://github.com/efchea1/trial-eligibility-lens#6-validation',
      },
    },
  },
  { slug: 'heart-failure', name: 'Heart failure', hidden: ONCOLOGY_ONLY },
  { slug: 'type-2-diabetes', name: 'Type 2 diabetes', hidden: ONCOLOGY_ONLY },
  { slug: 'alzheimers', name: "Alzheimer's disease", hidden: ONCOLOGY_ONLY },
  {
    slug: 'depression',
    name: 'Depression',
    hidden: [...ONCOLOGY_ONLY, 'psychiatric'],
    note:
      'Psychiatric history is not shown for depression. In these trials, psychiatric rules mix two things the classifier cannot yet tell apart: rules that define who the trial is for, and rules that exclude people with other conditions such as bipolar disorder or psychosis.',
  },
]

function conditionFromHash(): Condition {
  const slug = window.location.hash.replace(/^#/, '')
  return CONDITIONS.find((c) => c.slug === slug) ?? CONDITIONS[0]
}

function App() {
  const [condition, setCondition] = useState<Condition>(conditionFromHash)
  const [summary, setSummary] = useState<Summary | null>(null)
  const [error, setError] = useState<string | null>(null)

  // Keep the selection in step with the URL, including back/forward.
  useEffect(() => {
    const onHash = () => setCondition(conditionFromHash())
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  useEffect(() => {
    let current = true
    setSummary(null)
    setError(null)
    fetch(`/data/${condition.slug}.json`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json() as Promise<Summary>
      })
      .then((data) => current && setSummary(data))
      .catch((err: Error) => current && setError(err.message))
    return () => {
      current = false
    }
  }, [condition])

  const choose = (slug: string) => {
    window.location.hash = slug
  }

  const rows = summary
    ? Object.entries(summary.categories)
        .filter(([key]) => !condition.hidden.includes(key))
        .map(([key, c]) => ({ key, label: c.label, ...c.overall }))
        .sort((a, b) => b.pct - a.pct)
    : []

  return (
    <main>
      <header>
        <h1>LeftOut</h1>
        <p className="tagline">
          How often clinical trial eligibility criteria exclude common groups of patients.
        </p>
      </header>

      <p className="badge" role="note">
        {condition.validation ? (
          <>
            <strong>Preliminary — {condition.validation.headline}.</strong>{' '}
            {condition.validation.detail} Do not cite these figures yet.
          </>
        ) : (
          <>
            <strong>Preliminary — not yet validated.</strong> Only lung cancer has been
            checked against hand labels so far. Do not cite these figures.
          </>
        )}
      </p>

      <div className="picker">
        <label htmlFor="condition">Condition</label>
        <select
          id="condition"
          value={condition.slug}
          onChange={(e) => choose(e.target.value)}
        >
          {CONDITIONS.map((c) => (
            <option key={c.slug} value={c.slug}>
              {c.name}
            </option>
          ))}
        </select>
      </div>

      <section aria-live="polite">
        <h2>{condition.name} trials</h2>

        {error && <p className="error">Could not load the data ({error}).</p>}
        {!summary && !error && <p>Loading…</p>}

        {summary && (
          <>
            <table>
              <caption>
                Share of {summary.n_trials.toLocaleString()} trials that exclude each group
              </caption>
              <thead>
                <tr>
                  <th scope="col">Excluded group</th>
                  <th scope="col" className="num">Trials excluding</th>
                  <th scope="col" className="num">95% CI</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.key}>
                    <th scope="row">{r.label}</th>
                    <td className="num">{r.pct.toFixed(1)}%</td>
                    <td className="num ci">
                      {r.ci95[0].toFixed(1)}–{r.ci95[1].toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {condition.note && <p className="note condition-note">{condition.note}</p>}
            {condition.validation && (
              <Accuracy
                key={condition.slug}
                info={condition.validation.accuracy}
                order={rows.map((r) => r.key)}
              />
            )}
            <p className="note">
              Scope: {summary.scope}. Source: ClinicalTrials.gov, refreshed{' '}
              <span className="nowrap">{summary.refreshed}</span>.
            </p>
          </>
        )}
      </section>
    </main>
  )
}

export default App
