// Build step: writes a plain-HTML summary of the current figures into
// index.html, inside <div id="root">, for readers without JavaScript (link
// previews, crawlers, AI tools). React replaces it when the app starts.
// The figures come from public/data/*.json at build time, so the summary stays
// in step with the data; scripts/check-static-summary.ts checks the built page.
import { existsSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import type { Plugin } from 'vite'
import { CONDITIONS, DISCLAIMER, REPO, noteText, rankGroups } from './src/conditions.ts'

type Summary = {
  n_trials: number
  refreshed: string
  scope: string
  categories: Record<string, { label: string; overall: { pct: number } }>
}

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
      const top = rankGroups(c, s.categories)
        .slice(0, 3)
        .map((g) => `${esc(g.label)} (${g.pct.toFixed(1)}%)`)
        .join(', ')
      const note = noteText(c, s.categories)
      return `<li><strong>${esc(c.name)}</strong>: ${s.n_trials.toLocaleString('en-US')} trials analysed. Most often excluded: ${top}.${note ? ` <em>Note:</em> ${esc(note)}` : ''}</li>`
    })
    .join('\n          ')

  const checked = validated
    .map((c) => `${esc(c.name)} figures: ${esc(c.validation!.headline)}`)
    .join('; ')

  return `<main class="static-summary">
        <h1>LeftOut</h1>
        <p class="tagline">LeftOut shows how often clinical trial eligibility criteria exclude common groups of patients, such as people with kidney disease, HIV or a past cancer, using trials registered on ClinicalTrials.gov.</p>
        <p class="badge"><strong>Preliminary.</strong> ${checked}; the other conditions have not been validated. Do not cite these figures yet.</p>
        <h2>Groups most often excluded, by condition</h2>
        <ul>
          ${items}
        </ul>
        <p class="note">Scope: ${esc(scope)}. Source: ClinicalTrials.gov, refreshed <span class="nowrap">${esc(dates)}</span>.</p>
        <p class="note">Code and method: <a href="${REPO}">GitHub repository</a> · <a href="${sectionLink(readme, 5)}">README section 5 (what I found)</a> · <a href="${sectionLink(readme, 6)}">README section 6 (validation)</a>. Turn on JavaScript for the interactive version.</p>
        <footer class="note">${esc(DISCLAIMER)}</footer>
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
