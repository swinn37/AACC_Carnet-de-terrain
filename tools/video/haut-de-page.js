// Capture du haut d'une page (Ma collection, les deux saisons) pour le README et la page du projet.
//   node tools/video/haut-de-page.js exemple/pc-rtx5080/ma-collection.html exemple/captures/ma-collection.jpg 1010 2
// Arguments : la page, le JPEG, la hauteur gardée (en pixels CSS, sur 1280 de large), le facteur de pixels, la qualité.
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const [, , html, out, hauteur = '1000', facteur = '2', qualite = '78'] = process.argv;
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: +facteur });
  const p = await ctx.newPage();
  await p.goto(require('url').pathToFileURL(path.resolve(html)).href);
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(1000);
  await p.screenshot({ path: out, clip: { x: 0, y: 0, width: 1280, height: +hauteur }, fullPage: true, type: 'jpeg', quality: +qualite });
  await b.close();
})();
