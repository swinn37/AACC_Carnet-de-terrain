// Les deux images « avant / après » en tête de la page du projet, à la même taille :
// le dossier de la balade tel qu'il sort du téléphone, et le carnet qu'en fait le PC.
//   node tools/video/dossier-balade.js demo/balade-camargue exemple/pc-rtx5080/camargue-8b.html exemple/captures
// Écrit 00-dossier-balade.jpg (explorateur de fichiers, vraies vignettes) et 00-carnet-fini.jpg
// (les premières planches du carnet), tous deux 1690 x 1110.
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const [, , dossier = 'demo/balade-camargue', carnet = 'exemple/pc-rtx5080/camargue-8b.html', sortie = 'exemple/captures'] =
  process.argv;

const L = 1300; // largeur de rendu en CSS
const F = 1.3; // facteur de pixels : 1690 px de large, assez net pour la page
const H = Math.round((L * 1708) / 2600); // même proportion pour les deux images

const url = (p) => require('url').pathToFileURL(path.resolve(p)).href;

const duree = (f) => {
  try {
    const s = parseFloat(
      execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], {
        encoding: 'utf8',
      })
    );
    return `0:${String(Math.round(s)).padStart(2, '0')}`;
  } catch {
    return '';
  }
};

const photos = fs.readdirSync(path.join(dossier, 'photos')).filter((f) => /\.(jpe?g|png)$/i.test(f)).sort();
const sons = fs.readdirSync(path.join(dossier, 'sons')).filter((f) => /\.(mp3|m4a|wav)$/i.test(f)).sort();
const vus = photos.slice(0, 11); // 11 vignettes, puis une case « +n »

const html = `<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0}
body{width:${L}px;background:#cfcbc4;font:15px/1.4 "Liberation Sans",Arial,sans-serif;color:#2c2c2e}
.fenetre{background:#f7f6f4;border-radius:12px;overflow:hidden}
.barre{display:flex;align-items:center;gap:10px;background:#e9e7e3;border-bottom:1px solid #d6d3cd;padding:12px 18px}
.feux{display:flex;gap:7px}.feux i{width:12px;height:12px;border-radius:50%;display:block}
.chemin{font-size:16px;color:#3b3b3e}.chemin b{font-weight:700}.chemin span{color:#8d8a85}
.corps{padding:20px 24px 26px}
.titre{font-size:13px;letter-spacing:.09em;text-transform:uppercase;color:#8d8a85;margin:4px 0 12px}
.grille{display:grid;grid-template-columns:repeat(4,1fr);gap:16px 18px}
.fichier img{width:100%;height:142px;object-fit:cover;border-radius:4px;display:block;background:#ddd}
.fichier figcaption{font-size:12.5px;color:#6f6c68;margin-top:6px;font-family:"DejaVu Sans Mono",monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.reste{height:142px;border-radius:4px;border:2px dashed #c6c2bb;display:flex;align-items:center;justify-content:center;color:#8d8a85;font-size:22px}
.sons{display:grid;grid-template-columns:repeat(3,1fr);gap:10px 18px}
.son{display:flex;align-items:center;gap:10px;background:#efedea;border:1px solid #e2dfda;border-radius:6px;padding:9px 12px}
.son svg{flex:none}
.son span{font-family:"DejaVu Sans Mono",monospace;font-size:12.5px;color:#4a4845;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.son em{margin-left:auto;font-style:normal;font-size:12.5px;color:#8d8a85}
</style></head><body>
<div class="fenetre">
  <div class="barre">
    <div class="feux"><i style="background:#f0655a"></i><i style="background:#f3bd4e"></i><i style="background:#61c454"></i></div>
    <div class="chemin"><span>Ce PC › Images › </span><b>${path.basename(dossier)}</b></div>
  </div>
  <div class="corps">
    <p class="titre">photos — ${photos.length} fichiers</p>
    <div class="grille">
      ${vus
        .map(
          (f) =>
            `<figure class="fichier"><img src="${url(path.join(dossier, 'photos', f))}"><figcaption>${f}</figcaption></figure>`
        )
        .join('')}
      <div class="fichier"><div class="reste">+${photos.length - vus.length}</div><figcaption>&nbsp;</figcaption></div>
    </div>
    <p class="titre" style="margin-top:24px">enregistrements — ${sons.length} fichiers</p>
    <div class="sons">
      ${sons
        .map(
          (f) =>
            `<div class="son"><svg width="14" height="16" viewBox="0 0 14 16"><path d="M5 1.5 12.5 0v10.2a2.6 2.6 0 1 1-1.6-2.4V2.3L6.6 3.2v9.1A2.6 2.6 0 1 1 5 9.9Z" fill="#8d8a85"/></svg><span>${f}</span><em>${duree(
              path.join(dossier, 'sons', f)
            )}</em></div>`
        )
        .join('')}
    </div>
  </div>
</div>
</body></html>`;

(async () => {
  fs.mkdirSync(sortie, { recursive: true });
  const b = await chromium.launch();

  // 1. le dossier de la balade
  const tmp = path.join(require('os').tmpdir(), 'dossier-balade.html');
  fs.writeFileSync(tmp, html);
  let p = await b.newPage({ viewport: { width: L, height: H }, deviceScaleFactor: F });
  await p.goto(url(tmp));
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(200);
  await p.screenshot({ path: path.join(sortie, '00-dossier-balade.jpg'), type: 'jpeg', quality: 88 });
  await p.close();

  // 2. le carnet fini : le début des planches, à la même taille
  const LC = 1000; // deux planches par ligne
  p = await b.newPage({ viewport: { width: LC, height: Math.round((LC * H) / L) }, deviceScaleFactor: (F * L) / LC });
  await p.goto(url(carnet));
  await p.waitForTimeout(1500);
  const y = await p.evaluate(() => Math.round(document.querySelector('section.vus').getBoundingClientRect().top + scrollY));
  await p.screenshot({
    path: path.join(sortie, '00-carnet-fini.jpg'),
    type: 'jpeg',
    quality: 88,
    fullPage: true,
    clip: { x: 0, y: y - 8, width: LC, height: Math.round((LC * H) / L) },
  });
  await p.close();

  await b.close();
  console.log(path.join(sortie, '00-dossier-balade.jpg'), path.join(sortie, '00-carnet-fini.jpg'));
})();
