// Phase 9 integration test for the TripMate frontend.
//
// It drives a real headless Chrome against the running Vite dev server
// and the running FastAPI backend, fills the form, submits it, and checks
// the loading state, the results view, the print view, the mobile layout
// and one error state.
//
// Before you run it:
//   1. Start the backend:  python app.py
//   2. Start the frontend: cd Frontend && npm run dev
//   3. Run:                node tools/integration_test.mjs
//
// Optional env vars: APP_URL, CHROME_PATH, DEBUG_PORT.

import { spawn, spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

const APP_URL = process.env.APP_URL || 'http://localhost:5173/'
const CHROME_PATH =
  process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const DEBUG_PORT = Number(process.env.DEBUG_PORT || 9223)

const results = []
let failed = false

function check(name, ok, detail = '') {
  results.push({ name, ok, detail })
  if (!ok) failed = true
  const mark = ok ? 'PASS' : 'FAIL'
  console.log(`[${mark}] ${name}${detail ? ` - ${detail}` : ''}`)
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

async function waitForTargets(timeoutMs = 15000) {
  const started = Date.now()
  while (Date.now() - started < timeoutMs) {
    try {
      const res = await fetch(`http://127.0.0.1:${DEBUG_PORT}/json/list`)
      if (res.ok) {
        const list = await res.json()
        const page = list.find((t) => t.type === 'page' && t.webSocketDebuggerUrl)
        if (page) return page
      }
    } catch {
      // Chrome is not ready yet.
    }
    await sleep(250)
  }
  throw new Error('Chrome debugging endpoint did not start in time.')
}

function connect(wsUrl) {
  const ws = new WebSocket(wsUrl)
  const pending = new Map()
  let nextId = 0
  let opened

  const ready = new Promise((resolve, reject) => {
    opened = resolve
    ws.onerror = () => reject(new Error('Could not open the Chrome debug socket.'))
  })
  ws.onopen = () => opened()

  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data)
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id)
      pending.delete(msg.id)
      if (msg.error) reject(new Error(`${msg.error.message} (${msg.error.code})`))
      else resolve(msg.result)
    }
  }

  async function send(method, params = {}) {
    await ready
    const id = ++nextId
    return new Promise((resolve, reject) => {
      // Do not let one stuck call freeze the whole test.
      const timer = setTimeout(() => {
        pending.delete(id)
        reject(new Error(`Chrome did not answer ${method} within 20 seconds.`))
      }, 20000)
      pending.set(id, {
        resolve: (value) => {
          clearTimeout(timer)
          resolve(value)
        },
        reject: (error) => {
          clearTimeout(timer)
          reject(error)
        },
      })
      ws.send(JSON.stringify({ id, method, params }))
    })
  }

  async function evaluate(expression) {
    const res = await send('Runtime.evaluate', {
      expression,
      awaitPromise: true,
      returnByValue: true,
    })
    if (res.exceptionDetails) {
      const text = res.exceptionDetails.exception?.description || res.exceptionDetails.text
      throw new Error(`Page script failed: ${text}`)
    }
    return res.result.value
  }

  async function waitFor(expression, timeoutMs, label) {
    const started = Date.now()
    while (Date.now() - started < timeoutMs) {
      try {
        if (await evaluate(expression)) return true
      } catch {
        // Page may be mid-navigation.
      }
      await sleep(300)
    }
    throw new Error(`Timed out waiting for: ${label}`)
  }

  return { ws, send, evaluate, waitFor }
}

const FILL_FORM = `
(() => {
  function setValue(selector, value) {
    const el = document.querySelector(selector)
    if (!el) throw new Error('Missing field: ' + selector)
    const proto = el instanceof HTMLTextAreaElement
      ? HTMLTextAreaElement.prototype
      : HTMLInputElement.prototype
    const setter = Object.getOwnPropertyDescriptor(proto, 'value').set
    setter.call(el, value)
    el.dispatchEvent(new Event('input', { bubbles: true }))
  }

  document.getElementById('preferences').value = ''
  setValue('#origin', 'Mumbai, India')
  setValue('#destination', 'Goa, India')
  setValue('#departureDate', '2026-12-20')
  setValue('#returnDate', '2026-12-23')
  setValue('#travellers', '2')
  return true
})()
`

function submitForm() {
  return `(() => {
    const btn = document.querySelector('.travel-form button[type="submit"]')
    if (!btn) throw new Error('Submit button not found')
    btn.click()
    return true
  })()`
}

let chrome
let profileDir

try {
  console.log(`Opening ${APP_URL} in headless Chrome...`)
  profileDir = fs.mkdtempSync(path.join(os.tmpdir(), 'tripmate-it-'))
  chrome = spawn(
    CHROME_PATH,
    [
      '--headless=new',
      `--remote-debugging-port=${DEBUG_PORT}`,
      `--user-data-dir=${profileDir}`,
      '--no-first-run',
      '--no-default-browser-check',
      '--disable-gpu',
      '--window-size=1280,900',
      APP_URL,
    ],
    { stdio: 'ignore' },
  )

  const target = await waitForTargets()
  const cdp = connect(target.webSocketDebuggerUrl)
  await cdp.send('Page.enable')
  await cdp.send('Runtime.enable')
  await cdp.send('Network.enable')

  // 1. Page loads and shows the form.
  await cdp.waitFor(
    `document.readyState === 'complete' && !!document.querySelector('#origin')`,
    20000,
    'home page and travel form',
  )
  const title = await cdp.evaluate(`document.title`)
  check('Page loads with the correct title', title.includes('TripMate'), title)

  // 2. Empty submit shows validation errors and does not call the backend.
  await cdp.evaluate(submitForm())
  await cdp.waitFor(
    `document.querySelectorAll('.field-error').length > 0`,
    5000,
    'validation errors',
  )
  const errorCount = await cdp.evaluate(`document.querySelectorAll('.field-error').length`)
  check('Empty form shows validation errors', errorCount >= 4, `${errorCount} field errors`)

  // 3. Fill the form and submit.
  await cdp.evaluate(FILL_FORM)
  await cdp.evaluate(submitForm())

  // 4. Loading state appears.
  const sawLoader = await cdp.evaluate(
    `!!document.querySelector('.planning-loader')`,
  )
  if (!sawLoader) {
    await cdp.waitFor(`!!document.querySelector('.planning-loader')`, 5000, 'planning loader')
  }
  check('Loading card shows while planning', true)

  // 5. Wait for the plan (the backend runs several agents).
  await cdp.waitFor(`!!document.querySelector('.plan-results')`, 120000, 'plan results')
  const resultsText = await cdp.evaluate(`document.querySelector('.plan-results').innerText`)
  check('Results view renders with plan text', resultsText.length > 300, `${resultsText.length} chars`)

  const headings = await cdp.evaluate(
    `[...document.querySelectorAll('.plan-results .plan-section h2')].map((h) => h.textContent.trim())`,
  )
  const expected = [
    'Trip Overview',
    'Flight Information',
    'Hotel Recommendations',
    'Weather Information',
    'Suggested Itinerary',
    'AI Travel Summary',
  ]
  check(
    'All six result sections render in order',
    JSON.stringify(headings) === JSON.stringify(expected),
    headings.join(' / '),
  )

  const rawDetails = await cdp.evaluate(
    `document.querySelectorAll('.plan-results details.raw-data').length`,
  )
  check('Raw service data is in collapsible blocks', rawDetails >= 3, `${rawDetails} blocks`)

  const markdownBlocks = await cdp.evaluate(
    `document.querySelectorAll('.plan-results .markdown').length`,
  )
  check('Plan content is rendered as Markdown', markdownBlocks >= 4, `${markdownBlocks} blocks`)

  const emptyNotes = await cdp.evaluate(
    `[...document.querySelectorAll('.plan-empty')].map((e) => e.textContent.trim())`,
  )
  check('No section is missing from the plan', emptyNotes.length === 0, emptyNotes.join(' | '))

  const printButton = await cdp.evaluate(
    `!!document.querySelector('.plan-header .no-print') && typeof window.print === 'function'`,
  )
  check('Print button is present', printButton)

  // 6. Print view hides the site chrome, form and raw data.
  await cdp.send('Emulation.setEmulatedMedia', { media: 'print' })
  const printState = await cdp.evaluate(`(() => {
    const display = (sel) => {
      const el = document.querySelector(sel)
      return el ? getComputedStyle(el).display : 'missing'
    }
    return {
      header: display('.site-header'),
      footer: display('.site-footer'),
      form: display('.planner-form-wrap'),
      highlights: display('.highlights'),
      raw: display('.plan-results .raw-data'),
      printButton: display('.plan-header .no-print'),
      results: display('.plan-results'),
    }
  })()`)
  await cdp.send('Emulation.setEmulatedMedia', { media: '' })
  check(
    'Print view hides header, footer, form, highlights and raw data',
    printState.header === 'none' &&
      printState.footer === 'none' &&
      printState.form === 'none' &&
      printState.highlights === 'none' &&
      printState.raw === 'none' &&
      printState.printButton === 'none',
    JSON.stringify(printState),
  )
  check('Print view keeps the plan results visible', printState.results !== 'none', printState.results)

  // 7. Mobile layout: no horizontal overflow at 360px.
  await cdp.send('Emulation.setDeviceMetricsOverride', {
    width: 360,
    height: 780,
    deviceScaleFactor: 2,
    mobile: true,
  })
  await sleep(400)
  const overflow = await cdp.evaluate(
    `({ scroll: document.documentElement.scrollWidth, inner: window.innerWidth })`,
  )
  check(
    'Mobile layout has no horizontal overflow at 360px',
    overflow.scroll <= overflow.inner + 1,
    `scrollWidth ${overflow.scroll}, innerWidth ${overflow.inner}`,
  )
  await cdp.send('Emulation.clearDeviceMetricsOverride')

  // 8. Error state: block /api/travel, submit again, expect the error card.
  await cdp.send('Network.setBlockedURLs', { urls: ['*api/travel*'] })
  await cdp.evaluate(`document.querySelector('.travel-form button[type="submit"]').click()`)
  await cdp.waitFor(
    `!!document.querySelector('.planner-status-error')`,
    30000,
    'error card after blocked request',
  )
  const errorState = await cdp.evaluate(`(() => {
    const card = document.querySelector('.planner-status-error')
    return {
      title: card.querySelector('h3')?.textContent.trim() || '',
      message: card.querySelector('.planner-status-text')?.textContent.trim() || '',
      hint: card.querySelector('.planner-error-hint')?.textContent.trim() || '',
      hasRetry: !!card.querySelector('button'),
      resultsGone: !document.querySelector('.plan-results'),
    }
  })()`)
  await cdp.send('Network.setBlockedURLs', { urls: [] })
  check(
    'Network error shows title, message, hint and retry button',
    errorState.title === 'Could not reach the planning service' &&
      errorState.message.length > 0 &&
      errorState.hint.length > 0 &&
      errorState.hasRetry &&
      errorState.resultsGone,
    JSON.stringify(errorState),
  )

  // 9. Retry after the block is removed recovers and shows the plan again.
  await cdp.evaluate(`document.querySelector('.planner-status-error button').click()`)
  await cdp.waitFor(`!!document.querySelector('.plan-results')`, 120000, 'plan results after retry')
  check('Retry works after the request can go through again', true)

  cdp.ws.close()
} catch (error) {
  check('Integration test run', false, error.message)
} finally {
  if (chrome) {
    // Kill the whole Chrome process tree, or Windows leaves child processes behind.
    if (process.platform === 'win32') {
      spawnSync('taskkill', ['/PID', String(chrome.pid), '/T', '/F'], { stdio: 'ignore' })
    } else {
      chrome.kill()
    }
  }
  if (profileDir) {
    try {
      fs.rmSync(profileDir, { recursive: true, force: true, maxRetries: 3, retryDelay: 200 })
    } catch {
      // Temp folder may still be locked on Windows; harmless.
    }
  }
}

const passed = results.filter((r) => r.ok).length
console.log(`\n${passed}/${results.length} checks passed.`)
process.exit(failed ? 1 : 0)
