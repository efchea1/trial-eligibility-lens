import { useRef, useState } from 'react'

export type Estimate = { k: number; n: number; pct: number; ci95: [number, number] }

export type Category = {
  label: string
  overall: Estimate
  by_phase?: Record<string, Estimate>
  by_sponsor_class?: Record<string, Estimate>
  by_start_period?: Record<string, Estimate>
  by_status_group?: Record<string, Estimate>
}

export type Row = { key: string; label: string } & Estimate

type Example = { nct_id: string; title: string; sentence: string }
type Examples = { data_date: string; categories: Record<string, Example[]> }

/** The breakdowns in the summary file, with labels that say what each group includes. */
const BREAKDOWNS: {
  key: keyof Category
  title: string
  /** Shown under the title. */
  note?: string
  names?: Record<string, string>
}[] = [
  {
    key: 'by_phase',
    title: 'By phase',
    note: 'Phase 1/2 trials are counted under Phase 2, and phase 2/3 under Phase 3.',
  },
  { key: 'by_sponsor_class', title: 'By lead sponsor' },
  {
    key: 'by_start_period',
    title: 'By start date',
    names: { '2024+': '2024 or later (incl. planned starts)' },
  },
  {
    key: 'by_status_group',
    title: 'By recruiting status',
    names: {
      Recruiting: 'Recruiting (incl. not yet recruiting, by invitation)',
      'Completed or closed': 'Completed or closed (incl. withdrawn, terminated, suspended, unknown)',
    },
  },
]

const ci = (e: Estimate) => `${e.ci95[0].toFixed(1)}–${e.ci95[1].toFixed(1)}%`

function Breakdowns({ cat }: { cat: Category }) {
  return (
    <>
      <div className="breakdowns">
        {BREAKDOWNS.map(({ key, title, note, names }) => {
          const groups = cat[key] as Record<string, Estimate> | undefined
          if (!groups) return null
          return (
            <table key={key} className="mini">
              <caption>
                {title}
                {note && <span className="caption-note">{note}</span>}
              </caption>
              <thead>
                <tr>
                  <th scope="col">Group</th>
                  <th scope="col" className="num">Share</th>
                  <th scope="col" className="num">95% CI</th>
                  <th scope="col" className="num">Trials</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(groups).map(([g, e]) => (
                  <tr key={g}>
                    <th scope="row">{names?.[g] ?? g}</th>
                    <td className="num">{e.pct === null ? '–' : `${e.pct.toFixed(1)}%`}</td>
                    <td className="num ci">{e.n ? ci(e) : '–'}</td>
                    <td className="num ci">{e.n.toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )
        })}
      </div>
      <p className="note breakdown-note">
        Differences can reflect how criteria are written on ClinicalTrials.gov, not only who is
        excluded. For example, “adequate organ function” that names no organ is not counted as a
        kidney or liver exclusion.
      </p>
    </>
  )
}

function ExampleList({ examples, catKey }: { examples: Examples; catKey: string }) {
  const list = examples.categories[catKey] ?? []
  return (
    <div className="examples">
      <h3>Example sentences</h3>
      <p className="note">
        Examples from the {examples.data_date} data, chosen at random; found automatically, some
        may be mistakes.
      </p>
      {list.length === 0 ? (
        <p className="note">No trials flagged.</p>
      ) : (
        <ul>
          {list.map((ex) => (
            <li key={ex.nct_id}>
              <blockquote>{ex.sentence}</blockquote>
              <a href={`https://clinicaltrials.gov/study/${ex.nct_id}`}>{ex.nct_id}</a>
              {ex.title && <span className="ci"> · {ex.title}</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

/**
 * The main table. Each group can be opened to show its breakdowns (already in the summary)
 * and example sentences, which are fetched from examples/{slug}.json the first time any
 * group is opened.
 */
export function ResultsTable({
  slug,
  nTrials,
  rows,
  categories,
}: {
  slug: string
  nTrials: number
  rows: Row[]
  categories: Record<string, Category>
}) {
  const [open, setOpen] = useState<Set<string>>(new Set())
  const [examples, setExamples] = useState<Examples | null>(null)
  const [exError, setExError] = useState<string | null>(null)
  const requested = useRef(false)

  const toggle = (key: string) => {
    setOpen((prev) => {
      const next = new Set(prev)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })
    if (!requested.current) {
      requested.current = true
      fetch(`/data/examples/${slug}.json`)
        .then((res) => {
          if (!res.ok) throw new Error(`HTTP ${res.status}`)
          return res.json() as Promise<Examples>
        })
        .then(setExamples)
        .catch((err: Error) => setExError(err.message))
    }
  }

  return (
    <table className="results">
      <caption>
        Share of {nTrials.toLocaleString()} trials that exclude each group. Open a group for
        breakdowns and example sentences.
      </caption>
      <thead>
        <tr>
          <th scope="col">Excluded group</th>
          <th scope="col" className="num">Trials excluding</th>
          <th scope="col" className="num">95% CI</th>
        </tr>
      </thead>
      {rows.map((r) => {
        const isOpen = open.has(r.key)
        return (
          <tbody key={r.key} className={isOpen ? 'open' : undefined}>
            <tr>
              <th scope="row">
                <button
                  type="button"
                  className="toggle"
                  aria-expanded={isOpen}
                  aria-controls={`detail-${r.key}`}
                  onClick={() => toggle(r.key)}
                >
                  <span aria-hidden="true" className="chev">
                    {isOpen ? '▾' : '▸'}
                  </span>
                  {r.label}
                </button>
              </th>
              <td className="num">{r.pct.toFixed(1)}%</td>
              <td className="num ci">{ci(r)}</td>
            </tr>
            {isOpen && (
              <tr id={`detail-${r.key}`} className="detail">
                <td colSpan={3}>
                  <Breakdowns cat={categories[r.key]} />
                  {exError && <p className="error">Could not load the examples ({exError}).</p>}
                  {!examples && !exError && <p className="note">Loading examples…</p>}
                  {examples && <ExampleList examples={examples} catKey={r.key} />}
                </td>
              </tr>
            )}
          </tbody>
        )
      })}
    </table>
  )
}
