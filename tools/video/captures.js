// Captures d'écran du carnet réel + matière première de la vidéo.
//   node tools/video/captures.js sortie/carnet.html exemple/captures [prefixe]
// Écrit des JPEG (bureau et téléphone), puis page-1920.png (la page entière à 1,5x, en bandes)
// et reperes.json (positions des éléments) pour tools/video/video.py.
const { chromium, devices } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const [, , html, out, prefix = ''] = process.argv;
  fs.mkdirSync(out, { recursive: true });
  const url = require('url').pathToFileURL(path.resolve(html)).href;
  const name = (n) => path.join(out, prefix + n);
  const b = await chromium.launch();
  // un carnet fait avec --anglais a ses deux versions dans la page : on ne garde que celle qui s'affiche
  const ouvre = async (p) => { await p.goto(url); await p.evaluate(() => document.querySelectorAll('main[hidden]').forEach((m) => m.remove())); };

  // bureau, 2x
  let ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 });
  let p = await ctx.newPage();
  await ouvre(p); await p.waitForTimeout(1200);
  const shot = (file, opts) => p.screenshot({ path: name(file), type: 'jpeg', quality: 86, ...opts });
  // position dans la page (et non dans la fenêtre), contenu réel compris (une case de grille peut être plus haute)
  const pageBox = (sel, i = 0) => p.evaluate(([sel, i]) => {
    const el = document.querySelectorAll(sel)[i]; if (!el) return null;
    const r = el.getBoundingClientRect(); let bottom = r.top;
    for (const c of el.children) bottom = Math.max(bottom, c.getBoundingClientRect().bottom);
    return { x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height, content: bottom - r.top };
  }, [sel, i]);
  await shot('01-couverture.jpg');
  await p.locator('main > section').first().screenshot({ path: name('02-carte.jpg'), type: 'jpeg', quality: 86 });
  const vus = await pageBox('section.vus');
  await shot('03-planches.jpg', { fullPage: true, clip: { x: 0, y: vus.y - 10, width: 1280, height: Math.min(vus.height + 10, 1180) } });
  // la planche la plus parlante : vue ET entendue, sinon la première "sûr"
  const pick = p.locator('section.vus article.plate:has(.song)').first();
  const sel = (await pick.count()) ? 'section.vus article.plate:has(.song)' : 'section.vus article.plate:has(.conf.sur)';
  const pb = await pageBox(sel);
  await shot('04-planche.jpg', { fullPage: true, quality: 90, clip: { x: pb.x - 12, y: pb.y - 8, width: pb.width + 24, height: pb.content + 24 } });
  // les chants, le premier en cours de lecture
  await p.evaluate(() => {
    const s = document.querySelectorAll('article.plate.son .song')[0];
    if (s) { s.classList.add('playing'); s.querySelector('.play').textContent = '❚❚';
             s.querySelector('.cursor').style.left = (54 + (s.clientWidth - 54) * 0.42) + 'px'; }
  });
  const son = await pageBox('article.plate.son');
  await shot('05-chants.jpg', { fullPage: true, clip: { x: 0, y: son.y - 90, width: 1280, height: Math.min(1100, son.height + 140) } });
  await p.evaluate(() => { const s = document.querySelector('.song.playing'); if (s) { s.classList.remove('playing'); s.querySelector('.play').textContent = '▶'; } });
  await p.locator('section.journal').screenshot({ path: name('06-journal.jpg'), type: 'jpeg', quality: 86 });
  // les décisions de l'agent : les quatre comportements, les outils choisis et la première rangée de dossiers
  const dec = await pageBox('section.decisions');
  if (dec) await shot('06-decisions.jpg', { fullPage: true, clip: { x: 0, y: dec.y - 10, width: 1280, height: Math.min(dec.height + 20, 1500) } });
  await ctx.close();

  // téléphone
  ctx = await b.newContext({ ...devices['iPhone 13'] });
  p = await ctx.newPage();
  await ouvre(p); await p.waitForTimeout(1000);
  await p.screenshot({ path: name('07-telephone-couverture.jpg'), type: 'jpeg', quality: 86 });
  await p.locator('section.vus article.plate').first().scrollIntoViewIfNeeded();
  await p.evaluate(() => window.scrollBy(0, -60));
  await p.screenshot({ path: name('08-telephone-planche.jpg'), type: 'jpeg', quality: 86 });
  await ctx.close();

  // matière de la vidéo : page entière à 1280 px CSS x 1,5 = 1920 px, en bandes
  ctx = await b.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5 });
  p = await ctx.newPage();
  await ouvre(p); await p.waitForTimeout(1200);
  const H = await p.evaluate(() => document.documentElement.scrollHeight);
  const bands = [];
  for (let y = 0, i = 0; y < H; y += 3000, i++) {
    const f = path.join(out, `_bande_${i}.png`);
    await p.screenshot({ path: f, fullPage: true, clip: { x: 0, y, width: 1280, height: Math.min(3000, H - y) } });
    bands.push(f);
  }
  const box = (sel, i = 0) => p.evaluate(([sel, i]) => {
    const el = document.querySelectorAll(sel)[i]; if (!el) return null;
    const r = el.getBoundingClientRect(); return { x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height };
  }, [sel, i]);
  const songs = await p.evaluate(() => [...document.querySelectorAll('.song')].map(s => {
    const r = s.getBoundingClientRect(), a = s.closest('article');
    return { x: r.x + 54, y: r.y + window.scrollY, w: r.width - 54, h: r.height, n: a.querySelector('.num').textContent.trim(),
             name: a.querySelector('.name').textContent.trim(), son: a.classList.contains('son') };
  }));
  const plates = await p.evaluate(() => [...document.querySelectorAll('article.plate')].map(a => {
    const r = a.getBoundingClientRect(); return { y: r.y + window.scrollY, h: r.height, son: a.classList.contains('son'),
      n: a.querySelector('.num').textContent.trim(), name: a.querySelector('.name').textContent.trim() }; }));
  const rep = { scale: 1.5, height: H, bands, songs, plates,
    carte: await box('main > section'), vus: await box('section.vus'), mot: await box('.aside'), journal: await box('section.journal') };
  fs.writeFileSync(path.join(out, '_reperes.json'), JSON.stringify(rep, null, 1));
  await b.close();
  console.log('captures :', out, 'hauteur', H);
})();
