const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path')
const [srcDir, outDir, mm] = process.argv.slice(2)
;(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 2400, height: 1600 }, deviceScaleFactor: 2 })
  await p.setContent('<html><body style="margin:0;background:#fff"><div id="c" style="display:inline-block;padding:24px;background:#fff"></div></body></html>')
  await p.addScriptTag({ path: mm })
  await p.evaluate(() => mermaid.initialize({ startOnLoad: false, theme: 'neutral', fontFamily: 'Arial, Helvetica, sans-serif', fontSize: 18, flowchart: { htmlLabels: true, curve: 'basis' }, er: { layoutDirection: 'TB' }, sequence: { mirrorActors: false, actorFontSize: 18, messageFontSize: 18, noteFontSize: 16, actorMargin: 40, width: 170 } }))
  for (const f of fs.readdirSync(srcDir).filter((f) => /\.(svg|html)$/.test(f)).sort()) {
    await p.evaluate((h) => { document.getElementById('c').innerHTML = h }, fs.readFileSync(path.join(srcDir, f), 'utf8'))
    await p.locator('#c > *').first().screenshot({ path: path.join(outDir, f.replace(/\.(svg|html)$/, '.png')) }); console.log('ok', f)
  }
  for (const f of fs.readdirSync(srcDir).filter((f) => f.endsWith('.mmd')).sort()) {
    const code = fs.readFileSync(path.join(srcDir, f), 'utf8')
    try {
      const svg = await p.evaluate(async ({ code, id }) => (await mermaid.render(id, code)).svg, { code, id: f.replace(/\W/g, '') })
      await p.evaluate((svg) => { const c = document.getElementById('c'); c.innerHTML = svg; const s = c.querySelector('svg'); const vb = s.viewBox.baseVal; s.removeAttribute('style'); s.setAttribute('width', vb.width); s.setAttribute('height', vb.height); }, svg)
      await p.locator('#c').screenshot({ path: path.join(outDir, f.replace('.mmd', '.png')) })
      console.log('ok', f)
    } catch (e) { console.log('ERR', f, e.message.slice(0, 200)) }
  }
  await b.close()
})()
