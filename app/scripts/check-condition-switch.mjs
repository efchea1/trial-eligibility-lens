// Browser check for switching condition: run `npm run build`, then `npm run check:switch`.
// Serves dist/ with vite preview (closed again at the end), drives headless Chrome over the
// DevTools protocol, opens rows and switches condition several times, and fails if more than
// one results table is on the page, if open rows survive a switch, or if React logs errors
// (e.g. duplicate keys). Needs Chrome or Edge: set CHROME_PATH if it is not found.
// Not part of `npm run build`, because the deploy machine may have no browser.
import { spawn } from 'node:child_process'
import { existsSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { preview } from 'vite'

const app = join(dirname(fileURLToPath(import.meta.url)), '..')
const browser = [
  process.env.CHROME_PATH,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
  '/usr/bin/chromium-browser',
].find((p) => p && existsSync(p))
if (!browser) {
  console.error('check-condition-switch: no Chrome or Edge found; set CHROME_PATH')
  process.exit(1)
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const server = await preview({ root: app, logLevel: 'silent', preview: { port: 4174, strictPort: false } })
const base = server.resolvedUrls.local[0].replace(/\/$/, '')
const profile = mkdtempSync(join(tmpdir(), 'leftout-check-'))
const debugPort = 9335
const chrome = spawn(browser, ['--headless=new', `--remote-debugging-port=${debugPort}`,
  `--user-data-dir=${profile}`, '--no-first-run', 'about:blank'], { stdio: 'ignore' })

const problems = []
try {
  let target
  for (let i = 0; i < 50 && !target; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${debugPort}/json`)).json()
      target = list.find((t) => t.type === 'page')
    } catch {
      await sleep(200)
    }
  }
  if (!target) throw new Error('browser did not start')
  const ws = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((r) => ws.addEventListener('open', r))
  let id = 0
  const pending = new Map()
  ws.addEventListener('message', (e) => {
    const m = JSON.parse(e.data)
    if (m.id && pending.has(m.id)) {
      pending.get(m.id)(m)
      pending.delete(m.id)
    }
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error')
      problems.push(`console error: ${m.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 200)}`)
    if (m.method === 'Runtime.exceptionThrown')
      problems.push(`exception: ${m.params.exceptionDetails.exception?.description?.slice(0, 200)}`)
  })
  const send = (method, params = {}) =>
    new Promise((res, rej) => {
      const i = ++id
      pending.set(i, (m) => (m.error ? rej(new Error(`${method}: ${m.error.message}`)) : res(m.result)))
      ws.send(JSON.stringify({ id: i, method, params }))
    })
  const js = async (expression) =>
    (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result.value
  const waitFor = async (expression, what) => {
    for (let i = 0; i < 100; i++) {
      if (await js(expression)) return
      await sleep(100)
    }
    throw new Error(`timed out waiting for ${what}`)
  }
  const tables = () => js(`[...document.querySelectorAll('table.results > caption')].map((c) => c.textContent)`)
  const openRows = () => js(`document.querySelectorAll('table.results tbody.open').length`)

  await send('Runtime.enable')
  await send('Page.enable')
  const sequence = ['alzheimers', 'type-2-diabetes', 'lung-cancer', 'heart-failure', 'alzheimers', 'depression', 'lung-cancer']
  await send('Page.navigate', { url: `${base}/#${sequence[0]}` })
  for (const [i, slug] of sequence.entries()) {
    if (i > 0) {
      await js(`(() => { const s = document.querySelector('#condition'); s.value = '${slug}';
        s.dispatchEvent(new Event('change', { bubbles: true })) })()`)
    }
    const nTrials = await js(`fetch('/data/${slug}.json').then((r) => r.json()).then((s) => s.n_trials.toLocaleString('en-US'))`)
    await waitFor(`[...document.querySelectorAll('table.results > caption')].some((c) => c.textContent.includes('${nTrials} trials'))`, `${slug} table`)
    await sleep(300)
    const shown = await tables()
    if (shown.length !== 1) problems.push(`${slug}: ${shown.length} results tables on the page (${shown.map((t) => t.match(/[\d,]+ trials/)?.[0]).join(', ')})`)
    if (i > 0 && (await openRows()) !== 0) problems.push(`${slug}: open rows kept after switching condition`)
    await js(`(() => { const b = document.querySelectorAll('table.results button.toggle'); b[0]?.click(); b[1]?.click() })()`)
    await waitFor(`document.querySelectorAll('table.results tbody.open').length === 2`, `${slug} rows to open`)
  }
  ws.close()
} catch (err) {
  problems.push(err.message)
} finally {
  chrome.kill()
  await server.close()
  await sleep(300)
  rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 })
}

if (problems.length) {
  console.error('check-condition-switch: FAILED\n  ' + [...new Set(problems)].join('\n  '))
  process.exit(1)
}
console.log('check-condition-switch: ok (one table per condition, open rows reset, no console errors)')
