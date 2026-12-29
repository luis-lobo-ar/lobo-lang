// Supply Playwright on NODE_PATH and CHROME pointing to the installed browser.
const {chromium} = require('playwright')
const {pathToFileURL} = require('node:url')
const {resolve} = require('node:path')
const assert = require('node:assert/strict')
const path = resolve(__dirname, '../../research/snapshots/2026-12-29-behavior-repair/repairs.html')
const results = require('../../benchmarks/results/2026-12-29-behavior-repair.json')
async function run () {
  const browser = await chromium.launch({executablePath: process.env.CHROME})
  try {
    const page = await browser.newPage({offline:true})
    const errors = []
    page.on('pageerror', e => errors.push(e.message))
    const tasks = [...new Set(results.assignments.map(r => r.task))]
    for (const width of [390,1200]) {
      await page.setViewportSize({width,height:1000})
      await page.goto(pathToFileURL(path).href)
      assert.equal(await page.locator('button').count(),tasks.length)
      for (const task of tasks) {
        await page.locator('[data-task="'+task+'"]').click()
        assert.equal(await page.locator('[aria-pressed=true]').getAttribute('data-task'),task)
        assert.doesNotMatch(await page.locator("main").innerText(), /\b1 (checks|wrong transitions)\b/)
        assert.equal(await page.evaluate(() => document.body.scrollWidth <= window.innerWidth),true)
        for (const [i,arm] of ['control','graph'].entries()) {
          const r = results.assignments.find(r => r.task===task && r.arm===arm)
          const card = page.locator('article').nth(i)
          assert.equal(await card.locator('strong').textContent(),r.accepted?'Passed':r.status==='completed'?'Failed':r.status)
          assert.equal(await card.locator('.trace').count(),(r.check_results||[]).filter(c=>c.replay).length)
          if (r.reported_tokens) assert.ok((await card.textContent()).includes(r.reported_tokens.toLocaleString('en-US')))
        }
        if (process.argv[2] && task==='rental') {
          await page.screenshot({path:resolve(process.argv[2],'repairs-'+width+'.png'),fullPage:true})
        }
      }
      console.log('passed',width,tasks.length,'pairs')
    }
    assert.deepEqual(errors,[])
  } finally { await browser.close() }
}
run().catch(e=>{ console.error(e); process.exitCode=1 })
