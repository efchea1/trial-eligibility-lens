import { useEffect, useState } from 'react'
import { Accuracy } from './Accuracy'
import { CONDITIONS, DISCLAIMER, noteText, rankGroups, type Condition } from './conditions'
import { ResultsTable, type Category, type Row } from './ResultsTable'

type Summary = {
  condition: string
  n_trials: number
  refreshed: string
  scope: string
  categories: Record<string, Category>
}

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

  const rows: Row[] = summary
    ? rankGroups(condition, summary.categories).map(({ key }) => ({
        key,
        label: summary.categories[key].label,
        ...summary.categories[key].overall,
      }))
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
            <strong>Preliminary — not yet validated.</strong> Only lung cancer,
            Alzheimer's disease and type 2 diabetes have been checked against hand labels so far. Do not cite these figures.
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
            <ResultsTable
              key={condition.slug}
              slug={condition.slug}
              nTrials={summary.n_trials}
              rows={rows}
              categories={summary.categories}
            />
            {condition.note && (
              <p className="note condition-note">{noteText(condition, summary.categories)}</p>
            )}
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

      <footer className="note">{DISCLAIMER}</footer>
    </main>
  )
}

export default App
