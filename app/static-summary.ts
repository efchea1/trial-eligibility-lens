// Build step: writes a plain-HTML summary of the current figures into
// index.html, inside <div id="root">, for readers without JavaScript (link
// previews, crawlers, AI tools). React replaces it when the app starts.
// The figures come from public/data/*.json at build time, so the summary stays
// in step with the data: the summaries, the validation scores
// (public/data/validation/) and the example sentences (public/data/examples/).
// scripts/check-static-summary.mjs checks the built page.
import { existsSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import type { Plugin } from 'vite'
import { AUTHOR_LINKS, BUILT_BY, CONDITIONS, DISCLAIMER, INTRO, REPO, noteText, rankGroups } from './src/conditions.ts'

type Summary = {
  n_trials: number
  refreshed: string
  scope: string
  categories: Record<string, { label: string; overall: { pct: number } }>
}

/** One category in a validation results file, as written by score_validation.py. */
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

type Examples = {
  data_date: string
  categories: Record<string, { nct_id: string; title?: string; sentence: string }[]>
}

/** How many example sentences to show per condition, and the longest sentence shown. */
const N_EXAMPLES = 2
const MAX_SENTENCE = 240

export const PLACEHOLDER = '<!--static-summary-->'

const esc = (s: string) =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

/** GitHub's anchor for a README heading such as "## 5. What I found (…)". */
function githubSlug(heading: string): string {
  return heading
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s-]/gu, '')
    .trim()
    .replace(/\s/g, '-')
}

/** "0.95 (0.75–0.99)", or "–" when there is nothing to measure. Same format as the app's panel. */
const score = (x: number | null, ci: [number, number] | null) =>
  x === null || ci === null ? '–' : `${x.toFixed(2)} (${ci[0].toFixed(2)}–${ci[1].toFixed(2)})`

const truncate = (s: string, n: number) => (s.length <= n ? s : `${s.slice(0, n - 1).trimEnd()}…`)

/** Link to a numbered README section; the repo README if the heading is not found. */
function sectionLink(readme: string | null, n: number): string {
  const m = readme?.match(new RegExp(`^## (${n}\\. .+)$`, 'm'))
  return m ? `${REPO}#${githubSlug(m[1])}` : `${REPO}#readme`
}

export function renderSummary(dataDir: string, readmePath: string): string {
  const readme = existsSync(readmePath) ? readFileSync(readmePath, 'utf-8') : null
  const summaries = CONDITIONS.map((c) => ({
    c,
    s: JSON.parse(readFileSync(resolve(dataDir, `${c.slug}.json`), 'utf-8')) as Summary,
  }))
  const validated = CONDITIONS.filter((c) => c.validation)
  const dates = [...new Set(summaries.map(({ s }) => s.refreshed))].sort().join(', ')
  const scope = summaries[0].s.scope

  const items = summaries
    .map(({ c, s }) => {
      const groups = rankGroups(c, s.categories)
        .map((g) => `${esc(g.label)} (${g.pct.toFixed(1)}%)`)
        .join(', ')
      const note = noteText(c, s.categories)
      // The app banner's validation sentence, without its pointer to the panel ("See “How accurate…").
      const checkedOn = c.validation?.detail.split(' See “')[0]
      return `<li><strong>${esc(c.name)}</strong>: ${s.n_trials.toLocaleString('en-US')} trials analysed. Groups excluded: ${groups}.${checkedOn ? ` ${esc(checkedOn)}` : ''}${note ? ` <em>Note:</em> ${esc(note)}` : ''}</li>`
    })
    .join('\n          ')

  const checked = validated
    .map((c) => `${esc(c.name)} figures: ${esc(c.validation!.headline)}`)
    .join('; ')

  // Precision and recall for each validated condition, from the same file the app's
  // "How accurate is this?" panel reads, in the app's row order.
  const accuracy = summaries
    .filter(({ c }) => c.validation)
    .map(({ c, s }) => {
      const info = c.validation!.accuracy
      const scores = JSON.parse(
        readFileSync(resolve(dataDir, info.file.replace(/^\/data\//, '')), 'utf-8'),
      ) as Record<string, Score>
      const rows = rankGroups(c, s.categories)
        .filter((g) => scores[g.key])
        .map((g) => {
          const r = scores[g.key]
          return `<tr><th scope="row">${esc(r.label)}</th><td class="num">${r.tp + r.fn} of ${r.n_labelled}</td><td class="num">${score(r.precision, r.precision_ci95)}</td><td class="num">${score(r.recall, r.recall_ci95)}</td></tr>`
        })
        .join('\n              ')
      return `<h3>${esc(c.name)}</h3>
        <p class="note">${esc(info.intro)}</p>
        <table>
          <thead><tr><th scope="col">Excluded group</th><th scope="col" class="num">Trials excluding (labels)</th><th scope="col" class="num">Precision (95% range)</th><th scope="col" class="num">Recall (95% range)</th></tr></thead>
          <tbody>
              ${rows}
          </tbody>
        </table>`
    })
    .join('\n        ')

  // A few example sentences per condition, from the examples files the app shows when a
  // group is opened: the highest-ranked shown group whose examples are criteria text
  // (not just the registry's maximum-age field). Sentences that start mid-sentence ("…")
  // are skipped in favour of the next ones in the file.
  const exampleItems = summaries
    .map(({ c, s }) => {
      const path = resolve(dataDir, 'examples', `${c.slug}.json`)
      if (!existsSync(path)) return ''
      const ex = JSON.parse(readFileSync(path, 'utf-8')) as Examples
      const group = rankGroups(c, s.categories).find((g) =>
        (ex.categories[g.key] ?? []).some((e) => !e.sentence.startsWith('Maximum age (registry field)')),
      )
      if (!group) return ''
      const list = ex.categories[group.key]
        .filter((e) => !e.sentence.startsWith('Maximum age (registry field)'))
        .filter((e) => !e.sentence.startsWith('…'))
        .slice(0, N_EXAMPLES)
        .map(
          (e) =>
            `<li>“${esc(truncate(e.sentence, MAX_SENTENCE))}” (<a href="https://clinicaltrials.gov/study/${esc(e.nct_id)}">${esc(e.nct_id)}</a>)</li>`,
        )
        .join('')
      return `<li><strong>${esc(c.name)}</strong> (${esc(group.label)}):<ul>${list}</ul></li>`
    })
    .filter(Boolean)
    .join('\n          ')
  const exampleDates = [
    ...new Set(
      CONDITIONS.map((c) => resolve(dataDir, 'examples', `${c.slug}.json`))
        .filter((p) => existsSync(p))
        .map((p) => (JSON.parse(readFileSync(p, 'utf-8')) as Examples).data_date),
    ),
  ]
    .sort()
    .join(', ')

  const authorLinks = AUTHOR_LINKS.map(
    ({ label, href }) => ` · <a href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>`,
  ).join('')

  return `<main class="static-summary">
        <h1>LeftOut</h1>
        <p class="tagline">LeftOut shows how often clinical trial eligibility criteria exclude common groups of patients, such as people with kidney disease, HIV or a past cancer, using trials registered on ClinicalTrials.gov.</p>
        <p>${esc(INTRO)}</p>
        <p class="badge"><strong>Preliminary.</strong> ${checked}. Use these to see patterns across trials, not as exact figures to cite.</p>
        <p>The interactive version (with JavaScript) adds, for each group, breakdowns by phase, lead sponsor, start date and recruiting status, and example sentences from the criteria.</p>
        <h2>Groups excluded, by condition</h2>
        <ul>
          ${items}
        </ul>
        <p class="note">Scope: ${esc(scope)}. Source: ClinicalTrials.gov, refreshed <span class="nowrap">${esc(dates)}</span>.</p>
        <h2>How accurate is this?</h2>
        <p class="note">Precision: of the trials flagged as excluding a group, the share that really do. Recall: of the trials that really exclude a group, the share flagged. Ranges are 95%.</p>
        ${accuracy}
        <h2>Example sentences</h2>
        <p class="note">Found automatically, so some may be mistakes. Chosen at random from the ${esc(exampleDates)} data, from each condition’s most often excluded group that has criteria sentences.</p>
        <ul>
          ${exampleItems}
        </ul>
        <p class="note">Code and method: <a href="${REPO}">GitHub repository</a> · <a href="${sectionLink(readme, 5)}">README section 5 (what I found)</a> · <a href="${sectionLink(readme, 6)}">README section 6 (validation)</a>. Turn on JavaScript for the interactive version.</p>
        <footer class="note">
          <p>${esc(BUILT_BY)}${authorLinks}</p>
          <p>${esc(DISCLAIMER)}</p>
        </footer>
      </main>`
}

export function staticSummary(): Plugin {
  let root = process.cwd()
  return {
    name: 'leftout-static-summary',
    configResolved(config) {
      root = config.root
    },
    transformIndexHtml(html) {
      if (!html.includes(PLACEHOLDER)) {
        throw new Error(`index.html is missing ${PLACEHOLDER}`)
      }
      return html.replace(
        PLACEHOLDER,
        renderSummary(resolve(root, 'public/data'), resolve(root, '../README.md')),
      )
    },
  }
}
