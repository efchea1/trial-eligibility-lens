// Runs after `vite build`: checks that dist/index.html carries the no-JavaScript
// summary with the current figures from public/data/*.json. Exits non-zero
// (failing the build, the refresh check and the Amplify deploy) if not.
// Plain JavaScript with no app imports, so it runs on any Node version.
import { readFileSync, readdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const app = join(dirname(fileURLToPath(import.meta.url)), '..')
const html = readFileSync(join(app, 'dist/index.html'), 'utf-8')
const dataDir = join(app, 'public/data')
const problems = []
const need = (text, why) => {
  if (!html.includes(text)) problems.push(`missing ${why}: ${JSON.stringify(text)}`)
}

if (html.includes('<!--static-summary-->')) problems.push('placeholder was not replaced')
const root = html.match(/<div id="root">([\s\S]*?)<\/div>\s*<\/body>/)
if (!root || !root[1].includes('class="static-summary"')) problems.push('summary is not inside <div id="root">')

for (const file of readdirSync(dataDir).filter((f) => f.endsWith('.json'))) {
  const s = JSON.parse(readFileSync(join(dataDir, file), 'utf-8'))
  need(`${s.n_trials.toLocaleString('en-US')} trials analysed`, `${file} trial count`)
  need(s.refreshed, `${file} refreshed date`)
  need(s.scope, `${file} scope`)
}

// The headline figure, worked out here independently of the build step:
// lung cancer hides no groups, so its top group is the highest share overall.
const lung = JSON.parse(readFileSync(join(dataDir, 'lung-cancer.json'), 'utf-8'))
const top = Object.values(lung.categories).sort((a, b) => b.overall.pct - a.overall.pct)[0]
need(`${top.label} (${top.overall.pct.toFixed(1)}%)`, 'lung cancer top figure')

// Condition notes are filled in from the data, not typed by hand.
if (html.includes('{pct:')) problems.push('a condition note placeholder was not filled in')
const alz = JSON.parse(readFileSync(join(dataDir, 'alzheimers.json'), 'utf-8'))
need(`Psychiatric history (${alz.categories.psychiatric.overall.pct.toFixed(1)}%) was checked on 30 hand-labelled trials`, "Alzheimer's psychiatric note")

need('Preliminary', 'caveat')
need('60 hand-labelled lung cancer', 'lung cancer validation note')
need('30 hand-labelled Alzheimer', "Alzheimer's validation note")
need('30 hand-labelled type 2 diabetes', 'type 2 diabetes validation note')
need('Do not cite', 'caveat')
need('Independent project, not affiliated with NIH or ClinicalTrials.gov. Not medical advice.', 'disclaimer footer')
need('phase 2 or 3 (including phase 1/2 and 2/3)', 'phase scope wording')
need('https://github.com/efchea1/trial-eligibility-lens', 'repo link')
need('#6-validation', 'README section 6 link')
for (const tag of ['name="description"', 'property="og:title"', 'property="og:description"',
  'property="og:url"', 'property="og:type"', 'name="twitter:card"']) need(tag, 'meta tag')

if (problems.length) {
  console.error('check-static-summary: FAILED\n  ' + problems.join('\n  '))
  process.exit(1)
}
console.log(`check-static-summary: ok (lung cancer top: ${top.label} ${top.overall.pct.toFixed(1)}%)`)
