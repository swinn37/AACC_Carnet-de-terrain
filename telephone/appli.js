// Carnet de terrain, le compagnon de balade : la trace GPS, les photos, les vidéos et les sons, gardés dans le
// téléphone sans réseau ; au retour, tout part au PC par le Wi-Fi de la maison (ou dans une copie .zip).
"use strict";

const $ = (s, el = document) => el.querySelector(s);
function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...kids.flat().filter((x) => x != null && x !== false));
  return el;
}
const deux = (n) => String(n).padStart(2, "0");
const nombre = (x, d = 1) => x.toFixed(d).replace(".", ",");
const octets = (n) => (n > 1e9 ? `${nombre(n / 1e9)} Go` : n > 1e6 ? `${Math.round(n / 1e6)} Mo` : `${Math.max(1, Math.round(n / 1e3))} ko`);
const heure = (t) => { const d = new Date(t); return `${d.getHours()} h ${deux(d.getMinutes())}`; };
const jour = (t) => new Date(t).toLocaleDateString("fr-FR", {weekday: "long", day: "numeric", month: "long"});
const duree = (ms) => { const m = Math.floor(ms / 60000); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${deux(m % 60)}`; };
const distanceTexte = (m) => (m < 1000 ? `${Math.round(m / 10) * 10} m` : `${nombre(m / 1000)} km`);
const tampon = (t) => { const d = new Date(t); return `${d.getFullYear()}${deux(d.getMonth() + 1)}${deux(d.getDate())}_${deux(d.getHours())}${deux(d.getMinutes())}${deux(d.getSeconds())}`; };

function metres(a, b) {  // [t, lat, lon] ou {lat, lon}
  const [la1, lo1] = Array.isArray(a) ? [a[1], a[2]] : [a.lat, a.lon];
  const [la2, lo2] = Array.isArray(b) ? [b[1], b[2]] : [b.lat, b.lon];
  const r = Math.PI / 180, x = (lo2 - lo1) * r * Math.cos(((la1 + la2) / 2) * r), y = (la2 - la1) * r;
  return Math.hypot(x, y) * 6371000;
}

/* ---------- la mémoire du téléphone (IndexedDB) : les balades, et chaque photo, vidéo ou son ---------- */
const base = await new Promise((ok, ko) => {
  const r = indexedDB.open("carnet-de-terrain", 1);
  r.onupgradeneeded = () => {
    r.result.createObjectStore("balades", {keyPath: "id"});
    r.result.createObjectStore("medias", {keyPath: "id"}).createIndex("balade", "balade");
  };
  r.onsuccess = () => ok(r.result);
  r.onerror = () => ko(r.error);
});
function demande(magasin, mode, faire) {
  return new Promise((ok, ko) => {
    const tx = base.transaction(magasin, mode);
    const r = faire(tx.objectStore(magasin));
    tx.oncomplete = () => ok(r && r.result);
    tx.onerror = tx.onabort = () => ko(tx.error || new Error("mémoire du téléphone"));
  });
}
const toutes = () => demande("balades", "readonly", (s) => s.getAll());
const garder = (magasin, obj) => demande(magasin, "readwrite", (s) => s.put(obj));
const mediasDe = (id) => demande("medias", "readonly", (s) => s.index("balade").getAll(id));
async function oublier(id) {
  const ms = await mediasDe(id);
  await demande("medias", "readwrite", (s) => { for (const m of ms) s.delete(m.id); });
  await demande("balades", "readwrite", (s) => s.delete(id));
}

/* ---------- le PC : son adresse sur le réseau de la maison et la clé, données par son QR code ---------- */
function lireLien(texte) {
  try {
    const u = new URL(texte, location.href);
    const p = new URLSearchParams(u.hash.slice(1));
    const adresse = (p.get("pc") || "").trim(), cle = (p.get("cle") || "").replace(/[^A-Za-z0-9]/g, "").toUpperCase();
    if (/^[\w.-]+:\d+$/.test(adresse) && cle.length >= 6) return {adresse, cle};
  } catch { /* pas un lien du PC */ }
  return null;
}
const lirePC = () => { try { return JSON.parse(localStorage.getItem("carnet.pc")); } catch { return null; } };
function garderPC(p) { localStorage.setItem("carnet.pc", JSON.stringify(p)); majPC(); }
const venu = lireLien(location.href);
if (venu) { garderPC(venu); history.replaceState(null, "", location.pathname); }

/* ---------- la sortie préparée sur le PC : sa liste « à guetter », arrivée par son QR code (#guetter=...) ---------- */
async function lireSortie(texte) {
  try {
    const p = new URLSearchParams(new URL(texte, location.href).hash.slice(1));
    const brut = (p.get("guetter") || "").replace(/-/g, "+").replace(/_/g, "/");
    if (!brut || !("DecompressionStream" in window)) return null;
    const octets = Uint8Array.from(atob(brut + "=".repeat((4 - brut.length % 4) % 4)), (c) => c.charCodeAt(0));
    const flux = new Blob([octets]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
    const s = JSON.parse(await new Response(flux).text());
    return s && s.i && Array.isArray(s.p) ? {...s, coches: []} : null;
  } catch { return null; }
}
const lireGuetter = () => { try { return JSON.parse(localStorage.getItem("carnet.sortie")); } catch { return null; } };
function garderGuetter(s) {
  if (s) localStorage.setItem("carnet.sortie", JSON.stringify(s)); else localStorage.removeItem("carnet.sortie");
  majSortie();
}
const sortieVenue = await lireSortie(location.href);
if (sortieVenue) { garderGuetter(sortieVenue); history.replaceState(null, "", location.pathname); }

function listeGuetter(s, el) {
  const coche = (nom, e) => {
    const t = lireGuetter() || s;
    t.coches = e.target.checked ? [...new Set([...(t.coches || []), nom])] : (t.coches || []).filter((x) => x !== nom);
    localStorage.setItem("carnet.sortie", JSON.stringify(t));
    e.target.closest("li").classList.toggle("vu", e.target.checked);
    majCompte();
  };
  const ligne = (nom, quoi) => h("li", {class: (s.coches || []).includes(nom) ? "vu" : ""},
    h("input", {type: "checkbox", checked: (s.coches || []).includes(nom), "aria-label": `Vu : ${nom}`, onchange: (e) => coche(nom, e)}),
    nom, quoi ? h("small", {}, quoi) : null);
  el.replaceChildren(h("ul", {class: "guetter"}, s.p.map(([nom, quoi]) => ligne(nom, quoi))),
    ...(s.g || []).filter(([, noms]) => noms.length).flatMap(([titre, noms]) => [h("h3", {}, titre), h("ul", {class: "guetter"}, noms.map((n) => ligne(n)))]));
}
function majCompte() {
  const s = lireGuetter();
  if (s) $("#guetter-compte").textContent = `(${(s.coches || []).length} sur ${s.p.length + (s.g || []).reduce((n, [, l]) => n + l.length, 0)})`;
}
function majSortie() {
  const s = lireGuetter();
  $("#carte-sortie").hidden = !s;
  if (!s) return;
  const d = new Date(`${s.d}T12:00`);
  $("#sortie-quand").textContent = `${s.l}, ${d.toLocaleDateString("fr-FR", {weekday: "long", day: "numeric", month: "long"})} : ${s.p.length} espèces à guetter. La liste te suit pendant la balade.`;
  $("#sortie-paris").replaceChildren(...s.p.map(([nom, quoi]) => h("li", {}, nom, h("small", {}, quoi))));
  if (!$("#nom").value) $("#nom").placeholder = s.l;
}
$("#sortie-oublier").addEventListener("click", () => garderGuetter(null));
function montrerGuetter(b) {
  const s = lireGuetter();
  const ok = s && (!b.preparation || b.preparation === s.i);
  $("#a-guetter").hidden = !ok;
  if (!ok) return;
  listeGuetter(s, $("#guetter-liste"));
  majCompte();
}

class Souci extends Error {}
async function auPC(chemin, options = {}) {
  const p = lirePC();
  if (!p) throw new Souci("Relie d'abord le téléphone au PC : scanne le code qu'il affiche.");
  let r;
  try {
    // le PC est sur le réseau local, en http : Chrome le permet à une page https quand on le déclare (Local Network Access)
    r = await fetch(`http://${p.adresse}/telephone/${chemin}`, {
      ...options, mode: "cors", cache: "no-store", targetAddressSpace: "local", headers: {"X-Cle": p.cle, ...(options.headers || {})}});
  } catch {
    throw new Souci(await pourquoiInjoignable(p));
  }
  const corps = await r.json().catch(() => ({}));
  if (r.status === 403) throw new Souci(corps.raison || "Le PC refuse ce téléphone : scanne à nouveau son code.");
  if (!r.ok) throw Object.assign(new Souci(corps.raison || `Le PC répond ${r.status}.`), {corps});
  return corps;
}
async function pourquoiInjoignable(p) {
  try {
    if ((await navigator.permissions.query({name: "local-network"})).state === "denied")
      return "Le téléphone interdit à l'appli de parler aux appareils de la maison : dans les réglages du site, autorise « Réseau local », puis réessaie.";
  } catch { /* permission inconnue de ce navigateur */ }
  if (location.protocol === "https:" && !("targetAddressSpace" in Request.prototype))
    return "Ce navigateur ne sait pas envoyer directement au PC. Prends Chrome à jour, ou fais une copie .zip et glisse-la sur le PC.";
  return `Je ne trouve pas le PC (${p.adresse}). Il faut le même Wi-Fi, et sur le PC, Carnet de terrain ouvert sur « Recevoir du téléphone ». Si Windows a demandé d'autoriser Python, réponds oui.`;
}

function majPC(message, ok) {
  const p = lirePC();
  $("#pc-texte").textContent = p
    ? `Relié au PC ${p.adresse.split(":")[0]}. De retour à la maison, sur le même Wi-Fi, touche « Envoyer au PC » sous la balade.`
    : "Pas encore relié. Sur le PC, ouvre Carnet de terrain, clique « Recevoir du téléphone » et scanne le code qui s'affiche.";
  $("#pc-tester").hidden = !p;
  $("#pc-scanner").textContent = p ? "Relier un autre PC" : "Scanner le code du PC";
  if (p) { $("#pc-adresse").value = p.adresse; $("#pc-cle").value = p.cle.replace(/^(.{4})/, "$1-"); }
  const m = $("#pc-message");
  m.hidden = !message;
  m.textContent = message || "";
  m.className = "message " + (ok ? "ok" : ok === false ? "ko" : "discret");
}
$("#pc-tester").addEventListener("click", async () => {
  majPC("J'appelle le PC…");
  try { await auPC("bonjour"); majPC("Le PC répond : tout est prêt pour l'envoi.", true); }
  catch (e) { majPC(e.message, false); }
});
$("#pc-garder").addEventListener("click", () => {
  const p = lireLien(`#pc=${encodeURIComponent($("#pc-adresse").value.trim())}&cle=${encodeURIComponent($("#pc-cle").value)}`);
  if (!p) return majPC("L'adresse ressemble à 192.168.1.20:8766 et la clé à ABCD-2345.", false);
  garderPC(p);
  $("#pc-main").open = false;
});

// le code du PC lu par la caméra, sans quitter l'appli (sinon : l'appareil photo du téléphone ouvre le lien)
$("#pc-scanner").addEventListener("click", async () => {
  if (!("BarcodeDetector" in window)) {
    $("#pc-main").open = true;
    return majPC("Ce téléphone ne lit pas les codes ici : scanne-le avec l'appareil photo, ou recopie l'adresse et la clé.");
  }
  const d = $("#scanner"), v = $("video", d);
  let flux;
  try { flux = await navigator.mediaDevices.getUserMedia({video: {facingMode: "environment"}}); }
  catch { return majPC("Sans la caméra, scanne le code avec l'appareil photo du téléphone.", false); }
  let fini = false;
  const fermer = () => { fini = true; flux.getTracks().forEach((t) => t.stop()); if (d.open) d.close(); };
  d.addEventListener("close", fermer, {once: true});
  $("#scanner-fermer").onclick = fermer;
  d.showModal();
  v.srcObject = flux;
  await v.play().catch(() => {});
  const lecteur = new BarcodeDetector({formats: ["qr_code"]});
  while (!fini) {
    try {
      for (const c of await lecteur.detect(v)) {
        const p = lireLien(c.rawValue);
        if (p) { fermer(); garderPC(p); return majPC("Relié ! Touche « Tester la liaison » pour vérifier.", true); }
      }
    } catch { /* image pas prête */ }
    await new Promise((r) => setTimeout(r, 250));
  }
});

/* ---------- la balade en cours : la trace GPS ---------- */
let balade = null;      // la balade en cours, telle qu'en mémoire
let position = null;    // la dernière position connue
let veille = null, sauvegarde = null, minuteur = null, verrou = null;
const recolte = [];     // ce qui a été gardé, pour le dessin et la bande du bas

function suivreGPS() {
  if (veille !== null || !("geolocation" in navigator)) return;
  veille = navigator.geolocation.watchPosition(surPosition, surErreurGPS, {enableHighAccuracy: true, maximumAge: 0, timeout: 60000});
}
function arreterGPS() {
  if (veille !== null) navigator.geolocation.clearWatch(veille);
  veille = null;
}
function surPosition(p) {
  const c = p.coords;
  position = {t: p.timestamp || Date.now(), lat: c.latitude, lon: c.longitude, acc: c.accuracy, alt: c.altitude};
  const gps = $("#gps");
  gps.className = "gps";
  gps.textContent = c.accuracy <= 40 ? `GPS précis à ${Math.round(c.accuracy)} m · ${balade ? balade.trace.length : 0} points`
                                     : `GPS imprécis (${Math.round(c.accuracy)} m) : je n'en garde rien pour l'instant`;
  if (!balade || c.accuracy > 40) return dessiner();
  const tr = balade.trace, dernier = tr[tr.length - 1];
  // à l'arrêt, le GPS tremble : un point neuf seulement si l'on a vraiment bougé (ou toutes les deux minutes)
  if (dernier && metres(dernier, position) < Math.max(8, c.accuracy / 2) && position.t - dernier[0] < 120000) return dessiner();
  if (dernier) balade.metres += metres(dernier, position);
  tr.push([position.t, +position.lat.toFixed(7), +position.lon.toFixed(7), Math.round(c.accuracy),
           c.altitude == null ? null : Math.round(c.altitude)]);
  gps.textContent = `GPS précis à ${Math.round(c.accuracy)} m · ${tr.length} points`;
  majChrono();
  plusTard();
  dessiner();
}
function surErreurGPS(e) {
  const gps = $("#gps");
  gps.className = "gps ko";
  gps.textContent = e.code === 1
    ? "La position est refusée : autorise-la pour ce site dans les réglages du téléphone, sinon pas de carte."
    : "J'attends le GPS… (à découvert, il le trouve plus vite)";
}
function plusTard() {  // la trace est recopiée en mémoire au plus toutes les 10 secondes
  if (sauvegarde) return;
  sauvegarde = setTimeout(() => { sauvegarde = null; if (balade) garder("balades", balade); }, 10000);
}
function sauverMaintenant() {
  clearTimeout(sauvegarde);
  sauvegarde = null;
  if (balade) return garder("balades", balade);
}
addEventListener("pagehide", sauverMaintenant);
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "hidden") sauverMaintenant();
  else if (balade) garderEcran();
});

async function garderEcran() {
  if (!balade || !$("#ecran").checked || !("wakeLock" in navigator) || verrou) return;
  try {
    verrou = await navigator.wakeLock.request("screen");
    verrou.addEventListener("release", () => { verrou = null; });
  } catch { verrou = null; }
}
$("#ecran").addEventListener("change", (e) => {
  localStorage.setItem("carnet.ecran", e.target.checked ? "1" : "0");
  if (e.target.checked) garderEcran(); else verrou?.release();
});
$("#ecran").checked = localStorage.getItem("carnet.ecran") !== "0";

/* ---------- le dessin du chemin, à l'encre ---------- */
function dessinerSur(canvas, trace, medias, ici) {
  const r = devicePixelRatio || 1, w = canvas.clientWidth, hh = canvas.clientHeight;
  if (!w || !hh) return;
  canvas.width = w * r; canvas.height = hh * r;
  const c = canvas.getContext("2d");
  c.scale(r, r);
  const pts = trace.map((p) => ({lat: p[1], lon: p[2]})).concat(medias.filter((m) => m.lat != null), ici ? [ici] : []);
  if (!pts.length) {
    c.fillStyle = "#7a5c42"; c.font = "italic 15px Fell, Georgia, serif"; c.textAlign = "center";
    c.fillText("Le chemin se dessinera ici.", w / 2, hh / 2);
    return;
  }
  const lat0 = pts.reduce((a, p) => a + p.lat, 0) / pts.length, k = Math.cos((lat0 * Math.PI) / 180);
  const xs = pts.map((p) => p.lon * k), ys = pts.map((p) => -p.lat);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const m = 22, e = Math.min((w - 2 * m) / Math.max(x1 - x0, 2e-4), (hh - 2 * m) / Math.max(y1 - y0, 2e-4));
  const ox = (w - (x1 - x0) * e) / 2, oy = (hh - (y1 - y0) * e) / 2;
  const P = (p) => [ox + (p.lon * k - x0) * e, oy + (-p.lat - y0) * e];
  if (trace.length > 1) {
    c.lineCap = c.lineJoin = "round";
    c.beginPath();
    trace.forEach((p, i) => { const [x, y] = P({lat: p[1], lon: p[2]}); i ? c.lineTo(x, y) : c.moveTo(x, y); });
    c.strokeStyle = "rgba(200,80,90,.28)"; c.lineWidth = 9; c.stroke();
    c.setLineDash([1, 6]); c.strokeStyle = "#a3333d"; c.lineWidth = 2.6; c.stroke(); c.setLineDash([]);
  }
  if (trace.length) {
    const [x, y] = P({lat: trace[0][1], lon: trace[0][2]});
    c.fillStyle = "#33271d"; c.font = "16px Caveat, cursive"; c.textAlign = "center"; c.fillText("départ", x, y - 9);
  }
  for (const md of medias) {
    if (md.lat == null) continue;
    const [x, y] = P(md);
    c.beginPath(); c.arc(x, y, 5.5, 0, 7);
    c.fillStyle = "#fbf6ea"; c.fill(); c.lineWidth = 2;
    c.strokeStyle = md.type === "photo" ? "#2f6b4f" : md.type === "son" ? "#2f5d8a" : "#9a6a17"; c.stroke();
  }
  if (ici) {
    const [x, y] = P(ici);
    c.beginPath(); c.arc(x, y, Math.max(4, Math.min(30, ici.acc * e * 1e-5 * 0.9)), 0, 7);
    c.fillStyle = "rgba(71,71,138,.12)"; c.fill();
    c.beginPath(); c.arc(x, y, 4, 0, 7); c.fillStyle = "#47478a"; c.fill();
  }
}
const dessiner = () => balade && dessinerSur($("#trace"), balade.trace, recolte, position);
addEventListener("resize", dessiner);

function majChrono() {
  if (!balade) return;
  $("#chrono").textContent = duree(Date.now() - balade.debut);
  $("#km").textContent = distanceTexte(balade.metres);
}

/* ---------- photos, vidéos, sons : chacun garde son heure et sa position ---------- */
const EXT = {"image/jpeg": "jpg", "image/png": "png", "image/heic": "heic", "image/heif": "heic", "image/webp": "webp",
  "video/mp4": "mp4", "video/quicktime": "mov", "video/webm": "webm", "video/3gpp": "3gp", "video/x-matroska": "mkv",
  "audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav", "audio/mpeg": "mp3", "audio/mp4": "m4a", "audio/x-m4a": "m4a",
  "audio/aac": "aac", "audio/ogg": "ogg", "audio/flac": "flac"};
const PERMIS = {photo: ["jpg", "jpeg", "png", "heic", "webp"], video: ["mp4", "mov", "webm", "3gp", "mkv"], son: ["wav", "mp3", "m4a", "aac", "ogg", "flac"]};
const CATEGORIE = {photo: "photos", video: "videos", son: "sons"};

function positionA(t) {  // la position du moment, si le GPS l'a vue il y a moins de trois minutes
  return position && Math.abs(position.t - t) < 180000 && position.acc <= 60 ? position : null;
}
async function nomLibre(b, type, t, ext, suffixe = "") {
  const pris = new Set((await mediasDe(b.id)).map((m) => m.fichier));
  let nom = `${CATEGORIE[type]}/${tampon(t)}${suffixe}.${ext}`;
  for (let i = 2; pris.has(nom); i++) nom = `${CATEGORIE[type]}/${tampon(t)}${suffixe}-${i}.${ext}`;
  return nom;
}
async function ajouter(b, blob, type, t, origine, nom) {
  const ext = (EXT[blob.type] || (nom || "").split(".").pop() || "").toLowerCase();
  if (!PERMIS[type].includes(ext)) throw new Souci(`Je ne sais pas garder ce format (${blob.type || ext}).`);
  const ici = origine === "galerie" ? null : positionA(t);
  const m = {id: crypto.randomUUID(), balade: b.id, type, origine, t, tz: new Date(t).getTimezoneOffset(),
    lat: ici ? ici.lat : null, lon: ici ? ici.lon : null, acc: ici ? Math.round(ici.acc) : null,
    fichier: await nomLibre(b, type, t, ext), taille: blob.size, envoye: false, blob};
  await garder("medias", m);
  return m;
}
function montrerRecolte(m) {
  recolte.push(m);
  const li = h("li", {class: m.lat == null ? "sans-gps" : "", title: m.lat == null ? "position à retrouver par la trace" : ""});
  if (m.type === "photo") li.append(h("img", {src: URL.createObjectURL(m.blob), alt: "photo"}));
  else li.append(h("span", {class: m.type}, m.type === "son" ? `son\n${Math.round(m.duree || 0)} s` : "vidéo"));
  $("#recolte").prepend(li);
  dessiner();
}

let avant = 0;  // l'heure où l'on a touché « Photo » : la photo est prise juste après
$("#b-photo").addEventListener("click", () => { avant = Date.now(); $("#in-photo").click(); });
$("#b-video").addEventListener("click", () => { avant = Date.now(); $("#in-video").click(); });
for (const [entree, type] of [["#in-photo", "photo"], ["#in-video", "video"]]) {
  $(entree).addEventListener("change", async (e) => {
    for (const f of e.target.files) {
      // l'heure du fichier, si elle tombe pendant la prise de vue ; sinon, maintenant
      const t = f.lastModified >= avant - 5000 && f.lastModified <= Date.now() + 5000 ? f.lastModified : Date.now();
      try { montrerRecolte(await ajouter(balade, f, type, t, "appareil", f.name)); }
      catch (ex) { alerte(ex.message); }
    }
    e.target.value = "";
  });
}
function alerte(texte) {
  const g = $("#gps");
  g.className = "gps ko";
  g.textContent = texte;
}

/* le magnétophone : du WAV sans compression ni réduction de bruit, coupé en tranches de cinq minutes */
const TRANCHE = 300;
let mag = null;
async function ecouter() {
  const ctx = (() => { try { return new AudioContext({sampleRate: 32000}); } catch { return new AudioContext(); } })();
  let flux;
  try {
    flux = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: 1}});
  } catch {
    ctx.close();
    return alerte("Le micro est refusé : autorise-le pour ce site dans les réglages du téléphone.");
  }
  let contexte = ctx, source;
  try { source = contexte.createMediaStreamSource(flux); }
  catch { contexte.close(); contexte = new AudioContext(); source = contexte.createMediaStreamSource(flux); }
  await contexte.audioWorklet.addModule("magneto.js");
  const noeud = new AudioWorkletNode(contexte, "magneto");
  const muet = contexte.createGain();
  muet.gain.value = 0;
  source.connect(noeud).connect(muet).connect(contexte.destination);
  await contexte.resume();
  mag = {contexte, flux, noeud, morceaux: [], n: 0, sr: contexte.sampleRate, debut: Date.now(), tranche: Date.now(), crete: 0, ecrit: Promise.resolve()};
  noeud.port.onmessage = (e) => {
    const f = e.data, i16 = new Int16Array(f.length);
    let crete = 0;
    for (let i = 0; i < f.length; i++) {
      const v = Math.max(-1, Math.min(1, f[i]));
      i16[i] = v < 0 ? v * 32768 : v * 32767;
      if (Math.abs(v) > crete) crete = Math.abs(v);
    }
    mag.morceaux.push(i16);
    mag.n += i16.length;
    mag.crete = Math.max(crete, mag.crete * 0.85);
    if (mag.n >= TRANCHE * mag.sr) couper();
  };
  $("#magneto").hidden = false;
  $("#b-son").classList.add("ecoute");
  $("#b-son").lastChild.textContent = "J'écoute";
  garderEcran();
}
function wav(morceaux, n, sr) {
  const t = new DataView(new ArrayBuffer(44));
  const ecrire = (o, s) => { for (let i = 0; i < s.length; i++) t.setUint8(o + i, s.charCodeAt(i)); };
  ecrire(0, "RIFF"); t.setUint32(4, 36 + n * 2, true); ecrire(8, "WAVE"); ecrire(12, "fmt ");
  t.setUint32(16, 16, true); t.setUint16(20, 1, true); t.setUint16(22, 1, true); t.setUint32(24, sr, true);
  t.setUint32(28, sr * 2, true); t.setUint16(32, 2, true); t.setUint16(34, 16, true); ecrire(36, "data"); t.setUint32(40, n * 2, true);
  return new Blob([t, ...morceaux], {type: "audio/wav"});
}
function couper() {  // la tranche en cours part en mémoire ; l'écoute continue
  if (!mag || !mag.n) return mag ? mag.ecrit : Promise.resolve();
  const {morceaux, n, sr, tranche} = mag;
  mag.morceaux = []; mag.n = 0; mag.tranche = Date.now();
  const b = balade;
  mag.ecrit = mag.ecrit.then(async () => {
    const m = await ajouter(b, wav(morceaux, n, sr), "son", tranche, "micro");
    m.duree = n / sr;
    await garder("medias", m);
    if (b === balade) montrerRecolte(m);
  }).catch((ex) => alerte(ex.message));
  return mag.ecrit;
}
async function arreterEcoute() {
  if (!mag) return;
  const fin = couper();
  mag.flux.getTracks().forEach((t) => t.stop());
  mag.contexte.close();
  mag = null;
  $("#magneto").hidden = true;
  $("#b-son").classList.remove("ecoute");
  $("#b-son").lastChild.textContent = "Écouter";
  await fin;
}
$("#b-son").addEventListener("click", () => (mag ? arreterEcoute() : ecouter().catch((e) => alerte("Le micro ne démarre pas : " + e.message))));
$("#m-stop").addEventListener("click", arreterEcoute);
setInterval(() => {
  if (!mag) return;
  const s = Math.floor((Date.now() - mag.debut) / 1000);
  $("#m-temps").textContent = `${Math.floor(s / 60)}:${deux(s % 60)}`;
  $("#niveau").style.width = `${Math.min(100, Math.max(0, 100 + 20 * Math.log10(mag.crete + 1e-6) * 2.2))}%`;
}, 120);

/* ---------- commencer, finir ---------- */
async function ouvrirBalade(b) {
  balade = b;
  recolte.length = 0;
  $("#recolte").replaceChildren();
  for (const m of (await mediasDe(b.id)).sort((a, c) => a.t - c.t)) montrerRecolte(m);
  $("#b-nom").textContent = b.nom || `Balade du ${jour(b.debut)}`;
  montrerGuetter(b);
  montrer("balade");
  suivreGPS();
  garderEcran();
  clearInterval(minuteur);
  minuteur = setInterval(majChrono, 1000);
  majChrono();
  dessiner();
}
$("#commencer").addEventListener("click", async () => {
  const d = Date.now();
  const s = lireGuetter();  // la sortie préparée sur le PC : au retour, le carnet comparera
  const b = {id: tampon(d).replace("_", "-"), nom: ($("#nom").value.trim() || (s ? s.l : "")).slice(0, 80), debut: d, fin: null,
    tz: new Date(d).getTimezoneOffset(), trace: [], metres: 0, envoyee: null, preparation: s ? s.i : null};
  await garder("balades", b);
  navigator.storage?.persist?.();  // que le téléphone ne fasse pas le ménage dans la balade
  $("#nom").value = "";
  ouvrirBalade(b);
});
let confirmer = 0;
$("#finir").addEventListener("click", async () => {
  if (Date.now() - confirmer > 4000) {
    confirmer = Date.now();
    $("#finir").textContent = "Sûr ? Touche encore pour finir";
    setTimeout(() => { $("#finir").textContent = "Finir la balade"; }, 4000);
    return;
  }
  await arreterEcoute();
  arreterGPS();
  clearInterval(minuteur);
  verrou?.release();
  balade.fin = Date.now();
  await sauverMaintenant();
  balade = null;
  $("#finir").textContent = "Finir la balade";
  await afficherListe();
  montrer("accueil");
});

/* ---------- les balades gardées : envoi au PC, copie .zip, photos de la galerie ---------- */
function ficheDe(b, medias) {
  return {version: 1, id: b.id, nom: b.nom, debut: b.debut, fin: b.fin, tz: b.tz, trace: b.trace, preparation: b.preparation || null,
    medias: medias.map((m) => ({fichier: m.fichier, type: m.type, origine: m.origine, t: m.t, tz: m.tz,
      lat: m.lat, lon: m.lon, acc: m.acc, duree: m.duree || null}))};
}

async function envoyer(b, ui) {
  ui.etat("J'appelle le PC…");
  await auPC("bonjour");  // le premier appel, sous le doigt : c'est lui qui fait demander l'accès au réseau local
  let medias = await mediasDe(b.id);
  await auPC(`envoi/${encodeURIComponent(b.id)}/balade.json`, {method: "PUT", body: JSON.stringify(ficheDe(b, medias)),
    headers: {"Content-Type": "application/json"}});
  for (let essai = 0; essai < 2; essai++) {
    const reste = medias.filter((m) => !m.envoye), total = reste.reduce((a, m) => a + m.taille, 0);
    let fait = 0, n = 0;
    ui.barre(0, total);
    const file = [...reste];
    const ouvrier = async () => {
      for (let m; (m = file.shift()); ) {
        await auPC(`envoi/${encodeURIComponent(b.id)}/${m.fichier.split("/").map(encodeURIComponent).join("/")}`, {method: "PUT", body: m.blob});
        m.envoye = true;
        await garder("medias", m);
        fait += m.taille; n++;
        ui.barre(fait, total);
        ui.etat(`J'envoie : ${n} fichier${n > 1 ? "s" : ""} sur ${reste.length}, ${octets(fait)} sur ${octets(total)}`);
      }
    };
    await Promise.all([ouvrier(), ouvrier()]);
    ui.etat("Le PC range la balade…");
    try {
      const r = await auPC(`fin/${encodeURIComponent(b.id)}`, {method: "POST"});
      b.envoyee = Date.now();
      await garder("balades", b);
      return r;
    } catch (e) {
      if (!e.corps || !e.corps.manquants || essai) throw e;
      // le PC en a perdu (redémarré entre deux envois ?) : on renvoie ceux-là
      const manque = new Set(e.corps.manquants);
      for (const m of medias) if (manque.has(m.fichier)) { m.envoye = false; await garder("medias", m); }
      medias = await mediasDe(b.id);
    }
  }
}

const CRC = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
  return t;
})();
async function crc32(blob) {
  let c = 0xFFFFFFFF;
  const lecteur = blob.stream().getReader();
  for (;;) {
    const {done, value} = await lecteur.read();
    if (done) break;
    for (let i = 0; i < value.length; i++) c = CRC[(c ^ value[i]) & 255] ^ (c >>> 8);
  }
  return (c ^ 0xFFFFFFFF) >>> 0;
}
async function zip(fichiers) {  // [{nom, blob, t}] : une archive sans compression (photos et sons le sont déjà)
  const parts = [], central = [], enc = new TextEncoder();
  let decalage = 0;
  for (const f of fichiers) {
    const nom = enc.encode(f.nom), crc = await crc32(f.blob), n = f.blob.size, d = new Date(f.t);
    const heureDos = (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1);
    const jourDos = ((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate();
    const l = new DataView(new ArrayBuffer(30));
    l.setUint32(0, 0x04034b50, true); l.setUint16(4, 20, true); l.setUint16(6, 0x0800, true); l.setUint16(8, 0, true);
    l.setUint16(10, heureDos, true); l.setUint16(12, jourDos, true); l.setUint32(14, crc, true);
    l.setUint32(18, n, true); l.setUint32(22, n, true); l.setUint16(26, nom.length, true); l.setUint16(28, 0, true);
    parts.push(l, nom, f.blob);
    const c = new DataView(new ArrayBuffer(46));
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true);
    c.setUint16(10, 0, true); c.setUint16(12, heureDos, true); c.setUint16(14, jourDos, true); c.setUint32(16, crc, true);
    c.setUint32(20, n, true); c.setUint32(24, n, true); c.setUint16(28, nom.length, true); c.setUint32(42, decalage, true);
    central.push(c, nom);
    decalage += 30 + nom.length + n;
  }
  const taille = central.reduce((a, x) => a + x.byteLength, 0);
  const fin = new DataView(new ArrayBuffer(22));
  fin.setUint32(0, 0x06054b50, true); fin.setUint16(8, fichiers.length, true); fin.setUint16(10, fichiers.length, true);
  fin.setUint32(12, taille, true); fin.setUint32(16, decalage, true);
  return new Blob([...parts, ...central, fin], {type: "application/zip"});
}
function gpx(b) {
  const pts = b.trace.map((p) => `<trkpt lat="${p[1]}" lon="${p[2]}">${p[4] == null ? "" : `<ele>${p[4]}</ele>`}<time>${new Date(p[0]).toISOString().slice(0, 19)}Z</time></trkpt>`);
  return `<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Carnet de terrain (téléphone)" xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>\n${pts.join("\n")}\n</trkseg></trk></gpx>`;
}
async function copie(b, ui) {
  ui.etat("Je prépare la copie…");
  const medias = await mediasDe(b.id);
  const z = await zip([
    {nom: "balade.json", blob: new Blob([JSON.stringify(ficheDe(b, medias))]), t: b.debut},
    ...medias.map((m) => ({nom: m.fichier, blob: m.blob, t: m.t}))]);
  const nom = `balade-${b.id}.zip`, fichier = new File([z], nom, {type: "application/zip"});
  if (navigator.canShare && navigator.canShare({files: [fichier]})) {
    try { await navigator.share({files: [fichier], title: b.nom || "Balade"}); return ui.etat("Copie partagée. Sur le PC, glisse-la dans Carnet de terrain.", true); }
    catch (e) { if (e.name === "AbortError") return ui.etat(""); }
  }
  const a = h("a", {href: URL.createObjectURL(fichier), download: nom});
  document.body.append(a); a.click(); a.remove();
  ui.etat("Copie enregistrée dans les téléchargements. Sur le PC, glisse-la dans Carnet de terrain.", true);
}

async function carte(b) {
  const medias = await mediasDe(b.id);
  const compte = (t) => medias.filter((m) => m.type === t).length;
  const pluriel = (n, mot) => `${n} ${mot}${n > 1 ? "s" : ""}`;
  const poids = medias.reduce((a, m) => a + m.taille, 0);
  const etat = h("p", {class: "message", role: "status", hidden: true});
  const barre = h("progress", {max: 1, value: 0, hidden: true});
  const ui = {
    etat: (t, ok) => { etat.hidden = !t; etat.textContent = t; etat.className = "message " + (ok ? "ok" : ok === false ? "ko" : "discret"); },
    barre: (v, max) => { barre.hidden = false; barre.max = max || 1; barre.value = v; },
  };
  let occupe = false;
  const agir = (faire) => async () => {
    if (occupe) return;
    occupe = true;
    try { await faire(); } catch (e) { ui.etat(e.message, false); } finally { occupe = false; barre.hidden = true; }
  };
  const canvas = h("canvas", {"aria-hidden": "true"});
  const envoi = h("button", {class: "btn plein", type: "button", onclick: agir(async () => {
    const r = await envoyer(b, ui);
    ui.etat(`Le PC a tout reçu : ${pluriel(r.photos, "photo")}, ${pluriel(r.sons, "son")}, ${r.points} points GPS. Le carnet se peint sur le PC.`, true);
    tamponEnvoye.hidden = false;
    envoi.textContent = "Renvoyer au PC";
  })}, b.envoyee ? "Renvoyer au PC" : "Envoyer au PC");
  let effacer = 0;
  const supprimer = h("button", {class: "btn danger", type: "button", onclick: agir(async () => {
    if (Date.now() - effacer > 4000) {
      effacer = Date.now();
      supprimer.textContent = b.envoyee ? "Sûr ? Touche encore" : "Pas encore envoyée ! Touche encore pour l'effacer";
      setTimeout(() => { supprimer.textContent = "Supprimer"; }, 4000);
      return;
    }
    await oublier(b.id);
    afficherListe();
  })}, "Supprimer");
  const tamponEnvoye = h("span", {class: "tampon-envoye", hidden: !b.envoyee}, "envoyée");
  const el = h("article", {class: "feuille balade"},
    h("h3", {}, b.nom || `Balade du ${jour(b.debut)}`, tamponEnvoye),
    h("p", {class: "quand"}, `${jour(b.debut)}, ${heure(b.debut)}${b.fin ? ` → ${heure(b.fin)}` : ""} · ${distanceTexte(b.metres || 0)}`),
    h("p", {class: "compte"}, [pluriel(compte("photo"), "photo"), pluriel(compte("video"), "vidéo"), pluriel(compte("son"), "son"),
      `${b.trace.length} points GPS`, octets(poids)].join(" · ")),
    canvas,
    h("div", {class: "boutons"}, envoi,
      h("button", {class: "btn", type: "button", onclick: agir(() => copie(b, ui))}, "Copie .zip"),
      h("button", {class: "btn", type: "button", onclick: () => { galerie = b; $("#in-galerie").click(); }}, "Ajouter de la galerie"),
      supprimer),
    barre, etat);
  requestAnimationFrame(() => dessinerSur(canvas, b.trace, medias, null));
  return el;
}

let galerie = null;  // les photos prises avec l'appareil photo habituel : le PC les place grâce à la trace
$("#in-galerie").addEventListener("change", async (e) => {
  const b = galerie;
  for (const f of e.target.files) {
    const type = f.type.startsWith("video/") ? "video" : f.type.startsWith("audio/") ? "son" : "photo";
    try { await ajouter(b, f, type, f.lastModified || Date.now(), "galerie", f.name); } catch { /* format inconnu : ignoré */ }
  }
  e.target.value = "";
  b.envoyee = null;
  await garder("balades", b);
  afficherListe();
});

async function afficherListe() {
  const bs = (await toutes()).filter((b) => b.fin).sort((a, b) => b.debut - a.debut);
  $("#liste").replaceChildren(...(bs.length ? await Promise.all(bs.map(carte))
    : [h("p", {class: "vide"}, "Pas encore de balade. Au retour, elle t'attendra ici.")]));
}

/* ---------- les écrans ---------- */
function montrer(ecran) {
  $("#ecran-accueil").hidden = ecran !== "accueil";
  $("#ecran-balade").hidden = ecran !== "balade";
  document.body.classList.toggle("en-balade", ecran === "balade");
  scrollTo(0, 0);
}

let invite = null;
addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); invite = e; $("#installer").hidden = false; });
$("#installer").addEventListener("click", () => { invite?.prompt(); invite = null; $("#installer").hidden = true; });
const installee = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
$("#installer-ios").hidden = installee || !/iPhone|iPad|iPod/.test(navigator.userAgent);
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});

majPC(venu ? "Relié ! Touche « Tester la liaison » pour vérifier." : "", venu ? true : undefined);
majSortie();
const enCours = (await toutes()).find((b) => !b.fin);
if (enCours) ouvrirBalade(enCours);  // la page s'est rechargée en pleine balade : on reprend
else { await afficherListe(); montrer("accueil"); }
window.carnet = {zip, wav, ficheDe, lireLien, lireSortie};  // pour les essais
