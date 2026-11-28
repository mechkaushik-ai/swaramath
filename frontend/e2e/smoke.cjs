// Playwright smoke test (Phase 6 gate). Needs `swaramath serve` on :8000 with at least one
// analysed song and `pnpm preview` on :4173. Writes docs/screenshots/workbench.png.
//   node e2e/smoke.cjs [http://127.0.0.1:4173]
const { chromium } = require('playwright')
const path = require('node:path')

;(async () => {
  const base = process.argv[2] || 'http://127.0.0.1:4173'
  const browser = await chromium.launch()
  const page = await browser.newPage({ viewport: { width: 1280, height: 1600 }, deviceScaleFactor: 2 })
  const errors = []
  page.on('pageerror', (e) => errors.push(String(e)))
  await page.goto(base)
  await page.getByRole('heading', { name: 'SwaraMath' }).waitFor()
  await page.locator('aside li button').first().click()
  await page.getByRole('heading', { name: /Tonic:/ }).waitFor()
  await page.getByText('Raga ranking').waitFor()
  await page.locator('canvas.pitch').waitFor()
  const ragas = await page.locator('table.ragas tbody tr').count()
  if (ragas === 0) throw new Error('no raga rows')
  await page.getByRole('button', { name: 'Pattern explorer' }).click()
  await page.getByRole('button', { name: 'Search' }).click()
  await page.locator('.patterns tbody tr').first().waitFor()
  await page.getByRole('button', { name: 'Song', exact: true }).click()
  await page.getByText('Raga ranking').waitFor()
  const out = path.join(__dirname, '..', '..', 'docs', 'screenshots', 'workbench.png')
  await page.screenshot({ path: out, fullPage: true })
  await browser.close()
  if (errors.length) throw new Error(errors.join('\n'))
  console.log(`ok: ${ragas} raga rows, screenshot ${out}`)
})().catch((e) => { console.error(e); process.exit(1) })
