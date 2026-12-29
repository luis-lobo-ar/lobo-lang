// Supply a local Playwright install on NODE_PATH and a browser using CHROME.
const {chromium} = require('playwright')
const {pathToFileURL} = require('node:url')
const {resolve} = require('node:path')
const assert = require('node:assert/strict')
async function run () {
  const browser = await chromium.launch({executablePath: process.env.CHROME})
  try {
    const page = await browser.newPage()
    const errors = []
    page.on('pageerror', error => errors.push(error.message))
    for (const width of [1200,390]) {
      await page.setViewportSize({width,height:1050})
      await page.goto(pathToFileURL(resolve(process.argv[2])).href)
      assert.equal(await page.locator('#model').textContent(),'Shipped')
      assert.equal(await page.locator('.route:visible').count(),1)
      assert.equal(await page.locator('#faults li').count(),8)
      await page.screenshot({path:resolve(process.argv[3],'orders-'+width+'.png')})
      let successes = 0
      for (const state of ['Pending','Paid','Shipped','Delivered','Cancelled','Refunded']) {
        await page.selectOption('#start',state)
        for (const event of ['Pay','Cancel','Ship','Deliver','Refund']) {
          await page.getByRole('button',{name:event,exact:true}).click()
          const observed = await page.locator('#stored').textContent()
          assert.equal(observed,await page.locator('#model').textContent())
          assert.equal(await page.locator('#status').textContent(),observed===state?'POST · 409':'POST · 200')
          assert.ok((await page.locator('#path').textContent()).endsWith('/'+event.toLowerCase()))
          if (observed!==state) successes++
        }
      }
      assert.equal(successes,5)
      assert.ok(await page.evaluate(()=>document.body.scrollWidth<=window.innerWidth))
      console.log('pass',width,'30 pairs',successes,'advances')
    }
    assert.deepEqual(errors,[])
  } finally { await browser.close() }
}
run().catch(e=>{ console.error(e); process.exitCode=1 })
