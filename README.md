# Carnet de terrain

[![Tests](https://github.com/swinn37/AACC_Carnet-de-terrain/actions/workflows/tests.yml/badge.svg)](https://github.com/swinn37/AACC_Carnet-de-terrain/actions/workflows/tests.yml)

[English version](README.en.md)

**Tu rentres de balade avec des photos et des chants d'oiseaux enregistrés au téléphone. Ton PC en fait un carnet naturaliste illustré : planches à l'aquarelle, chants dessinés à l'encre et écoutables, carte peinte de ton itinéraire, notes écrites comme par un naturaliste. Tout tourne sur ta machine : tes photos et tes sons ne la quittent jamais.**

| Ce que tu rapportes de la balade | Ce que ton PC en fait (2 min 49 s sur une RTX 5080) |
|---|---|
| ![Le dossier de la balade, tel qu'il sort du téléphone](exemple/captures/00-dossier-balade.jpg) | ![Deux planches du carnet : goéland railleur et sterne naine, peints à l'aquarelle](exemple/captures/00-carnet-fini.jpg) |
| 14 photos, 6 enregistrements. Aucun nom d'espèce, aucun classement. | Les deux premières photos, devenues des planches : espèce, heure, lieu, certitude, et l'aquarelle peinte d'après la photo. |

**[Page du projet : vidéos, carnets complets, installation](https://swinn37.github.io/AACC_Carnet-de-terrain/)**

[Voir le résultat](#voir-le-résultat) · [Tout ce que propose Carnet de terrain](#tout-ce-que-propose-carnet-de-terrain) · [Résultats](#résultats-sur-de-vraies-balades) · [Installer et lancer](#installer-et-lancer) · [Questions fréquentes](#questions-fréquentes)

## Voir le résultat

Clique sur une image pour lancer la vidéo. Les carnets montrés ont été faits sur un PC Windows avec une RTX 5080 ; on y entend les vrais chants enregistrés, et une voix off faite elle aussi en local.

| Présentation (37 s) | L'appli en direct (72 s) | Forêt de Fontainebleau | Camargue | Massif du Néouvielle |
|---|---|---|---|---|
| [![Présentation](exemple/captures/fontainebleau-01-couverture.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#presentation) | [![L'appli](exemple/video/vignette-appli.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#appli) | [![Fontainebleau](exemple/video/vignette-fontainebleau.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#fontainebleau) | [![Camargue](exemple/video/vignette-camargue.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#camargue) | [![Néouvielle](exemple/video/vignette-pyrenees.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#pyrenees) |

Les carnets complets. Chacun est une seule page HTML, à lire en ligne avec ses chants, ou à imprimer :

| Balade | Le carnet | À imprimer | En anglais |
|---|---|---|---|
| Forêt de Fontainebleau, 18 mai 2023 : 12 photos, 6 enregistrements | [ouvrir](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-8b.html) | [PDF](exemple/pc-rtx5080/fontainebleau-8b.pdf) | [carnet](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-8b.html?lang=en) · [PDF](exemple/pc-rtx5080/fontainebleau-8b.en.pdf) |
| Camargue, digue des salins, 24 mai 2026 : 14 photos, 6 enregistrements | [ouvrir](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/camargue-8b.html) | [PDF](exemple/pc-rtx5080/camargue-8b.pdf) | [carnet](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/camargue-8b.html?lang=en) · [PDF](exemple/pc-rtx5080/camargue-8b.en.pdf) |
| Massif du Néouvielle (Pyrénées), 29 juillet 2026 : 14 photos, 6 enregistrements | [ouvrir](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/pyrenees-8b.html) | [PDF](exemple/pc-rtx5080/pyrenees-8b.pdf) | [carnet](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/pyrenees-8b.html?lang=en) · [PDF](exemple/pc-rtx5080/pyrenees-8b.en.pdf) |
| Forêt de Fontainebleau, le même sentier le 7 octobre 2023 : 12 photos, 6 enregistrements | [ouvrir](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-automne-8b.html) | [PDF](exemple/pc-rtx5080/fontainebleau-automne-8b.pdf) | [carnet](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-automne-8b.html?lang=en) |

Et autour des carnets : [Ma collection](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/ma-collection.html) (les trois premières balades, 44 espèces), [le même sentier en mai et en octobre](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/saisons.html), et les fiches de sortie préparées avant chaque balade : [Camargue](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/camargue/preparation.html) · [Néouvielle](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/pyrenees/preparation.html) · [Fontainebleau](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/fontainebleau/preparation.html).

> Ces exemples ont été faits juste avant quatre nouveautés : [le bilan de la balade](#ce-que-contient-le-carnet), [les espèces à protéger](#ce-que-contient-le-carnet), [« Le savais-tu ? »](#ce-que-contient-le-carnet) et les chants dans [Ma collection](#dune-balade-à-lautre). Elles n'y apparaissent pas encore ; un carnet fait aujourd'hui les contient.

![Le carnet de Camargue imprimé : couverture, carte, relevé, planches, chants](exemple/captures/camargue-09-pdf.jpg)

| | |
|---|---|
| ![Couverture](exemple/captures/fontainebleau-01-couverture.jpg) | ![Carte de la Camargue](exemple/captures/camargue-02-carte.jpg) |
| La couverture : titre, récit de la journée, chiffres de la balade | L'itinéraire reconstitué sur les sentiers, peint à l'aquarelle |
| ![Planches](exemple/captures/fontainebleau-03-planches.jpg) | ![Chants](exemple/captures/fontainebleau-05-chants.jpg) |
| Une planche par espèce, avec sa certitude | Les oiseaux entendus : sonogramme à l'encre, clic pour écouter |
| ![Vue et entendue](exemple/captures/camargue-04-planche.jpg) | ![Les décisions de l'agent](exemple/captures/camargue-06-decisions.jpg) |
| Une fauvette à la fois photographiée et entendue | Les décisions de l'agent : ce que l'IA a choisi seule, et pourquoi |
| ![Sur téléphone, la couverture](exemple/captures/fontainebleau-07-telephone-couverture.jpg) | ![Sur téléphone, une planche](exemple/captures/camargue-08-telephone-planche.jpg) |
| Sur téléphone : la couverture | Sur téléphone : une planche |

Toutes les captures sont dans [`exemple/captures/`](exemple/captures/).

## Tout ce que propose Carnet de terrain

Tu donnes un dossier : tes photos (JPEG avec la position GPS, comme en prennent tous les téléphones) et tes enregistrements (mp3, m4a, wav). Un agent fait le reste, sur ta machine, et note chaque étape dans le journal imprimé à la fin du carnet. Le détail de chaque fonction, ses garde-fous et ses mesures sont dans [Comment ça marche](docs/comment-ca-marche.md).

### L'agent

- **Il reconnaît, sans affirmer plus qu'il ne sait.** BirdNET 2.4 écoute les enregistrements, BioCLIP 2 regarde les photos (950 000 espèces du vivant), et une liste hors-ligne des 30 000 espèces observées en France écarte ce qui ne vit pas ici et favorise ce qu'on voit autour du lieu à cette saison. L'espèce n'est écrite qu'à partir de 70 % de certitude ; sinon la planche s'arrête au genre ou à la famille, et donne sa piste.
- **Il enquête sur ses doutes.** Pour chaque photo ou chant pas sûr, Ministral 3 8B choisit lui-même ses outils, par appel de fonctions : recadrer la photo et la faire relire, comparer deux candidats, consulter le lieu et la saison, demander un deuxième avis visuel, réécouter le chant. Des garde-fous l'empêchent d'affirmer plus que les mesures. La partie **« Les décisions de l'agent »** du carnet montre ce qu'il a choisi seul, et pourquoi, avec un dossier par enquête.
- **Il te demande quand il doute encore.** Il te montre la photo ou te fait écouter le bon passage, avec ses candidats : tu choisis, tu tapes un autre nom, ou tu passes. Ta réponse passe avant les modèles, et il s'en souvient pour les balades suivantes.

### Ce que contient le carnet

- **Des planches à l'aquarelle.** FLUX.2 [klein] 4B peint chaque photo (même cadrage, même sujet, rien d'ajouté), puis BioCLIP relit l'aquarelle : si l'espèce n'y est plus reconnaissable, l'agent repeint. Chaque oiseau seulement entendu a son portrait, et chaque chant son sonogramme à l'encre, qu'on clique pour l'écouter. Sans carte NVIDIA avec 10 Go libres, un filtre aquarelle classique prend le relais.
- **La carte, et « Revivre la balade ».** L'itinéraire reconstitué sur les vrais sentiers, peint à l'aquarelle, avec les lieux-dits ; un bouton rejoue la journée en vingt secondes, chaque observation apparaissant à l'endroit et à l'heure où elle a été faite.
- **Des notes de naturaliste.** Ministral 3 8B écrit le titre, le récit de la journée, une note par espèce et un défi pour la prochaine fois, à partir des seuls faits : l'observation et la fiche Wikipédia de l'espèce. Une phrase qui cite un chiffre absent des faits est retirée.
- **« Le savais-tu ? »** Sous chaque planche, une anecdote tirée de l'article Wikipédia de l'espèce, avec sa source. L'agent vérifie mot à mot que la phrase recopiée par Ministral n'ajoute rien à l'article ; sinon, il cite l'article tel quel. Pas d'anecdote plutôt qu'une fausse.
- **Les espèces à protéger.** Quand la balade croise une espèce rare ou protégée, sa planche le dit, d'après les statuts officiels de l'INPN embarqués dans le dépôt (protections, listes rouges de France et de la région, espèces sensibles), avec quoi faire et quoi éviter. Sa position disparaît de tout ce que tu partages.
- **Le carnet lu à voix haute.** Une voix française faite en local (Pocket TTS de Kyutai) lit le carnet dans la page, planche par planche, et après chaque oiseau on entend son vrai chant. Whisper réécoute chaque phrase, et l'agent fait relire les noms mal prononcés.
- **Le bilan de la balade.** Pour finir, les trois moments forts de la journée, choisis par Ministral parmi les rencontres que les faits rendent marquantes (une première fois, une surprise, un chant reconnu à coup sûr...), chacun avec sa vignette, lus à voix haute.
- **À imprimer, et en anglais.** `--pdf` imprime le carnet en A4 : couverture, carte dépliée, relevé des observations, planches, décisions et journal de l'agent. `--anglais` ajoute la version anglaise dans le même fichier, avec un lien Français · English en haut de page ; un texte traduit qui perd un chiffre ou un nom latin reste en français.

![Avant / après : les photos et leurs aquarelles](exemple/captures/aquarelles-avant-apres.jpg)

### D'une balade à l'autre

- **Ma collection.** Chaque balade rejoint ta collection. Le carnet tamponne les premières fois (« Première fois ! », « Premier chant », « Première photo »), et la page « Ma collection » range toutes tes espèces par groupe, avec leur aquarelle, la date de la première rencontre et le chant de chaque oiseau entendu, à réécouter.
- **Le même sentier, d'une saison à l'autre.** Reviens sur un sentier à une autre saison : l'agent le reconnaît, pose les deux balades sur une même carte, montre ce qui a changé aux mêmes endroits, et explique chaque espèce absente par le calendrier (« hors saison en octobre : 0,5 % de ses observations en France sont faites en octobre, 55 % en mai »).
- **Avant la balade, la fiche de sortie.** Dis où tu vas, quand, et ce qui te ferait plaisir. L'agent regarde ce qu'on observe autour de ce lieu à cette saison et ce qui manque à ta collection, puis Ministral retient quatre à six espèces à guetter, chacune avec sa raison. La fiche s'imprime ou part sur le téléphone, et au retour le carnet fait le point : **« Attendu, vu »**, avec les paris tenus et les surprises.

| Ma collection | Le même sentier, en mai et en octobre |
|---|---|
| [![La page Ma collection des trois balades : 44 espèces, les balades, puis les oiseaux à l'aquarelle](exemple/captures/ma-collection.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/ma-collection.html) | [![La page des deux saisons : les deux chemins sur une même carte, puis les observations faites au même endroit](exemple/captures/saisons.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/saisons.html) |

### L'appli et le téléphone

**L'appli.** Double-clic sur `lancer-appli.bat` (ou `python -m carnet.appli`) : elle s'ouvre dans ton navigateur, sur ton PC. Tu y glisses le dossier de ta balade, ou tu prends une balade d'exemple, et tu regardes l'agent travailler : son journal étape par étape, son enquête écrite sur la photo qu'il examine, tes photos qui deviennent des aquarelles une à une, ses questions quand il doute. À la fin, le carnet s'affiche avec, à un clic, le PDF, ta collection, « Envoyer à un ami » et « Partager avec la science ». On y prépare aussi sa prochaine sortie. [La vidéo de l'appli](https://swinn37.github.io/AACC_Carnet-de-terrain/#appli) montre une balade du début à la fin.

![L'appli pendant la peinture : le journal de l'agent à gauche, les photos de la Camargue qui deviennent des aquarelles une à une](exemple/captures/appli-peinture.jpg)

**Le téléphone, compagnon de balade.** Une appli web installable ([`telephone/`](telephone/)), qui marche sans réseau : la trace GPS, les photos, les vidéos et les sons, chacun avec l'heure et la position du moment, et la liste des espèces à guetter, à cocher. Au retour, elle envoie tout au PC par le Wi-Fi de la maison (ou dans une archive .zip), l'agent se met au travail, et la carte du carnet suit ta trace GPS.

![L'appli du téléphone : l'écoute d'un chant, la balade en cours avec son chemin dessiné, puis la balade envoyée au PC](exemple/captures/telephone.jpg)

### Partager

- **Envoyer à un ami.** Le carnet est déjà un seul fichier, qui s'ouvre dans n'importe quel navigateur, même hors connexion. `python -m carnet.partage sortie/carnet.html` (ou le bouton de l'appli) en fait une copie prête à partir : nommée avec le lieu et la date, sans le lien vers ta collection ni la position des espèces à protéger, et sous la taille que ta messagerie accepte (`--max 5` pour 5 Mo), sans jamais toucher aux chants.
- **Les sciences participatives.** `--sciences` (ou « Partager avec la science ») prépare les observations sûres pour iNaturalist, Faune-France et le GBIF (format Darwin Core), avec un mode d'emploi. Rien n'est envoyé : tu choisis où, avec ton compte.

## Résultats sur de vraies balades

Les trois premières balades de démonstration sont de vraies balades de naturalistes d'iNaturalist (leurs photos sous licence libre, position et heure remises dans l'EXIF), avec des enregistrements d'oiseaux faits par d'autres naturalistes dans la même forêt, le même marais ou les mêmes montagnes. Celle d'octobre est recomposée sur le sentier de mai, et ses [crédits](demo/balade-fontainebleau-automne/CREDITS.md) le disent. L'agent ne voit jamais les noms d'espèces : ils servent seulement à le noter ensuite, face aux identifications des naturalistes.

| Balade | Photos : la bonne espèce en meilleure piste | Chants : la bonne espèce | Ce que le carnet affirme |
|---|---|---|---|
| Forêt de Fontainebleau, mai | 9/12 | 6/6 | 6 espèces et 3 genres, tous justes ; 3 photos arrêtées à la famille ou plus haut |
| Camargue | 14/14 | 5/6 | 13 espèces, toutes justes ; 1 photo arrêtée à « plante » |
| Massif du Néouvielle | 12/14 | 6/6 | 11 espèces, toutes justes ; 3 photos arrêtées à la famille ou plus haut |
| Forêt de Fontainebleau, octobre | 11/12 | 4/6 | 9 espèces et 1 genre, tous justes ; 2 photos arrêtées plus haut |

Tableaux photo par photo : [Fontainebleau](exemple/pc-rtx5080/fontainebleau-8b-score.md) · [Camargue](exemple/pc-rtx5080/camargue-8b-score.md) · [Néouvielle](exemple/pc-rtx5080/pyrenees-8b-score.md) · [octobre](exemple/pc-rtx5080/fontainebleau-automne-8b-score.md).

Quatre balades, c'est peu : l'agent est aussi mesuré sur **200 photos et 60 chants faits en France en 2026**, que les modèles n'avaient jamais vus. La bonne espèce est sa meilleure piste pour 168 photos (84 %), au moins le bon genre pour 176 ; le carnet affirme 148 espèces, dont 145 justes ; la bonne espèce est entendue sur 52 chants sur 60. [Le détail de la mesure](docs/comment-ca-marche.md#mesuré-sur-200-photos-et-60-chants-jamais-vus).

## Installer et lancer

**Sous Windows**, avec [Ollama](https://ollama.com) installé : télécharge le dépôt (bouton *Code*, puis *Download ZIP*, ou `git clone`), puis double-clic sur **`lancer-demo.bat`**. Il télécharge Ministral 3 8B dans Ollama, crée un environnement Python 3.11 (Python est téléchargé s'il manque), installe PyTorch pour la carte NVIDIA s'il y en a une, puis fait le carnet de Fontainebleau (page HTML et PDF) et l'ouvre. Environ 4 minutes d'installation sur le PC de test, puis le premier carnet. Ensuite, **`lancer-appli.bat`** ouvre l'appli.

**À la main** (Windows, Linux ou macOS, Python 3.10 à 3.12) :

```
git clone --depth 1 https://github.com/swinn37/AACC_Carnet-de-terrain
cd AACC_Carnet-de-terrain
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
ollama pull ministral-3:8b
python -m carnet demo/balade-fontainebleau --sortie sortie --lieu "Forêt de Fontainebleau"
```

Sous Linux ou macOS, active l'environnement avec `source .venv/bin/activate`. Avec une carte NVIDIA, installe PyTorch pour elle avant `requirements.txt` : `pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128`. Ollama doit tourner pendant ce temps (sous Linux, `ollama serve`) ; s'il ne répond pas, le carnet s'arrête dès le lancement et dit quoi faire. Pour le PDF, il faut Edge, Chrome ou Chromium sur la machine.

Au premier lancement, les modèles se téléchargent (BioCLIP 2 : 1,7 Go ; Ministral 3 8B : 6 Go ; FLUX.2 [klein] 4B : 7,8 Go, seulement avec une carte NVIDIA ; Pocket TTS : 0,8 Go ; Whisper : 1,5 Go avec une carte NVIDIA, 0,5 Go sinon ; BirdNET est inclus), puis les tuiles de carte, les fiches et les portraits de la région. Ensuite, tout marche sans connexion.

**Ta propre balade** : mets tes photos et tes enregistrements dans un dossier, puis `python -m carnet mon-dossier --sortie sortie`. Quand l'agent doute, il te pose ses questions dans la console.

| Option | Ce qu'elle fait |
|---|---|
| `--pdf` | imprime aussi le carnet en PDF A4 (`sortie/carnet.pdf`) |
| `--anglais` | ajoute la version anglaise, dans le même fichier |
| `--sans-voix` | saute la lecture à voix haute (quelques minutes de moins) |
| `--sans-questions` | l'agent va au bout sans rien demander et garde ses doutes, marqués dans le carnet |
| `--partager` | écrit aussi la copie à envoyer à un ami (9 Mo au plus ; `--partager 5` pour 5 Mo) |
| `--sciences` | prépare les observations sûres pour les sciences participatives |
| `--lieu "Nom"` | le titre du carnet (sinon, le premier lieu-dit traversé) |
| `--peinture opencv` | le filtre aquarelle classique au lieu de FLUX (automatique sans carte NVIDIA avec 10 Go libres) |
| `--llm ollama:ministral-3:14b` | un autre modèle d'Ollama ; `--llm none` : sans Ollama (règle fixe, phrases types) |
| `--hors-ligne` | n'utilise que le cache, aucune requête |

`python -m carnet --help` les donne toutes. Les autres commandes :

| Commande | Ce qu'elle fait |
|---|---|
| `python -m carnet.appli` | l'appli dans le navigateur (`http://127.0.0.1:8765/`) |
| `python -m carnet.preparation "Saintes-Maries-de-la-Mer" --date 2026-05-24 --envies "surtout les oiseaux"` | la fiche de sortie, avant la balade |
| `python -m carnet.partage sortie/carnet.html --max 5` | la copie à envoyer, sous 5 Mo |
| `python -m carnet.sciences sortie/` | l'export pour les sciences participatives, pour un carnet déjà écrit |
| `python -m carnet.collection --sortie ma-collection.html` | refait la page « Ma collection » |

## Questions fréquentes

### Confidentialité

**Mes photos et mes sons partent-ils sur internet ?** Non. Les photos, les enregistrements, la trace GPS et les heures de ta balade ne quittent pas ta machine : l'écoute, la reconnaissance, l'enquête, la peinture, l'écriture et la voix tournent sur ton PC, et Ministral passe par Ollama, sur l'ordinateur lui-même (`127.0.0.1`). Il n'y a ni compte à créer ni clé d'API, et le carnet n'envoie aucune statistique d'usage.

**Alors, qu'est-ce qui passe par le réseau ?** Des téléchargements, seulement quand ils manquent au cache :

| Quand | Vers | Ce que la requête laisse savoir |
|---|---|---|
| Premier lancement | Hugging Face, Ollama | rien de ta balade : ce sont les modèles |
| Balade dans une région nouvelle | OpenFreeMap (tuiles de carte) | les carrés de carte qui couvrent la balade, d'environ 2 km de côté : la région, pas l'itinéraire ni l'heure |
| Espèce nouvelle dans le carnet | Wikipédia, iNaturalist | son nom latin, pour sa fiche et son « Le savais-tu ? » et, si elle n'a pas été photographiée, pour son portrait sous licence libre |
| Fiche de sortie, avant la balade (facultative) | OpenStreetMap (Nominatim), iNaturalist | le nom du lieu où tu vas, puis sa position, pour savoir ce qu'on y observe |
| Appli du téléphone (facultative) | GitHub Pages | la page de l'appli, une fois ; elle marche ensuite sans réseau |

Avec `--hors-ligne`, le carnet ne fait plus aucune requête. Le téléphone envoie la balade au PC par le Wi-Fi de la maison, jamais par internet. L'export pour les sciences participatives n'envoie rien : il prépare des fichiers. Les statuts des espèces protégées sont dans le dépôt : l'alerte ne fait aucune requête.

**Où sont gardées mes données, et comment tout effacer ?**

- le carnet, son PDF et ses fichiers : dans le dossier choisi avec `--sortie` (pour l'appli, `sortie/`, où les dossiers que tu glisses sont recopiés) ;
- ce que l'agent retient : tes réponses à ses questions (`memoire.json`), ta collection (une vignette par espèce et par balade, et un extrait de chaque chant entendu), tes fiches de sortie, et le cache des cartes, fiches et portraits, dans `~/.cache/carnet-de-terrain/` (`--cache` en choisit un autre) ;
- les modèles, dans les caches de Hugging Face et d'Ollama ;
- sur le téléphone, les balades restent dans l'appli jusqu'à ce que tu les effaces.

Effacer ces dossiers efface tout.

**L'appli est-elle visible depuis le réseau ?** Non. L'appli du PC n'écoute que sur `127.0.0.1` et refuse toute requête venue d'un autre site. Le petit serveur qui reçoit le téléphone ne s'ouvre que si tu cliques « Recevoir du téléphone », et n'accepte que le téléphone qui a scanné sa clé.

**Si j'envoie un carnet, qu'est-ce que je partage ?** Ce qu'il montre : les aquarelles (des images refaites, sans les données EXIF de tes photos), les extraits de chants, la carte de ton itinéraire, la date, les heures et les lieux-dits. Il dit donc où et quand tu as marché : choisis à qui tu l'envoies. La copie « Envoyer à un ami » retire en plus le lien vers ta collection et, pour une espèce protégée ou rare, tout ce qui la situe (heure, lieu-dit, repère sur la carte, passages du récit qui la nomment).

### Matériel requis

**Faut-il une carte graphique ?** Non : tout marche sur le processeur seul. Les aquarelles passent alors au filtre classique et Whisper à un modèle plus petit. Prévois plutôt 32 Go de RAM dans ce cas : à 16 Go, Ollama a manqué de mémoire une fois pendant l'écriture (le carnet est allé au bout avec des phrases types).

**À quoi sert la carte graphique ?** Une carte NVIDIA fait tourner BioCLIP 2, Whisper et Ministral bien plus vite, et elle seule permet les aquarelles de FLUX.2 [klein] 4B, qui demandent 10 Go de mémoire vidéo libres. Le PC de test : RTX 5080 (16 Go), Ryzen 7 9800X3D, 64 Go de RAM, Windows 11. Avec une autre carte graphique ou un Mac, BioCLIP, FLUX et Whisper restent sur le processeur (le carnet ne les accélère qu'avec CUDA) ; Ministral tourne là où Ollama sait le faire tourner. Ces configurations n'ont pas été mesurées.

**Quel système ?** Windows 11 et Linux : des carnets complets y ont été faits, et les tests automatiques y tournent à chaque modification. macOS n'a pas encore été essayé.

**Combien de place sur le disque ?** Environ 25 Go libres avec une carte NVIDIA, 15 sans : les modèles (17,8 Go avec une carte NVIDIA, 9 Go sans), l'environnement Python avec PyTorch, et le dépôt (110 Mo avec `git clone --depth 1`).

**Faut-il une connexion ?** Au premier lancement, pour les modèles, puis une fois par région nouvelle (carte, fiches, portraits). Ensuite, plus du tout : ça marche au fond des bois.

**Quel téléphone ?** N'importe lequel, du moment que ses photos portent leur position (localisation activée dans l'appareil photo). L'appli du téléphone marche partout ; l'envoi direct au PC par le Wi-Fi demande Chrome à jour sur Android, et sur iPhone on passe par l'archive .zip.

### Temps de traitement

**Combien de temps pour un carnet ?** Pour une balade de 12 à 14 photos et 6 enregistrements, modèles déjà téléchargés :

| | Avec une RTX 5080 | Processeur seul (4 cœurs, 16 Go de RAM) |
|---|---|---|
| Le carnet, sans la voix | **2 min 49 s à 2 min 56 s** | **12 à 13 min** |
| La lecture à voix haute, en plus | 2 min 17 s à 3 min 16 s | 11 min |
| La version anglaise, en plus | 22 à 29 s | pas mesuré sur une vraie balade |
| « Le savais-tu ? », en plus | pas encore mesuré | 12 s par espèce environ |
| Le bilan de la balade, en plus | pas encore mesuré | 54 s, et 1 min 47 s pour sa voix |
| La fiche de sortie, avant la balade | pas mesuré | 2 à 3 min |

Le temps du carnet a été mesuré avant l'arrivée du bilan et de « Le savais-tu ? », qui s'y ajoutent. Le détail, étape par étape : [temps mesurés](docs/comment-ca-marche.md#temps-mesurés-sur-un-vrai-pc).

**Et la première fois ?** Compte en plus l'installation (environ 4 minutes avec `lancer-demo.bat` sur le PC de test) et le téléchargement des modèles : à 100 Mbit/s, environ 25 minutes avec une carte NVIDIA.

**Qu'est-ce qui prend le plus de temps ?** Avec la carte graphique, la peinture (FLUX.2 [klein] peint une planche en 4 s environ, puis BioCLIP la relit) et la voix. Sans carte graphique, c'est Ministral, à 4 jetons par seconde.

**Comment aller plus vite ?** `--sans-voix` saute la lecture à voix haute. `--peinture opencv` remplace FLUX par le filtre classique : avec les deux, le carnet sort en un peu plus d'une minute sur la RTX 5080. Sans carte graphique, `--llm none` se passe de Ministral (règle fixe, phrases types).

## Limites connues

- BioCLIP 2 se trompe quand le sujet est peu visible ou sur les hybrides rares ; l'agent s'arrête alors au genre, à la famille ou plus haut, et donne sa piste. Le prix de cette prudence : des espèces justes, mais sous les 70 %, ne sont affirmées qu'au genre.
- BirdNET rate les sons très graves (le butor étoilé) et certains chants faibles. Il annonce aussi des oiseaux en plus, souvent vraiment présents au fond de l'enregistrement, mais invérifiables.
- Les notes peuvent contenir une petite erreur de fait : le garde-fou ne contrôle que les chiffres. « Le savais-tu ? » n'est jamais plus juste que l'article Wikipédia d'où il vient, dont la planche donne le lien.
- La voix peut buter sur un nom rare ou latin ; l'agent garde la meilleure prise et note dans le journal les noms dont il n'est pas sûr.
- La fiche de sortie annonce ce que les gens photographient et signalent sur iNaturalist, pas tout ce qui vit là : les oiseaux qu'on entend sans les voir y sont moins nombreux qu'en vrai.
- Les statuts des espèces à protéger sont ceux de la base de l'INPN de 2025, et ne valent qu'en France métropolitaine.
- Les fichiers pour les sciences participatives n'ont pas encore été importés depuis un vrai compte : vérifie chaque observation avant de l'envoyer.
- Une aquarelle reste une interprétation : un détail fin peut différer de la photo, qui reste la référence.

## Tests automatiques

Plus de 200 tests vérifient la logique du carnet sans carte graphique, sans connexion et sans télécharger aucun modèle : BioCLIP, BirdNET et Ollama y sont remplacés par des doublures qui répondent ce qu'on leur dicte. Ils couvrent la lecture des balades, la reconnaissance, les garde-fous de l'agent, chaque fonction du carnet et l'appli, et tournent sur GitHub, sous Windows et sous Linux, à chaque modification (badge en haut de cette page).

```
pip install -r tests/requirements.txt
python -m pytest
```

## Pour aller plus loin

- [Comment ça marche](docs/comment-ca-marche.md) : chaque étape de l'agent, ses garde-fous, et toutes les mesures.
- [Refaire les exemples](tools/README.md) : les balades de démonstration, les carnets publiés, les captures, les vidéos et les données hors-ligne.

## Licence

Le code de ce dépôt est sous licence MIT ([`LICENSE`](LICENSE)). Les modèles téléchargés au premier lancement, les photos, les sons et les données des démos gardent leurs propres licences, listées ci-dessous.

## Crédits

Photos et sons des démos : naturalistes d'iNaturalist, sous licence libre, auteur par auteur dans les crédits de chaque balade ([Fontainebleau](demo/balade-fontainebleau/CREDITS.md), [Camargue](demo/balade-camargue/CREDITS.md), [Néouvielle](demo/balade-pyrenees/CREDITS.md), [Fontainebleau en automne](demo/balade-fontainebleau-automne/CREDITS.md)). Liste des espèces de France : iNaturalist. Statuts des espèces (protections, listes rouges, espèces sensibles) : INPN, Base de connaissance Statuts v18 et TAXREF v18 (PatriNat, OFB-MNHN, Licence Ouverte 2.0) ; départements : IGN Admin Express (Licence Ouverte), via france-geojson. Carte : © contributeurs OpenStreetMap (ODbL), tuiles OpenFreeMap. Fiches et anecdotes : Wikipédia (CC BY-SA). Polices : Caveat et IM Fell English (SIL OFL). Modèles : BirdNET (CC BY-NC-SA 4.0), BioCLIP 2 (MIT), Ministral 3 (Apache 2.0), FLUX.2 [klein] 4B de Black Forest Labs (Apache 2.0), Whisper d'OpenAI (MIT, via faster-whisper). Voix du carnet et des vidéos : Pocket TTS de Kyutai (modèle français, CC BY 4.0), voix « Estelle » (CC0).
