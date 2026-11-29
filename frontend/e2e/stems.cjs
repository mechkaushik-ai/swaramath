// Stem playback check: untick, re-tick, Solo, All and Pause keep every stem playing in sync,
// including after the browser pauses a muted stem on its own (power saving, hidden tab).
// Needs `swaramath serve` with a separated song and `pnpm preview` on :4173.
//   node e2e/stems.cjs "<song title>" [http://127.0.0.1:4173]
const { chromium } = require('playwright')

;(async () => {
  const [title, base = 'http://127.0.0.1:4173'] = process.argv.slice(2)
  const browser = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] })
  const page = await browser.newPage()
  await page.goto(base)
  await page.locator('aside li button', { hasText: title }).click()
  const g = page.locator('section.swara-graph')
  await g.locator('canvas').waitFor()
  const stem = (n) => g.locator('.stem', { hasText: n })
  const audios = () => page.evaluate(() => [...document.querySelectorAll('section.swara-graph audio')]
    .map((a) => ({ t: a.currentTime, paused: a.paused, muted: a.muted })))
  const expect = async (step, wantMuted, wantPaused = false) => {
    await page.waitForTimeout(800)
    const a = await audios()
    const spread = Math.max(...a.map((x) => x.t)) - Math.min(...a.map((x) => x.t))
    const ok = a.every((x, i) => x.paused === wantPaused && x.muted === wantMuted[i]) && spread < 0.25
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${step}: ${JSON.stringify(a.map((x) => [+x.t.toFixed(2), x.paused, x.muted]))}`)
    if (!ok) process.exitCode = 1
  }
  const browserPausesMuted = () => page.evaluate(() =>
    document.querySelectorAll('section.swara-graph audio').forEach((a) => { if (a.muted) a.pause() }))

  await g.getByRole('button', { name: 'Play' }).click()
  await expect('play', [false, false, false, false])
  await stem('Instruments').getByRole('checkbox').uncheck()
  await stem('Bass').getByRole('checkbox').uncheck()
  await expect('untick instruments + bass', [false, true, true, false])
  await browserPausesMuted()
  await expect('browser paused the muted stems', [false, true, true, false])
  await stem('Instruments').getByRole('checkbox').check()
  await stem('Bass').getByRole('checkbox').check()
  await expect('re-tick', [false, false, false, false])
  await stem('Bass').getByRole('button', { name: 'Solo' }).click()
  await browserPausesMuted()
  await expect('solo bass (vocals clock paused by browser)', [true, true, false, true])
  await g.getByRole('button', { name: 'All' }).click()
  await expect('all', [false, false, false, false])
  await g.getByRole('button', { name: 'Pause' }).click()
  await expect('pause', [false, false, false, false], true)
  await browser.close()
})().catch((e) => { console.error(e); process.exit(1) })
