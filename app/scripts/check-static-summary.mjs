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
  // Every group is listed, not just the top three: HIV is outside the top three for
  // every condition, so look for its figure in this condition's own line.
  const hiv = `${s.categories.hiv.label} (${s.categories.hiv.overall.pct.toFixed(1)}%)`
  const line = html.split('\n').find((l) => l.includes(`: ${s.n_trials.toLocaleString('en-US')} trials analysed. Groups excluded:`))
  if (!line?.includes(hiv)) problems.push(`missing ${file} HIV figure: ${JSON.stringify(hiv)}`)
}

// The headline figure, worked out here independently of the build step:
// lung cancer hides no groups, so its top group is the highest share overall.
const lung = JSON.parse(readFileSync(join(dataDir, 'lung-cancer.json'), 'utf-8'))
const top = Object.values(lung.categories).sort((a, b) => b.overall.pct - a.overall.pct)[0]
need(`${top.label} (${top.overall.pct.toFixed(1)}%)`, 'lung cancer top figure')

// Condition notes are filled in from the data, not typed by hand.
if (html.includes('{pct:')) problems.push('a condition note placeholder was not filled in')
const alz = JSON.parse(readFileSync(join(dataDir, 'alzheimers.json'), 'utf-8'))
need(`Psychiatric history (${alz.categories.psychiatric.overall.pct.toFixed(1)}%) was checked on 30 labelled trials`, "Alzheimer's psychiatric note")
const dep = JSON.parse(readFileSync(join(dataDir, 'depression.json'), 'utf-8'))
need(`Psychiatric history (${dep.categories.psychiatric.overall.pct.toFixed(1)}%) was checked on 30 labelled trials, counting only psychiatric conditions other than the depression itself`, 'depression psychiatric note')
const hf = JSON.parse(readFileSync(join(dataDir, 'heart-failure.json'), 'utf-8'))
need(`Prior or concurrent cancer (${hf.categories.prior_cancer.overall.pct.toFixed(1)}%) is likely much too low for heart failure: in a blind check of 30 trials, the classifier found only 3 of 13 trials that exclude it (recall 0.23).`, 'heart failure prior-cancer note')

// What the interactive version adds, and the accuracy tables and example sentences.
need('The interactive version (with JavaScript) adds', 'interactive-version sentence')
need('<h2>How accurate is this?</h2>', 'accuracy heading')
const fmt = (x, ci) => (x === null || ci === null ? '–' : `${x.toFixed(2)} (${ci[0].toFixed(2)}–${ci[1].toFixed(2)})`)
const validationDir = join(dataDir, 'validation')
for (const file of readdirSync(validationDir).filter((f) => f.endsWith('.json'))) {
  const k = JSON.parse(readFileSync(join(validationDir, file), 'utf-8')).kidney
  need(`<th scope="row">${k.label}</th><td class="num">${k.tp + k.fn} of ${k.n_labelled}</td>` +
    `<td class="num">${fmt(k.precision, k.precision_ci95)}</td><td class="num">${fmt(k.recall, k.recall_ci95)}</td>`,
    `validation/${file} kidney row`)
}
need('<h2>Example sentences</h2>', 'examples heading')
need('Found automatically, so some may be mistakes', 'examples caveat')
const examplesDir = join(dataDir, 'examples')
for (const file of readdirSync(examplesDir).filter((f) => f.endsWith('.json'))) {
  const ids = Object.values(JSON.parse(readFileSync(join(examplesDir, file), 'utf-8')).categories)
    .flat()
    .map((e) => e.nct_id)
  if (!ids.some((id) => html.includes(`https://clinicaltrials.gov/study/${id}"`)))
    problems.push(`missing an example sentence from examples/${file}`)
}

need('Preliminary', 'caveat')
need('60 labelled lung cancer', 'lung cancer validation note')
need('30 labelled Alzheimer', "Alzheimer's validation note")
need('30 labelled type 2 diabetes', 'type 2 diabetes validation note')
need('30 labelled depression', 'depression validation note')
need('30 labelled heart failure', 'heart failure validation note')
if (html.includes('not yet validated')) problems.push('a condition is still shown as not yet validated')
need('Use these to see patterns across trials, not as exact figures to cite.', 'caveat')
need('Trial eligibility rules decide who new drugs are tested on, and who the evidence later applies to.', 'intro sentence')
if (html.includes('hand-labelled')) problems.push('"hand-labelled" should read "labelled"')
need('Built by Emmanuel Fle Chea, MPH', 'credit line')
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
