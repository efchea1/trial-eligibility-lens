import { useState } from 'react'

type Score = {
  label: string
  n_labelled: number
  tp: number
  fn: number
  precision: number | null
  precision_ci95: [number, number] | null
  recall: number | null
  recall_ci95: [number, number] | null
}

export type AccuracyInfo = {
  /** Path of the scored validation results, as written by score_validation.py. */
  file: string
  /** Sentences shown under the table. */
  notes: string[]
  /** Link to the full method and results. */
  more: string
}

const fmt = (x: number | null, ci: [number, number] | null) =>
  x === null || ci === null ? (
    '–'
  ) : (
    <>
      {x.toFixed(2)} <span className="ci">({ci[0].toFixed(2)}–{ci[1].toFixed(2)})</span>
    </>
  )

/** "How accurate is this?": loads the validation file the first time it is opened. */
export function Accuracy({ info, order }: { info: AccuracyInfo; order: string[] }) {
  const [scores, setScores] = useState<Record<string, Score> | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = (open: boolean) => {
    if (!open || scores || error) return
    fetch(info.file)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json() as Promise<Record<string, Score>>
      })
      .then(setScores)
      .catch((err: Error) => setError(err.message))
  }

  return (
    <details className="accuracy" onToggle={(e) => load(e.currentTarget.open)}>
      <summary>How accurate is this?</summary>
      <p>
        The classifier was checked against 30 randomly chosen lung cancer trials that were not
        used to tune it. Labels were drafted by Claude, and the author checked the judgement
        calls with AI assistance. <strong>Precision</strong>: of the trials flagged as excluding a group, the share
        that really do. <strong>Recall</strong>: of the trials that really exclude a group, the
        share flagged. Ranges are 95%.
      </p>
      {error && <p className="error">Could not load the accuracy data ({error}).</p>}
      {!scores && !error && <p>Loading…</p>}
      {scores && (
        <table>
          <thead>
            <tr>
              <th scope="col">Excluded group</th>
              <th scope="col" className="num">
                Trials excluding (hand labels)
              </th>
              <th scope="col" className="num">Precision</th>
              <th scope="col" className="num">Recall</th>
            </tr>
          </thead>
          <tbody>
            {order
              .filter((key) => scores[key])
              .map((key) => {
                const s = scores[key]
                return (
                  <tr key={key}>
                    <th scope="row">{s.label}</th>
                    <td className="num">
                      {s.tp + s.fn} of {s.n_labelled}
                    </td>
                    <td className="num">{fmt(s.precision, s.precision_ci95)}</td>
                    <td className="num">{fmt(s.recall, s.recall_ci95)}</td>
                  </tr>
                )
              })}
          </tbody>
        </table>
      )}
      <ul className="note">
        {info.notes.map((n) => (
          <li key={n}>{n}</li>
        ))}
        <li>
          Method, the trial-by-trial mistakes and the earlier sample:{' '}
          <a href={info.more}>README section 6</a>.
        </li>
      </ul>
    </details>
  )
}
