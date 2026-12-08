# Refaire les exemples, les données et les mesures

Ce dossier fabrique ce que le dépôt publie (les balades de démonstration, les carnets d'exemple, les captures, les vidéos) et les données hors-ligne du carnet. Rien ici n'est utile pour se servir de Carnet de terrain : pour cela, voir le [README](../README.md).

## Les balades de démonstration

```
python tools/fetch_demo_walk.py fontainebleau
```

(ou `camargue`, `pyrenees`, `fontainebleau-automne`) : photos et chants d'iNaturalist sous licence libre, heure et position remises dans l'EXIF, crédits dans `CREDITS.md` et noms des espèces dans `ground_truth.json`, que l'agent ne lit jamais.

## Les carnets d'exemple

Sur le PC de test, avec une carte graphique libre, un cache neuf (`--cache`) et une collection neuve (`--collection`), dans cet ordre : Fontainebleau, Camargue, puis Néouvielle, pour que chaque balade tamponne ses premières fois.

```
python -m carnet demo/balade-fontainebleau --sortie sortie/passe/fontainebleau --lieu "Forêt de Fontainebleau" --sans-questions --pdf --anglais --sciences --cache <cache> --collection <collection> --url-sons https://swinn37.github.io/AACC_Carnet-de-terrain/demo/balade-fontainebleau/sons/
```

De même pour `demo/balade-camargue` (`--lieu "Camargue"`) et `demo/balade-pyrenees` (`--lieu "Massif du Néouvielle"`). Chaque carnet retrouve tout seul sa fiche de sortie (`demo/balade-*/preparation.json`). Puis, dans `exemple/pc-rtx5080/` : `carnet.html`, `carnet.pdf`, `carnet.en.pdf` et `carnet.json` deviennent `<balade>-8b.html`, `.pdf`, `.en.pdf` et `.json`, la sortie de la console `<balade>-8b.log`, et la note :

```
python tools/score_demo.py demo/balade-camargue/ground_truth.json sortie/passe/camargue/carnet.json > exemple/pc-rtx5080/camargue-8b-score.md
```

La page de la collection, qui pointe vers les carnets publiés :

```
python -m carnet.collection --collection <collection> --sortie exemple/pc-rtx5080/ma-collection.html --lien 2023-05-18=fontainebleau-8b.html --lien 2026-05-24=camargue-8b.html --lien 2026-07-29=pyrenees-8b.html
```

La balade d'automne se fait dans une copie de la collection prise juste après le carnet de Fontainebleau, pour ne rien changer à celle des trois balades :

```
python -m carnet demo/balade-fontainebleau-automne --sortie sortie/passe/fontainebleau-automne --lieu "Forêt de Fontainebleau" --sans-questions --pdf --anglais --cache <cache> --collection <copie> --url-sons https://swinn37.github.io/AACC_Carnet-de-terrain/demo/balade-fontainebleau-automne/sons/
python -m carnet.saisons --collection <copie> --balade 2023-10-07 --avec 2023-05-18 --llm ollama:ministral-3:8b --sortie exemple/pc-rtx5080/saisons.html --lien 2023-05-18=fontainebleau-8b.html --lien 2023-10-07=fontainebleau-automne-8b.html
```

Le modèle écrit un peu différemment à chaque passage : chaque PDF publié vient du même passage que le carnet HTML publié. Les conditions de la mesure (modèles déchargés avant chaque carnet, relevé du GPU) sont dans [`exemple/pc-rtx5080/machine.txt`](../exemple/pc-rtx5080/machine.txt).

## Les fiches de sortie

Préparées comme la veille au soir, au point de départ de chaque balade, puis recopiées dans `demo/balade-<balade>/preparation.json` :

```
python -m carnet.preparation "Camargue" --position 43.4542,4.578 --date 2026-05-24 --envies "surtout les oiseaux" --sortie exemple/preparations/camargue
python -m carnet.preparation "Massif du Néouvielle" --position 42.8212,0.1452 --date 2026-07-29 --envies "les fleurs de montagne" --sortie exemple/preparations/pyrenees
python -m carnet.preparation "Forêt de Fontainebleau" --position 48.4134,2.665 --date 2023-05-18 --sortie exemple/preparations/fontainebleau
```

## Les captures et les vidéos

Il faut Node et Playwright.

- `node tools/video/captures.js exemple/pc-rtx5080/camargue-8b.html <dossier> camargue-` fait les neuf captures d'un carnet (bureau et téléphone) dans un dossier de travail ; ne recopier dans `exemple/captures/` que celles que montrent le README et la page du projet.
- `node tools/video/dossier-balade.js demo/balade-camargue exemple/pc-rtx5080/camargue-8b.html exemple/captures` refait l'avant / après du haut de la page (`00-dossier-balade.jpg`, `00-carnet-fini.jpg`).
- `node tools/video/haut-de-page.js exemple/pc-rtx5080/ma-collection.html exemple/captures/ma-collection.jpg 1010 2` et `node tools/video/haut-de-page.js exemple/pc-rtx5080/saisons.html exemple/captures/saisons.jpg 1790 1.5 74` refont le haut de ces deux pages.
- `python tools/video/video.py --carnet exemple/pc-rtx5080/camargue-8b.html --balade demo/balade-camargue --voix --partie exemple --sortie exemple/video/carnet-de-terrain-camargue.mp4` monte la vidéo d'un carnet (`--partie presentation` pour la présentation du projet). Tout vient du carnet lui-même : la page, le journal et les temps de l'agent, les extraits des chants ; la voix off est faite en local par Pocket TTS, chaque phrase réécoutée par Whisper (`carnet/voix.py`). Hors de l'environnement du carnet : `uv run --with numpy --with pillow --with beautifulsoup4 --with jinja2 --with imageio-ffmpeg python tools/video/video.py ...`.
- La vidéo de l'appli se tourne pendant une vraie balade : `python -m carnet.appli --sans-navigateur --sans-voix --cache <copie du cache> --port 8770`, puis `node tools/video/appli.js http://127.0.0.1:8770/ <dossier de la balade> demo/balade-camargue/ground_truth.json sortie/_film` (Playwright filme l'écran, glisse le dossier et répond aux questions de l'agent), et `python tools/video/video_appli.py --film sortie/_film --balade demo/balade-camargue --voix --sortie exemple/video/carnet-de-terrain-appli.mp4` la monte.

Les vidéos des exemples ne montrent que le carnet, et restent sous 10 Mo.

## Les mesures

- `python tools/eval_2026.py run` : le témoin de 200 photos et 60 chants de 2026 (`tools/eval_2026.json`, tiré une fois par `prepare`). `--agent ollama:ministral-3:8b` ajoute l'enquête de Ministral, `--code <dossier>` mesure une autre copie du projet sur le même témoin, `--seulement photos|sons` n'en fait qu'une partie.
- `python tools/eval_preparation.py` : ce que valent les fiches de sortie face aux balades de démonstration.
- `python tools/eval_savais.py` : « Le savais-tu ? » sur les espèces des carnets publiés, rapport dans [`exemple/savais/essai-ministral-3-8b.md`](../exemple/savais/essai-ministral-3-8b.md).

## Les données hors-ligne

Faites une fois, en ligne, et livrées dans `carnet/data/` :

| Script | Fichier | Ce qu'il contient |
|---|---|---|
| `build_france_checklist.py` | `especes_france.tsv.gz` | les espèces observées en France sur iNaturalist, avec leur nom français et leur nombre d'observations |
| `build_frequences.py` | `frequences.tsv.gz` | leurs observations par mois et par zone, jusqu'à fin 2025 (2026 reste au témoin) ; une heure et demie de requêtes |
| `build_synonymes.py` | `synonymes.tsv` | les anciens noms d'oiseaux de BirdNET et BioCLIP, ramenés au nom actuel (demande BioCLIP et BirdNET installés) |
| `build_noms_anglais.py` | `noms_anglais.tsv.gz` | les noms anglais d'iNaturalist, pour la version anglaise |
| `build_statuts.py` | `statuts.json.gz`, `departements.bin.gz` | protections et listes rouges de l'INPN, et la grille des départements ; les fichiers d'entrée sont listés en tête du script |

`tests/test_especes.py` et `tests/test_statuts.py` vérifient qu'elles tiennent debout.

## Après une nouvelle génération des exemples

Les carnets publiés et leurs temps datent d'avant le bilan de la balade, les espèces à protéger, « Le savais-tu ? » et les chants dans « Ma collection ». Une fois les exemples refaits, mettre à jour :

- `README.md`, `README.en.md` et `index.html` : la note sous le tableau des carnets (les quatre nouveautés absentes), le temps de l'avant / après (« 2 min 49 s ») et le tableau des temps des questions fréquentes (lignes « pas encore mesuré », phrase « mesuré avant le bilan »), la carte « Temps de traitement » de la page, la durée des vidéos et des carnets dans leurs légendes, et le tableau des résultats si les notes changent ;
- `docs/comment-ca-marche.md` : le tableau des temps, le temps de « Le savais-tu ? » sur carte graphique, la phrase « Les carnets d'exemple publiés n'ont pas encore cette partie » (espèces à protéger), le compte des observations partagées avec la science à Fontainebleau ;
- les captures (une planche avec son « Le savais-tu ? » et son alerte, le bilan) et les vidéos.
