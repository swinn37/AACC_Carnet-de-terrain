// Filme l'appli locale pendant une vraie balade : on glisse le dossier, l'agent travaille, on répond à ses questions,
// le carnet arrive. Les réponses viennent de la vérité de la balade d'exemple (ground_truth.json).
//   python -m carnet.appli --sans-navigateur --sans-voix --cache sortie/_cache --port 8770
//   node tools/video/appli.js http://127.0.0.1:8770/ sortie/_depot/Camargue demo/balade-camargue/ground_truth.json sortie/_film
// Écrit les images de l'écran (screencast de Chromium, avec leur heure), le trajet de la souris et les moments clés
// (film.json) ; tools/video/video_appli.py en fait la vidéo.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const [, , URL, DOSSIER, VERITE, OUT, LIEU = 'Camargue'] = process.argv;
const W = 1600, H = 900; // images de 1600 x 900 : le screencast donne la fenêtre en pixels CSS
const verite = JSON.parse(fs.readFileSync(VERITE, 'utf8'));
fs.mkdirSync(path.join(OUT, 'images'), { recursive: true });
const film = { images: [], souris: [], moments: [], questions: [] };
const now = () => Date.now() / 1000;
const pause = (s) => new Promise((ok) => setTimeout(ok, s * 1000));
const moment = (nom, extra = {}) => { film.moments.push({ nom, t: now(), ...extra }); console.log(nom, JSON.stringify(extra)); };

(async () => {
  const b = await chromium.launch({ args: ['--mute-audio'] });
  const ctx = await b.newContext({ viewport: { width: W, height: H }, locale: 'fr-FR' });
  const p = await ctx.newPage();
  const cdp = await ctx.newCDPSession(p);
  let n = 0;
  cdp.on('Page.screencastFrame', async (f) => {
    const nom = `${String(n++).padStart(6, '0')}.jpg`;
    fs.writeFileSync(path.join(OUT, 'images', nom), Buffer.from(f.data, 'base64'));
    film.images.push({ f: nom, t: f.metadata.timestamp });
    await cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
  });

  // la souris : Playwright ne la dessine pas, on note son trajet et video_appli.py la dessine
  let sx = W * 0.62, sy = H * 1.05;
  async function aller(x, y, duree = 0.8) {
    const x0 = sx, y0 = sy, k = Math.max(8, Math.round(duree * 40));
    for (let i = 1; i <= k; i++) {
      const u = i / k, e = u * u * (3 - 2 * u);
      sx = x0 + (x - x0) * e; sy = y0 + (y - y0) * e;
      await p.mouse.move(sx, sy);
      film.souris.push({ t: now(), x: sx, y: sy });
      await pause(duree / k);
    }
  }
  async function cliquer(loc, duree = 0.8) {
    await loc.scrollIntoViewIfNeeded();
    const r = await loc.boundingBox();
    await aller(r.x + r.width * 0.45, r.y + r.height * 0.55, duree);
    await pause(0.35);
    film.souris.push({ t: now(), x: sx, y: sy, clic: true });
    await p.mouse.down(); await pause(0.08); await p.mouse.up();
  }

  await p.goto(URL);
  await p.waitForSelector('#accueil:not([hidden])');
  await p.evaluate(() => document.fonts.ready);
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: W, maxHeight: H });
  moment('accueil');
  await pause(2.5);

  // le lieu, puis le dossier glissé depuis le bas de l'écran (un vrai glisser-déposer, comme depuis l'explorateur)
  await cliquer(p.locator('#lieu'));
  await pause(0.3);
  await p.keyboard.type(LIEU, { delay: 110 });
  await pause(0.8);
  const zone = await p.locator('.depot').boundingBox();
  const data = { items: [], files: [path.resolve(DOSSIER)], dragOperationsMask: 1 };
  sx = W * 0.55; sy = H + 40;
  moment('glisse');
  const cible = [zone.x + zone.width * 0.62, zone.y + zone.height * 0.55];
  const k = 40;
  let entre = false;
  for (let i = 1; i <= k; i++) {
    const u = i / k, e = u * u * (3 - 2 * u);
    const x = W * 0.55 + (cible[0] - W * 0.55) * e, y = H + 40 + (cible[1] - H - 40) * e;
    sx = x; sy = y;
    film.souris.push({ t: now(), x, y, dossier: true });
    if (y < H) await cdp.send('Input.dispatchDragEvent', { type: entre ? 'dragOver' : 'dragEnter', x, y, data });
    entre ||= y < H;
    await pause(1.4 / k);
  }
  await pause(0.5);
  film.souris.push({ t: now(), x: sx, y: sy, dossier: true });
  // ponytail: un dossier lâché par CDP n'est pas lisible par la page (EncodingError) ; on lâche le glisser et on passe
  // le même dossier par le champ « Choisir le dossier », qui mène à la même fonction envoyer()
  await cdp.send('Input.dispatchDragEvent', { type: 'dragCancel', x: sx, y: sy, data });
  await p.evaluate(() => document.body.classList.remove('survol'));
  await p.setInputFiles('#dossier', path.resolve(DOSSIER));
  film.souris.push({ t: now() + 0.05, x: sx, y: sy });
  moment('depose');
  await p.waitForSelector('#atelier:not([hidden])', { timeout: 60000 });
  moment('atelier');
  await pause(0.5);
  await aller(W * 0.93, H * 0.7, 0.7); // la souris s'écarte : une question peut s'ouvrir sous elle

  // l'agent travaille ; à chaque question, on regarde, puis on répond comme la balade le dit
  const fichier = (u) => decodeURIComponent(u.split('#')[0].split('?')[0].split('/').pop());
  let deja = new Set(), peint = false, enquete = false;
  for (;;) {
    const etat = await p.evaluate(() => ({
      q: document.querySelector('#question').open && typeof attente !== 'undefined' && attente ? attente : null,
      pret: typeof carnetPret !== 'undefined' && carnetPret,
      arret: !document.querySelector('#vue-arret').hidden,
      peint: document.querySelectorAll('.fiche.peinte').length,
      enquete: !!document.querySelector('#tableau:not([hidden])'),
    }));
    if (etat.arret) { moment('arret'); break; }
    if (etat.pret) { moment('carnet'); break; }
    if (etat.enquete && !enquete) { enquete = true; moment('enquete'); }  // le tableau de bord de l'enquête s'ouvre
    if (etat.peint && !peint) { peint = true; moment('peinture'); }
    if (etat.q && !deja.has(etat.q.id)) {
      const q = etat.q; deja.add(q.id);
      const nom = fichier(q.fichier), v = q.genre === 'photo' ? verite.photos[nom] : verite.sons[nom];
      const premiere = film.questions.length === 0;
      moment('question', { id: q.id, genre: q.genre, fichier: nom });
      await pause(premiere ? 4.5 : 2.5);
      let rep;
      if (q.genre === 'photo') {
        const bon = v && q.candidats.find((c) => c.sci === v.sci || v.sci.startsWith(c.sci + ' '));
        if (bon) {
          rep = bon.sci;
          await cliquer(p.locator(`#q-choix button[data-reponse="${bon.sci}"]`));
        } else if (v) { // le bon nom n'est pas parmi ses idées : on le tape
          await cliquer(p.locator('#q-nom'));
          await p.keyboard.type((v.fr || v.sci).toLowerCase(), { delay: 100 });
          const sug = p.locator('#q-suggestions button').first();
          await sug.waitFor({ timeout: 8000 }).catch(() => {});
          await pause(1.0);
          rep = await sug.getAttribute('data-reponse').catch(() => null);
          if (rep) await cliquer(sug); else await cliquer(p.locator('button[data-reponse=""]'));
        } else {
          rep = ''; await cliquer(p.locator('button[data-reponse=""]'));
        }
      } else {
        rep = v && v.sci === q.sci ? 'oui' : 'non';
        await cliquer(p.locator(`#q-choix button[data-reponse="${rep}"]`));
      }
      film.questions.push({ ...q, reponse: rep, verite: v ? v.sci : null });
      moment('reponse', { id: q.id, reponse: rep });
      await aller(W * 0.93, H * 0.7, 0.7);
    }
    await pause(0.2);
  }

  // le carnet : on le feuillette dans l'appli
  await pause(3.5);
  const cadre = await p.locator('#carnet').boundingBox();
  if (cadre) {
    await aller(cadre.x + cadre.width * 0.6, cadre.y + cadre.height * 0.5, 0.9);
    moment('feuillette');
    for (let i = 0; i < 70; i++) { await p.mouse.wheel(0, 40); await pause(0.05); }
    await pause(2.5);
    for (let i = 0; i < 90; i++) { await p.mouse.wheel(0, 40); await pause(0.05); }
    await pause(2.5);
    for (let i = 0; i < 90; i++) { await p.mouse.wheel(0, 40); await pause(0.05); }
    await pause(3);
  }
  moment('fin');
  await cdp.send('Page.stopScreencast');
  await pause(0.5);
  fs.writeFileSync(path.join(OUT, 'film.json'), JSON.stringify(film, null, 1));
  await b.close();
})();
