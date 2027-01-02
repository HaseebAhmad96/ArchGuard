import { test, expect } from '@playwright/test'
import data from '../src/data/examples.json' with { type: 'json' }
for (const width of [1360, 390, 320]) {
  test('offline workspace at ' + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 850 })
    const errors: string[] = []
    page.on('pageerror', (err) => errors.push(err.message))
    await page.route('**/api/**', (route) => route.abort())
    await page.goto('/')
    await expect(page.getByText('API offline')).toBeVisible()
    await page.getByLabel('Preview example').selectOption('1')
    await page.getByText('Open full report').click()
    await page.locator('.finding').first().click()
    await expect(
      page.locator('main a[href^="https://raw.githubusercontent.com/OWASP"]'),
    ).toHaveCount(2)
    await page.getByLabel('Use light theme').click()
    if (width < 950) await page.getByLabel('Toggle navigation').click()
    await page.getByRole('navigation').getByText('Compare').click()
    await expect(page.getByText('Resolved · 1', { exact: true })).toBeVisible()
    for (const path of [
      'compare',
      'examples',
      'audit',
      'reports',
      'reports/lookup',
      'evaluation',
      'about',
      '',
    ]) {
      await page.goto('/#/' + path)
      await expect(page.locator('main h1')).toBeVisible()
      if (path === 'evaluation') await expect(page.locator('table')).toHaveCount(3)
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
        path,
      ).toBeLessThanOrEqual(width)
    }
    expect(errors).toEqual([])
  })
}
test('submit, export and reimport without live generation', async ({ page }) => {
  await page.route('**/api/v1/capabilities', (route) =>
    route.fulfill({
      json: {
        live: true,
        comparison: true,
        modes: ['single_llm_rag'],
        shadow_verification: false,
        embedding_tokens: 256,
        description_limit: 6000,
      },
    }),
  )
  await page.route('**/api/v1/audits', (route) => route.fulfill({ json: data.sessions.report }))
  await page.goto('/#/audit')
  await page.getByLabel('Load example').selectOption('sessions')
  await page.getByText('Run audit').click()
  const download = page.waitForEvent('download')
  await page.getByText('Export JSON').click()
  const file = await (await download).path()
  await page.locator('main').getByText('Compare', { exact: true }).click()
  await page.getByLabel('Import current JSON').setInputFiles(file)
  await expect(page.getByLabel('Current report').locator('option:checked')).toContainText(
    'Imported',
  )
  await expect(page.getByText('Compare reports')).toBeEnabled()
  await page
    .getByLabel('Import previous JSON')
    .setInputFiles({ name: 'bad.json', mimeType: 'application/json', buffer: Buffer.alloc(262145) })
  await expect(page.getByRole('alert')).toContainText('exceeds')
})
test('compare through real local API without Groq', async ({ page }) => {
  test.skip(!process.env.TEST_COMPARISON, 'Requires FastAPI and MiniLM')
  await page.goto('/#/compare')
  await page.getByText('Compare reports').click()
  await expect(page.getByText(/0 API attempts/)).toBeVisible({ timeout: 15000 })
  await expect(page.getByText('Resolved · 1', { exact: true })).toBeVisible()
})
