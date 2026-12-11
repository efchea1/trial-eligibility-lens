import { Fragment, useEffect, useState } from 'react'
import { Accuracy } from './Accuracy'
import {
  AUTHOR_LINKS,
  BUILT_BY,
  CONDITIONS,
  DISCLAIMER,
  INTRO,
  INTRO_HOW,
  noteText,
  rankGroups,
  type Condition,
} from './conditions'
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

/** The result of loading one condition's summary, tagged with the condition it belongs to. */
type Loaded = { slug: string; summary?: Summary; error?: string }

function App() {
  const [condition, setCondition] = useState<Condition>(conditionFromHash)
  const [loaded, setLoaded] = useState<Loaded | null>(null)
  // Only show data loaded for the selected condition, never the previous one's.
  const current = loaded?.slug === condition.slug ? loaded : null
  const summary = current?.summary ?? null
  const error = current?.error ?? null

  // Keep the selection in step with the URL, including back/forward.
  useEffect(() => {
    const onHash = () => setCondition(conditionFromHash())
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  useEffect(() => {
    let active = true
    const slug = condition.slug
    fetch(`/data/${slug}.json`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json() as Promise<Summary>
      })
      .then((data) => active && setLoaded({ slug, summary: data }))
      .catch((err: Error) => active && setLoaded({ slug, error: err.message }))
    return () => {
      active = false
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
        <p>
          {INTRO} {INTRO_HOW}
        </p>
      </header>

      <p className="badge" role="note">
        {condition.validation ? (
          <>
            <strong>Preliminary — {condition.validation.headline}.</strong>{' '}
            {condition.validation.detail} Use these to see patterns across trials, not as exact figures to cite.
          </>
        ) : (
          <>
            <strong>Preliminary — not yet validated.</strong> This condition has not been checked against
            hand labels. Do not cite these figures.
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
          // One key for the whole block: switching condition replaces the table and the
          // accuracy panel together (open rows reset). Keys on the children themselves
          // must differ; ResultsTable and Accuracy once shared condition.slug, and React
          // then kept old tables on the page.
          <Fragment key={condition.slug}>
            <ResultsTable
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
                info={condition.validation.accuracy}
                order={rows.map((r) => r.key)}
              />
            )}
            <p className="note">
              Scope: {summary.scope}. Source: ClinicalTrials.gov, refreshed{' '}
              <span className="nowrap">{summary.refreshed}</span>.
            </p>
          </Fragment>
        )}
      </section>

      <footer className="note">
        <p>
          {BUILT_BY}
          {AUTHOR_LINKS.map(({ label, href }) => (
            <Fragment key={label}>
              {' · '}
              <a href={href} target="_blank" rel="noopener noreferrer">
                {label}
              </a>
            </Fragment>
          ))}
        </p>
        <p>{DISCLAIMER}</p>
      </footer>
    </main>
  )
}

export default App
