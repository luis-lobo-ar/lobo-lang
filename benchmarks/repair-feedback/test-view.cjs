// Use CHROME for a local browser, and NODE_PATH for Playwright.
const {chromium} = require('playwright')
const {resolve} = require('node:path')
const {pathToFileURL} = require('node:url')
const assert = require('node:assert/strict')
const path = resolve(__dirname,'../../research/snapshots/2026-12-29-repair-feedback/compare.html')
const results = require('../../benchmarks/results/2026-12-29-repair-feedback.json')
async function run () {
  const browser = await chromium.launch({executablePath:process.env.CHROME})
  try {
    const page = await browser.newPage({offline:true})
    const errors = []
    page.on('pageerror',e=>errors.push(e.message))
    const tasks = ['All',...new Set(results.assignments.map(r=>r.task))]
    for (const width of [390,1200]) {
      await page.setViewportSize({width,height:950})
      await page.goto(pathToFileURL(path).href)
      assert.equal(await page.locator('button').count(),tasks.length)
      for (const task of tasks) {
        await page.locator('[data-task="'+task+'"]').click()
        assert.equal(await page.locator('[aria-pressed=true]').getAttribute('data-task'),task)
        assert.equal(await page.evaluate(()=>document.body.scrollWidth<=window.innerWidth),true)
        for (const arm of ['control','graph','trace']) {
          const group = results.assignments.filter(r=>r.arm===arm && (task==='All'||task===r.task))
          const card = page.locator('[data-arm="'+arm+'"]')
          const text = await card.innerText()
          const count=group.filter(r=>r.accepted).length
          const sum=group.reduce((n,r)=>n+(r.tokens||0),0)
          const traces=group.flatMap(r=>r.drafts||[]).filter(d=>d.shown).length
          assert.ok(text.includes(sum.toLocaleString('en-US')))
          assert.doesNotMatch(text,/\b1 (checks|wrong pairs|workflows|traces)\b/)
          if (task==='All') {
            assert.ok(text.includes(count+'/6 passed'))
            assert.ok(text.includes(traces+(traces===1?' trace returned':' traces returned')))
          } else {
            const r=group[0]
            assert.equal(await card.locator('strong').textContent(),r.accepted?'Passed':r.status==='completed'?'Failed':r.status)
            assert.equal(await card.locator('.trace').count(),(r.drafts||[]).filter(d=>d.replay).length)
            assert.equal(await card.locator('.trace small').filter({hasText:'Trace returned'}).count(),traces)
          }
        }
        if (process.argv[2] && (task==='All'||task==='locker')) {
          await page.screenshot({path:resolve(process.argv[2],task+'-'+width+'.png'),fullPage:true})
        }
      }
      console.log('passed',width,tasks.length,'views')
    }
    assert.deepEqual(errors,[])
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
