// Optional smoke test for the standalone HTML. Supply Playwright through NODE_PATH.
const {chromium} = require('playwright')
const assert = require('node:assert/strict')
const {pathToFileURL} = require('node:url')
const {resolve} = require('node:path')

async function main () {
  const browser = await chromium.launch({executablePath: process.env.CHROME})
  try {
    const page = await browser.newPage()
    const errors = []
    page.on('pageerror', err => errors.push(err.message))
    for (const width of [1200, 390]) {
      await page.setViewportSize({width,height:950})
      await page.goto(pathToFileURL(resolve(process.argv[2])).href)
      const state = page.locator('#state')
      const click = name => page.getByRole('button',{name,exact:true}).click()
      assert.equal(await page.locator('#rows tr').count(),30)
      assert.equal(await state.innerText(),'Pending')
      await click('Ship')
      assert.equal(await state.innerText(),'Pending')
      await click('Pay')
      await click('Ship')
      assert.equal(await state.innerText(),'Shipped')
      await click('Deliver')
      await click('Refund')
      assert.equal(await state.innerText(),'Delivered')
      await click('Undo')
      await click('Undo')
      assert.equal(await state.innerText(),'Shipped')
      const active = page.locator(".active text:visible")
      assert.equal(await active.textContent(), "Shipped")
      assert.ok((await active.boundingBox()).height >= 12)
      assert.ok(await page.evaluate(() => document.body.scrollWidth <= window.innerWidth))
      await page.screenshot({path:resolve(process.argv[3],'order-'+width+'.png')})
      await click('Reset')
      assert.equal(await state.innerText(),'Pending')
      console.log('Order explorer passed at width',width)
    }
    assert.deepEqual(errors,[])
  } finally {
    await browser.close()
  }
}
main().catch(err => { console.error(err); process.exitCode = 1 })
