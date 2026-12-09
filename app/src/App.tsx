import { useEffect, useState } from 'react'

type Estimate = { k: number; n: number; pct: number; ci95: [number, number] }

type Summary = {
  condition: string
  n_trials: number
  refreshed: string
  scope: string
  categories: Record<string, { label: string; overall: Estimate }>
}

const DATA_URL = '/data/lung-cancer.json'

function App() {
  const [summary, setSummary] = useState<Summary | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetch(DATA_URL)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json() as Promise<Summary>
      })
      .then(setSummary)
      .catch((err: Error) => setError(err.message))
  }, [])

  const rows = summary
    ? Object.entries(summary.categories)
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
        <strong>Preliminary — not yet validated.</strong> These figures come from an
        automated classifier whose accuracy has not been checked yet. Do not cite them.
      </p>

      {error && <p className="error">Could not load the data ({error}).</p>}
      {!summary && !error && <p>Loading…</p>}

      {summary && (
        <section>
          <h2>Lung cancer trials</h2>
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
          <p className="note">
            Scope: {summary.scope}. Source: ClinicalTrials.gov, refreshed {summary.refreshed}.
          </p>
        </section>
      )}
    </main>
  )
}

export default App
