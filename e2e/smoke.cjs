// End-to-end smoke test: drives the real UI against a running stack.
//   BASE_URL=http://127.0.0.1:5173 ADMIN_EMAIL=... ADMIN_PASSWORD=... node e2e/smoke.cjs
const { chromium } = require('playwright')
const path = require('path')
const fs = require('fs')

const BASE = process.env.BASE_URL || 'http://127.0.0.1:5173'
const EMAIL = process.env.ADMIN_EMAIL || 'admin@rental.local'
const PASS = process.env.ADMIN_PASSWORD || 'Admin@12345'
const SHOTS = process.env.SHOTS_DIR || path.join(__dirname, 'screenshots')
fs.mkdirSync(SHOTS, { recursive: true })

const API_BASE = process.env.API_BASE || ''
const stamp = String(Date.now()).slice(-6)
const MODEL = `E2E${stamp}`
const PLATE = `TS99E${stamp.slice(-4)}`
const CUSTOMER = `Zed Tester${stamp}`
const iso = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10) }

const results = []
async function step(page, name, fn) {
  try { await fn(); results.push([name, true]); console.log('  PASS', name) }
  catch (e) { results.push([name, false, e.message.split('\n')[0]]); console.log('  FAIL', name, '->', e.message.split('\n').slice(0, 3).join(' | ')); await page.screenshot({ path: path.join(SHOTS, `FAIL-${results.length}.png`) }).catch(() => {}) }
}
const nav = (page, name) => page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name }).click()
const toast = (page, text) => page.locator('[data-sonner-toast]').filter({ hasText: text }).first().waitFor({ timeout: 8000 })
const api = (page, method, url, body) => page.evaluate(async ({ method, url, body, API_BASE }) => {
  const r = await fetch(API_BASE + url, { method, headers: { 'content-type': 'application/json', Authorization: 'Bearer ' + localStorage.getItem('fleet_token') }, body: body ? JSON.stringify(body) : undefined })
  return { status: r.status, body: await r.json().catch(() => null) }
}, { method, url, body, API_BASE })
const expectText = async (loc, re) => { const t = await loc.first().innerText({ timeout: 8000 }); if (!re.test(t)) throw new Error(`expected ${re} in "${t.slice(0, 120)}"`) }

;(async () => {
  const browser = await chromium.launch()
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 })
  const page = await ctx.newPage()
  const pageErrors = []
  page.on('pageerror', (e) => pageErrors.push(e.message))
  page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) pageErrors.push('console: ' + m.text()) })

  console.log('1. Admin login')
  await page.goto(BASE + '/login')
  await step(page, '01 wrong password is rejected', async () => {
    await page.getByLabel('Email').fill(EMAIL); await page.getByLabel('Password').fill('nope')
    await page.getByRole('button', { name: 'Sign in' }).click()
    await page.getByText('Invalid email or password').waitFor({ timeout: 8000 })
  })
  await step(page, '01 admin login succeeds', async () => {
    await page.screenshot({ path: path.join(SHOTS, '00-login.png') })
    await page.getByLabel('Password').fill(PASS); await page.getByRole('button', { name: 'Sign in' }).click()
    await page.getByRole('heading', { name: 'Dashboard' }).waitFor({ timeout: 10000 })
  })
  await step(page, '   dashboard shows live KPIs and charts', async () => {
    await page.getByText('Total vehicles').waitFor(); await page.getByRole('heading', { name: 'Revenue trend' }).waitFor()
    await page.locator('.recharts-surface').first().waitFor({ timeout: 8000 })
    await page.waitForTimeout(800); await page.screenshot({ path: path.join(SHOTS, '01-dashboard.png') })
  })

  console.log('2-4. Vehicles')
  await nav(page, 'Vehicles')
  await step(page, '02 add vehicle', async () => {
    await page.getByRole('button', { name: 'Add vehicle' }).first().click()
    const d = page.getByRole('dialog')
    await d.getByLabel('Brand').fill('Testla'); await d.getByLabel('Model', { exact: true }).fill(MODEL)
    await d.getByLabel('Registration number').fill(PLATE.toLowerCase())
    await d.getByLabel('Type').selectOption('SUV'); await d.getByLabel('Rental rate').fill('2100')
    await d.getByLabel('Seats').fill('5')
    await d.getByRole('button', { name: 'Add vehicle' }).click(); await toast(page, 'Vehicle added')
  })
  await step(page, '02 invalid vehicle form shows validation errors', async () => {
    await page.getByRole('button', { name: 'Add vehicle' }).first().click()
    const d = page.getByRole('dialog'); await d.getByRole('button', { name: 'Add vehicle' }).click()
    await d.getByText('Required').first().waitFor(); await d.getByRole('button', { name: 'Cancel' }).click()
  })
  await step(page, '04 search / filter vehicles', async () => {
    await page.getByLabel('Search vehicles').fill(MODEL)
    await page.getByRole('row').filter({ hasText: MODEL }).first().waitFor({ timeout: 8000 })
    await page.getByLabel('Search vehicles').fill('zzz-no-such')
    await page.getByText('No vehicles found').waitFor({ timeout: 8000 })
    await page.getByLabel('Search vehicles').fill(MODEL)
    await page.screenshot({ path: path.join(SHOTS, '02-vehicles.png') })
  })

  console.log('3. Customers')
  await nav(page, 'Customers')
  await step(page, '03 register customer', async () => {
    await page.getByRole('button', { name: 'Register customer' }).first().click()
    const d = page.getByRole('dialog')
    await d.getByLabel('Full name').fill(CUSTOMER); await d.getByLabel('Email').fill(`zed${stamp}@example.com`)
    await d.getByLabel('Phone').fill('9812345678'); await d.getByLabel("Driver's license").fill(`DLZ${stamp}77`)
    await d.getByLabel('Address').fill('12 Test Street, Hyderabad')
    await d.getByRole('button', { name: 'Register customer' }).click(); await toast(page, 'Customer registered')
    await page.getByLabel('Search customers').fill(`Zed Tester${stamp}`)
    await page.getByRole('row').filter({ hasText: CUSTOMER }).first().waitFor({ timeout: 8000 })
  })

  console.log('5-7. Rentals')
  await nav(page, 'Rentals')
  const book = async (from, to) => {
    await page.getByRole('button', { name: 'New rental' }).click()
    const d = page.getByRole('dialog')
    await d.getByLabel('Filter customers').fill(CUSTOMER)
    const opt = d.getByLabel('Customer', { exact: true }).locator('option', { hasText: CUSTOMER })
    await d.getByLabel('Customer', { exact: true }).selectOption(await opt.getAttribute('value'))
    await d.getByLabel('2 · Rental date').fill(from); await d.getByLabel('Return date').fill(to)
    return d
  }
  await step(page, '05+07 create rental, total = rate x days (server-calculated)', async () => {
    const d = await book(iso(20), iso(23))
    await d.getByRole('button', { name: new RegExp(MODEL) }).click()
    await d.getByText('₹6,300').first().waitFor({ timeout: 8000 })   // 2100 x 3 days
    await page.screenshot({ path: path.join(SHOTS, '03-rental-wizard.png') })
    await d.getByRole('button', { name: 'Confirm booking' }).click(); await toast(page, 'Rental #')
  })
  await step(page, '06 overlapping booking: vehicle not offered in the UI', async () => {
    const d = await book(iso(21), iso(22))
    await page.waitForTimeout(1200)
    if (await d.getByRole('button', { name: new RegExp(MODEL) }).count()) throw new Error('booked vehicle was offered')
    await d.getByRole('button', { name: 'Cancel' }).click()
  })
  await step(page, '06 overlapping booking: API returns 409 (bypassing the UI)', async () => {
    const vs = await api(page, 'GET', `/api/vehicles?q=${MODEL}`); const cs = await api(page, 'GET', `/api/customers?q=${encodeURIComponent(CUSTOMER)}`)
    const r = await api(page, 'POST', '/api/rentals', { customer_id: cs.body[0].customer_id, vehicle_id: vs.body[0].vehicle_id, rental_date: iso(22), return_date: iso(25) })
    if (r.status !== 409 || !/already booked/.test(r.body.message)) throw new Error(`got ${r.status} ${JSON.stringify(r.body)}`)
  })
  await step(page, '07 stored total is exactly 6300', async () => {
    const rs = await api(page, 'GET', '/api/rentals?status=reserved'); const mine = rs.body.find((r) => r.vehicle_model === MODEL)
    if (!mine || mine.total_amount !== 6300 || mine.days !== 3) throw new Error(JSON.stringify(mine))
  })
  await step(page, '08 record payment (partial) updates balance', async () => {
    const row = page.getByRole('row').filter({ hasText: CUSTOMER }).first()
    await row.getByRole('button', { name: 'Pay' }).click()
    const d = page.getByRole('dialog'); await d.getByLabel('Amount').fill('2000')
    await d.getByRole('button', { name: 'Record payment' }).click(); await toast(page, 'Payment recorded')
    await page.getByRole('row').filter({ hasText: CUSTOMER }).first().getByText('₹4,300').waitFor({ timeout: 8000 })
  })
  await step(page, '08 overpayment is rejected', async () => {
    const row = page.getByRole('row').filter({ hasText: CUSTOMER }).first()
    await row.getByRole('button', { name: 'Pay' }).click()
    const d = page.getByRole('dialog'); await d.getByLabel('Amount').fill('999999')
    await d.getByRole('button', { name: 'Record payment' }).click(); await d.getByText(/exceeds outstanding/).waitFor({ timeout: 8000 })
    await d.getByRole('button', { name: 'Cancel' }).click()
  })
  await step(page, '09 start a rental today, vehicle becomes Rented', async () => {
    const d = await book(iso(0), iso(1))
    await d.getByRole('button', { name: new RegExp(MODEL) }).click(); await d.getByText('₹2,100').first().waitFor()
    await d.getByRole('button', { name: 'Confirm booking' }).click(); await toast(page, 'Rental #')
    await nav(page, 'Vehicles'); await page.getByLabel('Search vehicles').fill(MODEL)
    await page.getByRole('row').filter({ hasText: MODEL }).getByText('Rented').waitFor({ timeout: 8000 })
    await nav(page, 'Rentals')
  })
  await step(page, '09+10 return vehicle (late fee) and availability updates', async () => {
    const row = page.getByRole('row').filter({ hasText: CUSTOMER }).filter({ hasText: 'ongoing' }).first()
    await row.getByRole('button', { name: 'Return' }).click()
    const d = page.getByRole('dialog'); await d.getByLabel('Actual return date').fill(iso(3))   // 2 days late
    await d.getByRole('button', { name: 'Complete return' }).click(); await toast(page, 'Late fee ₹4,200')
    await nav(page, 'Vehicles'); await page.getByLabel('Search vehicles').fill(MODEL)
    await page.getByRole('row').filter({ hasText: MODEL }).getByText('Available').waitFor({ timeout: 8000 })
    await page.screenshot({ path: path.join(SHOTS, '04-vehicle-available.png') })
  })
  await step(page, '   invoice page renders and shows balance', async () => {
    await nav(page, 'Rentals')
    await page.getByRole('row').filter({ hasText: CUSTOMER }).filter({ hasText: 'completed' }).first().getByRole('link', { name: 'Invoice' }).click()
    await page.getByRole('heading', { name: 'Invoice' }).waitFor(); await page.getByText('Balance due').waitFor(); await page.getByText(/SIMULATED/).waitFor()
    await page.screenshot({ path: path.join(SHOTS, '05-invoice.png') })
  })

  console.log('11. Maintenance')
  await nav(page, 'Maintenance')
  await step(page, '11 create maintenance record', async () => {
    await page.getByRole('button', { name: 'Record maintenance' }).first().click()
    const d = page.getByRole('dialog'); const sel = d.getByLabel('Vehicle')
    await sel.selectOption(await sel.locator('option', { hasText: MODEL }).getAttribute('value'))
    await d.getByLabel('Cost').fill('1500'); await d.getByLabel('Description').fill(`Oil change ${MODEL}`)
    await d.getByRole('button', { name: 'Save record' }).click(); await toast(page, 'Maintenance record saved')
    await page.getByRole('cell', { name: `Oil change ${MODEL}` }).waitFor({ timeout: 8000 })
    await page.screenshot({ path: path.join(SHOTS, '06-maintenance.png') })
  })

  console.log('12-15. AI')
  await nav(page, 'AI Intelligence')
  await step(page, '12 AI smart search (natural language -> real results)', async () => {
    await page.getByRole('tab', { name: 'Smart Search' }).click()
    await page.getByRole('button', { name: 'Show available automatic cars under ₹2,000' }).click()
    await page.getByText('Max ₹/day: 2000').waitFor({ timeout: 10000 }); await page.getByText('Transmission: Automatic').waitFor()
    await page.getByText(/result\(s\)/).waitFor(); await page.waitForTimeout(500)
    await page.screenshot({ path: path.join(SHOTS, '07-ai-search.png') })
  })
  await step(page, '13 AI recommendations (score, estimate, explanation)', async () => {
    await page.getByRole('tab', { name: 'Recommendations' }).click()
    await page.getByRole('button', { name: 'Recommend vehicles' }).click()
    await page.getByText('match score').first().waitFor({ timeout: 10000 }); await page.getByText('Budget fit').first().waitFor()
    await page.screenshot({ path: path.join(SHOTS, '08-ai-recommend.png') })
  })
  await step(page, '14 AI dynamic pricing (suggestion, confidence, apply needs confirmation)', async () => {
    await page.getByRole('tab', { name: 'Dynamic Pricing' }).click()
    await page.getByRole('columnheader', { name: 'Suggested' }).waitFor({ timeout: 15000 })
    await page.screenshot({ path: path.join(SHOTS, '09-ai-pricing.png') })
    await page.getByRole('button', { name: 'Apply' }).first().click()
    await page.getByRole('dialog').getByText(/change the daily rate/).waitFor(); await page.getByRole('dialog').getByRole('button', { name: 'Cancel' }).click()
  })
  await step(page, '15 AI business insights report', async () => {
    await page.getByRole('tab', { name: 'Business Insights' }).click()
    await page.getByRole('button', { name: 'Generate AI Business Report' }).click()
    await page.getByRole('heading', { name: 'Recommendations' }).waitFor({ timeout: 15000 }); await page.getByText('Maintenance risk indicators').waitFor()
    await page.waitForTimeout(600); await page.screenshot({ path: path.join(SHOTS, '10-ai-insights.png'), fullPage: true })
  })
  await step(page, '   AI rental assistant: chat -> draft -> booking form prefilled', async () => {
    await page.getByRole('tab', { name: 'Rental Assistant' }).click()
    await page.getByRole('button', { name: /five people for three days/ }).click()
    await page.getByText('Booking draft').waitFor({ timeout: 15000 })
    await page.screenshot({ path: path.join(SHOTS, '11-ai-assistant.png') })
    await page.getByRole('button', { name: 'Book this vehicle' }).click()
    await page.getByRole('dialog').getByRole('heading', { name: 'New rental' }).waitFor()
    await page.getByRole('dialog').getByRole('button', { name: 'Cancel' }).click()
  })

  console.log('Persistence + other pages')
  await step(page, 'data survives page reload (stored in database)', async () => {
    await nav(page, 'Rentals'); await page.reload()
    await page.getByRole('row').filter({ hasText: CUSTOMER }).first().waitFor({ timeout: 10000 })
  })
  await step(page, 'payments, reports, settings pages load with data', async () => {
    await nav(page, 'Payments'); await page.getByRole('row').filter({ hasText: 'SIM-' }).first().waitFor({ timeout: 8000 })
    await nav(page, 'Reports'); await page.getByText('Most rented vehicles').waitFor(); await page.locator('.recharts-surface').first().waitFor()
    await nav(page, 'Settings'); await page.getByText('Application tier (FastAPI)').waitFor(); await page.getByText('Online').first().waitFor({ timeout: 8000 })
  })
  await step(page, 'dark mode toggles and renders', async () => {
    await page.getByRole('button', { name: 'Toggle dark mode' }).click(); await nav(page, 'Dashboard'); await page.getByRole('heading', { name: 'Revenue trend' }).waitFor(); await page.waitForTimeout(900)
    await page.screenshot({ path: path.join(SHOTS, '12-dashboard-dark.png') })
    await page.getByRole('button', { name: 'Toggle dark mode' }).click()
  })
  await step(page, 'mobile layout: sidebar collapses to menu', async () => {
    await page.setViewportSize({ width: 390, height: 844 }); await page.goto(BASE + '/'); await page.getByRole('button', { name: 'Toggle menu' }).waitFor({ timeout: 8000 })
    await page.waitForTimeout(800); await page.screenshot({ path: path.join(SHOTS, '13-mobile.png') })
    const info = await page.evaluate(() => {
      const W = window.innerWidth; const bad = []
      document.querySelectorAll('body *').forEach((e) => { const r = e.getBoundingClientRect(); if (r.right > W + 1 && r.width > 0 && getComputedStyle(e).position !== 'fixed') { let a = e, clipped = false; while ((a = a.parentElement)) { const o = getComputedStyle(a).overflowX; if (o === 'auto' || o === 'hidden' || o === 'scroll') { clipped = true; break } } if (!clipped) bad.push(e.tagName + '.' + String(e.className).slice(0, 50) + ' right=' + Math.round(r.right)) } })
      return { over: document.documentElement.scrollWidth > W + 1, scrollW: document.documentElement.scrollWidth, bad: bad.slice(0, 4) }
    })
    if (info.over) throw new Error('horizontal page scroll on mobile: ' + JSON.stringify(info))
  })
  await step(page, 'sign out returns to login; protected API call without token is 401', async () => {
    await page.setViewportSize({ width: 1440, height: 900 }); await page.goto(BASE + '/')
    await page.getByRole('button', { name: /Sign out/ }).click(); await page.getByRole('heading', { name: 'Admin sign in' }).waitFor()
    const r = await page.evaluate(async (b) => (await fetch(b + '/api/vehicles')).status, API_BASE); if (r !== 401) throw new Error('status ' + r)
  })

  await step(page, 'no uncaught JS errors during the run', async () => { if (pageErrors.length) throw new Error(pageErrors.slice(0, 3).join(' || ')) })
  await browser.close()
  const failed = results.filter((r) => !r[1])
  console.log(`\n${results.length - failed.length}/${results.length} steps passed`)
  failed.forEach((f) => console.log('  FAILED:', f[0], '|', f[2]))
  process.exit(failed.length ? 1 : 0)
})()
