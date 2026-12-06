// Rend des pages HTML en PNG : node tools/video/html2png.js taches.json
// taches.json = [{"html": "...", "png": "...", "w": 1920, "h": 1080, "transparent": false}, ...]
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const b = await chromium.launch();
  for (const j of jobs) {
    const p = await b.newPage({ viewport: { width: j.w, height: j.h } });
    await p.goto(require('url').pathToFileURL(path.resolve(j.html)).href);
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(150);
    await p.screenshot({ path: j.png, omitBackground: !!j.transparent });
    await p.close();
  }
  await b.close();
})();
