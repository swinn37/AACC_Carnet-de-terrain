# Carnet de terrain

[![Tests](https://github.com/swinn37/AACC_Carnet-de-terrain/actions/workflows/tests.yml/badge.svg)](https://github.com/swinn37/AACC_Carnet-de-terrain/actions/workflows/tests.yml)

**Tu rentres de balade avec des photos et des chants d'oiseaux enregistrés au téléphone. Ton PC en fait un carnet naturaliste illustré : planches à l'aquarelle, chants dessinés à l'encre et écoutables, carte peinte de ton itinéraire, notes écrites comme par un naturaliste. Tout tourne sur ta machine : tes photos et tes sons ne la quittent jamais.**

**[Page du projet : vidéos, carnets complets, installation](https://swinn37.github.io/AACC_Carnet-de-terrain/)**

## Voir le résultat

Vidéos de démo, montées à partir des carnets produits sur un PC Windows avec une RTX 5080 : une présentation du projet, puis une vidéo par balade, qui montre seulement le carnet obtenu. On y entend les vrais chants enregistrés, et une voix off faite elle aussi en local, sur le processeur, avec [Pocket TTS](https://github.com/kyutai-labs/pocket-tts) de Kyutai. Clique sur une image pour lancer la vidéo.

| Présentation (35 s) | Exemple 1 : forêt de Fontainebleau, 18 mai 2023 | Exemple 2 : Camargue, 24 mai 2026 |
|---|---|---|
| [![Présentation](exemple/captures/fontainebleau-01-couverture.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#presentation) | [![Fontainebleau](exemple/video/vignette-fontainebleau.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#fontainebleau) | [![Camargue](exemple/video/vignette-camargue.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#camargue) |

Fichiers vidéo dans le dépôt : [présentation](exemple/video/carnet-de-terrain-presentation.mp4) · [Fontainebleau](exemple/video/carnet-de-terrain-fontainebleau.mp4) · [Camargue](exemple/video/carnet-de-terrain-camargue.mp4).

Carnets complets : chacun est une seule page HTML, lisible directement en ligne avec les chants : [Fontainebleau](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-8b.html) · [Camargue](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/camargue-8b.html). Ils ont tous été produits sur le PC de test, avec les deux tailles de Ministral 3 :

| Balade | Ministral 3 8B (par défaut) | Ministral 3 14B |
|---|---|---|
| Forêt de Fontainebleau : 12 photos, 6 enregistrements, 7 h 21 de marche | [fontainebleau-8b.html](exemple/pc-rtx5080/fontainebleau-8b.html) | [fontainebleau-14b.html](exemple/pc-rtx5080/fontainebleau-14b.html) |
| Camargue, digue des salins : 14 photos, 6 enregistrements, 1 h 10 de marche | [camargue-8b.html](exemple/pc-rtx5080/camargue-8b.html) | [camargue-14b.html](exemple/pc-rtx5080/camargue-14b.html) |

Les mêmes carnets, à imprimer (PDF A4, 3 Mo) : [Fontainebleau](exemple/pc-rtx5080/fontainebleau-8b.pdf) · [Camargue](exemple/pc-rtx5080/camargue-8b.pdf). Couverture illustrée, carte dépliée à l'italienne, relevé des observations, une planche par espèce, journal de l'agent ; chaque chant est dessiné en sonogramme, avec un QR code qui fait jouer l'enregistrement sur le téléphone, à partir du bon passage.

![Le carnet de Camargue imprimé : couverture, carte, relevé, planches, chants](exemple/captures/camargue-09-pdf.jpg)

Captures du rendu réel (carnets 8B) :

| | |
|---|---|
| ![Couverture](exemple/captures/fontainebleau-01-couverture.jpg) | ![Carte de la Camargue](exemple/captures/camargue-02-carte.jpg) |
| La couverture : titre, récit de la journée, chiffres de la balade | L'itinéraire reconstitué sur les sentiers, peint à l'aquarelle |
| ![Planches](exemple/captures/fontainebleau-03-planches.jpg) | ![Chants](exemple/captures/fontainebleau-05-chants.jpg) |
| Une planche par espèce, avec sa certitude | Les oiseaux entendus : sonogramme à l'encre, clic pour écouter |
| ![Vue et entendue](exemple/captures/camargue-04-planche.jpg) | ![Journal de l'agent](exemple/captures/camargue-06-journal.jpg) |
| Une fauvette à la fois photographiée et entendue | Le journal de l'agent, étape par étape |
| ![Téléphone](exemple/captures/fontainebleau-07-telephone-couverture.jpg) | ![Téléphone, planche](exemple/captures/camargue-08-telephone-planche.jpg) |
| Sur téléphone | |

Toutes les captures sont dans [`exemple/captures/`](exemple/captures/).

## Ce que fait l'agent

Tu lui donnes un dossier : les photos (JPEG avec la position GPS, comme tous les téléphones) et les enregistrements (mp3, m4a, wav). L'agent fait le reste, étape par étape, et note tout dans un journal imprimé à la fin du carnet.

| Étape | Outil local | Ce qu'il en sort |
|---|---|---|
| Lire la balade | EXIF, horodatage des fichiers | heure et lieu de chaque photo, position des sons déduite du trajet |
| Écouter | **BirdNET 2.4** (Cornell Lab), sur le processeur | les oiseaux de chaque enregistrement (tous formats de téléphone, convertis par ffmpeg), avec le meilleur passage |
| Regarder | **BioCLIP 2** (Imageomics), 950 000 espèces du vivant, sur la carte graphique si elle est là | plantes, insectes, papillons, champignons... ; il regarde la photo entière et son centre, où un sujet lointain prend plus de place |
| Vérifier | liste hors-ligne des 30 000 espèces observées en France, avec leurs observations par mois et par zone de la France | écarte les espèces d'autres continents, favorise celles qu'on voit autour du lieu de la balade à cette saison, reconnaît les anciens noms (*Sylvia* devenu *Curruca*) ; un oiseau que la carte de BirdNET n'attend pas est gardé s'il est vu dans la région à cette saison |
| Relire les doutes | **Ministral 3 8B**, qui voit les images (Mistral AI, via Ollama) | dit si c'est une plante, un champignon ou un animal quand BioCLIP hésite ; en cas de désaccord, l'agent cherche dans l'autre règne et propose ce qu'il trouve comme autre piste |
| Te demander | toi, dans la console, et sa mémoire locale | quand il doute encore, il te montre ses candidats et te laisse trancher ; il retient ta réponse pour les balades suivantes ([détails](#quand-lagent-doute-il-te-demande)) |
| Dessiner la carte | tuiles OpenStreetMap en cache | itinéraire reconstitué sur les vrais sentiers, lavis aquarelle, lieux-dits |
| Peindre | **FLUX.2 [klein] 4B** (Black Forest Labs), sur la carte graphique ; sans elle, un filtre OpenCV ; librosa | une aquarelle par photo, un portrait pour chaque oiseau entendu, un sonogramme à l'encre par chant |
| Relire les aquarelles | **BioCLIP 2** | vérifie que l'espèce reste reconnaissable sur chaque aquarelle ; sinon l'agent repeint, puis revient au filtre |
| Se documenter | fiches Wikipédia FR en cache | les faits que l'écrivain a le droit d'utiliser |
| Écrire | **Ministral 3 8B** (via Ollama, ou un fichier GGUF avec llama.cpp) | titre, récit de la journée, une note par espèce, un défi pour la prochaine balade |
| Se souvenir | ta collection, dans un dossier local | range la balade avec toutes les précédentes, signale dans le carnet les premières fois, tient à jour la page « Ma collection » ([détails](#ta-collection-dune-balade-à-lautre)) |

Les aquarelles sont peintes d'après tes photos par un modèle de diffusion qui tourne sur la carte graphique, avec la consigne d'en faire une copie fidèle (même cadrage, même sujet, mêmes couleurs, rien d'ajouté). L'agent recale ensuite les couleurs de chaque aquarelle sur celles de la photo, puis la fait relire par BioCLIP : si l'espèce n'y est plus reconnaissable, il la repeint, et au second échec il garde le filtre classique.

![Avant / après des aquarelles](exemple/captures/aquarelles-avant-apres.jpg)

Garde-fous : l'écrivain ne reçoit que des faits (observation + fiche) et a pour consigne de ne rien inventer. Chaque identification affiche sa certitude (« sûr », « probable », « à confirmer ») et le score du modèle qui l'a produite.

## Quand l'agent doute, il te demande

Après l'écoute et la lecture des photos, l'agent passe en revue tout ce qui n'est pas « sûr ». Pour chaque doute, il s'arrête et te pose la question dans la console, avec ses candidats :

```
J'ai quelques doutes : réponds si tu sais, sinon appuie sur Entrée.

  ? Photo IMG_20230518_102414.jpg, prise à 10 h 24 : BioCLIP 2 hésite (« probable »). Qu'as-tu vu ?
     1. Sceau-de-Salomon odorant (Polygonatum odoratum)  ← mon choix
     2. Sceau-de-Salomon multiflore (Polygonatum multiflorum)
    Numéro, ou un autre nom (français ou latin) ; v = voir la photo ; Entrée = je ne sais pas : 1
  [...]
  ? Photo IMG_20230518_163036.jpg, prise à 16 h 30 : BioCLIP 2 hésite (« à confirmer »). Qu'as-tu vu ?
     1. Oligotrophus juniperinus  ← mon choix
     2. Lophodermium juniperinum
     3. Wachtliella ericina
    Numéro, ou un autre nom (français ou latin) ; v = voir la photo ; Entrée = je ne sais pas : genévrier
    → Genévrier commun (Juniperus communis)
  [...]
  ? Enregistrement REC_20230518_121405.mp3 (12 h 14) : BirdNET croit entendre Alouette lulu (Lullula arborea), mais n'en est sûr qu'à 40 %.
    Tu confirmes ? o = oui, n = non ; e = écouter ; Entrée = je ne sais pas : o
```

Ici, sur la balade de Fontainebleau, on a répondu avec les identifications des naturalistes d'iNaturalist (le carnet était fait sans la relecture par Ministral, d'où des propositions un peu différentes du tableau plus bas). Sur la photo du genévrier, BioCLIP proposait trois petites bêtes qui vivent sur le genévrier, sans le genévrier lui-même. Le journal de l'agent l'a noté ainsi :

> **Je te pose mes questions** — 4 identification(s) confirmée(s) par toi ; corrigé par toi : Chirocephalidae → Tanymastix stagnalis, Aria → Karpatiosorbus latifolia, Oligotrophus juniperinus → Juniperus communis ; 1 doute(s) gardé(s) dans le carnet

Relancé sur la même balade, l'agent n'a reposé qu'une question, celle à laquelle on avait répondu « je ne sais pas » : « 7 réponse(s) reprise(s) de ma mémoire, sans te reposer la question ».

Tu réponds par un numéro, par un autre nom (français ou latin, sans accents si tu veux, le début du nom suffit), `v` pour ouvrir la photo, `e` pour écouter l'enregistrement, ou Entrée si tu ne sais pas. Ensuite :

- **ta réponse passe avant les modèles** : la planche devient « sûr » et dit « confirmé par toi » ou « corrigé par toi (BioCLIP 2 proposait …) » ; un chant que tu écartes disparaît du carnet ;
- **il s'en souvient** : les réponses vont dans `memoire.json`, dans le cache local (`~/.cache/carnet-de-terrain/`), et ne quittent pas la machine. La même photo ne te sera jamais redemandée. Sur une balade suivante, si BioCLIP hésite encore sur la même proposition, l'agent applique ta correction, mais la garde « probable » et rappelle ce que BioCLIP proposait ; si tu lui dis ensuite que BioCLIP avait raison, il oublie la règle. Pour tout oublier, efface `memoire.json` ;
- **tout est dans le journal de l'agent**, à la fin du carnet : questions posées, réponses, corrections, réponses reprises de la mémoire, doutes laissés en l'état.

Les questions sont écrites par l'agent lui-même, à partir des seuls faits (fichier, heure, candidats des modèles) : aucun modèle de langage n'intervient à cette étape, il n'y a donc rien à inventer. Sans console (lancement depuis un script) ou avec `--sans-questions`, l'agent ne demande rien : il applique ce qu'il a appris et garde ses doutes, marqués dans le carnet. C'est ce que fait `lancer-demo.bat`, pour que la démo aille au bout sans t'attendre.

## Ta collection, d'une balade à l'autre

Après chaque carnet, l'agent range la balade dans ta collection et la compare à toutes celles d'avant, dans l'ordre des dates (pas des lancements). Dans le carnet :

- une espèce rencontrée pour la première fois porte le tampon **« Première fois ! »** ; un oiseau déjà vu mais jamais enregistré, **« Premier chant »** ; déjà entendu mais jamais photographié, **« Première photo »** ;
- les autres disent depuis quand elles sont là : « Dans ta collection depuis le 18 mai 2023 (Forêt de Fontainebleau) · 2e rencontre » ;
- la couverture compte les premières fois, et ce chiffre ouvre la page **Ma collection** (`ma-collection.html`, à côté du carnet) : tes balades, puis toutes tes espèces par groupe, avec leur aquarelle, la date et le lieu de la première rencontre, et le nombre de balades où tu les as croisées.

Avec les deux démos faites dans l'ordre, le carnet de Camargue compte 18 premières fois et une retrouvaille : le rossignol philomèle, déjà entendu à Fontainebleau. Voir [la collection des deux balades](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/ma-collection.html).

Les règles du jeu :

- une espèce n'entre dans la collection que « sûre » ou « probable ». Une observation « à confirmer » attend sur le côté, et compte dès que tu la confirmes (relance le carnet de la balade : l'agent te pose la question). Un genre ou une famille ne compte pas comme une espèce ;
- une balade relancée remplace la précédente, rien n'est compté deux fois ; un ancien nom (*Sylvia melanocephala* chez BirdNET) est ramené au nom actuel (*Curruca melanocephala*) ;
- le premier carnet ne tamponne pas chaque planche : sa couverture dit seulement combien d'espèces ouvrent ta collection.

La collection vit dans `~/.cache/carnet-de-terrain/collection/` (un fichier `collection.json` et une vignette par espèce et par balade) et ne quitte pas la machine ; `--collection <dossier>` en choisit un autre, et pour tout oublier, il suffit d'effacer ce dossier. `python -m carnet.collection --sortie ma-collection.html` refait la page à tout moment. Depuis un autre programme, `carnet.collection.resume()` renvoie toute la collection (prête pour JSON) et `carnet.collection.page()` écrit la page. `tests/test_collection.py` vérifie tout cela sans aucun modèle.

## Résultats sur deux vraies balades

### Forêt de Fontainebleau

La première démo rejoue une vraie balade : le 18 mai 2023 en forêt de Fontainebleau, un naturaliste d'iNaturalist a photographié et localisé ce qu'il croisait. On a pris 12 de ses photos (licence CC-BY, position et heure remises dans l'EXIF) et 6 enregistrements d'oiseaux faits dans la même forêt par d'autres naturalistes. L'agent ne voit jamais les noms d'espèces : ils servent seulement à le noter après coup (`tools/score_demo.py`).

| Fichier | Identification des naturalistes (iNaturalist) | Identification de l'agent | Certitude affichée | Résultat |
|---|---|---|---|---|
| IMG_20230518_102414.jpg | Sceau-de-Salomon odorant (*Polygonatum odoratum*) | Sceau-de-Salomon odorant (*Polygonatum odoratum*) | probable | ✓ espèce |
| IMG_20230518_111051.jpg |  (*Melolontha*) | Hanneton forestier (*Melolontha hippocastani*) | sûr | ✓ genre |
| IMG_20230518_122126.jpg | Ancolie commune (*Aquilegia vulgaris*) | Ancolie commune (*Aquilegia vulgaris*) | à confirmer | ✓ espèce |
| IMG_20230518_122956.jpg | Aurore (*Anthocharis cardamines*) | Aurore (*Anthocharis cardamines*) | sûr | ✓ espèce |
| IMG_20230518_125234.jpg | Géranium sanguin (*Geranium sanguineum*) | Géranium sanguin (*Geranium sanguineum*) | probable | ✓ espèce |
| IMG_20230518_135201.jpg | Violette des chiens (*Viola canina*) | Violette des chiens (*Viola canina*) | à confirmer | ✓ espèce |
| IMG_20230518_144057.jpg | Branchipe stagnal (*Tanymastix stagnalis*) | Branchipe (*Chirocephalidae*) | à confirmer | ✗ |
| IMG_20230518_145228.jpg | Chèvrefeuille des bois (*Lonicera periclymenum*) | Chèvrefeuille des bois (*Lonicera periclymenum*) | probable | ✓ espèce |
| IMG_20230518_145936.jpg | Alisier de Fontainebleau (*Karpatiosorbus latifolia*) | Alisier de Mougeot (*Hedlundia mougeotii*) | à confirmer | ✗ |
| IMG_20230518_163036.jpg | genévrier commun (*Juniperus communis*) | Oligotrophus juniperinus (*Oligotrophus juniperinus*) | probable | ✗ |
| IMG_20230518_170255.jpg | Hespérie de l’Ormière (*Pyrgus malvae*) | Hespérie de l’Ormière (*Pyrgus malvae*) | sûr | ✓ espèce |
| IMG_20230518_174554.jpg | Muscari à toupet (*Muscari comosum*) | Muscari à toupet (*Muscari comosum*) | sûr | ✓ espèce |
| REC_20230518_103112.mp3 | Fauvette à tête noire (*Sylvia atricapilla*) | Fauvette à tête noire (*Sylvia atricapilla*) | sûr | ✓ espèce |
| REC_20230518_110540.mp3 | Pouillot de Bonelli (*Phylloscopus bonelli*) | Pouillot de Bonelli (*Phylloscopus bonelli*) | probable | ✓ espèce |
| REC_20230518_121405.mp3 | Alouette lulu (*Lullula arborea*) | Alouette lulu (*Lullula arborea*) | à confirmer | ✓ espèce |
| REC_20230518_134430.mp3 | Pic noir (*Dryocopus martius*) | Pic noir (*Dryocopus martius*) | sûr | ✓ espèce |
| REC_20230518_150650.mp3 | Loriot d'Europe (*Oriolus oriolus*) | Pic épeiche (*Dendrocopos major*), Loriot d'Europe (*Oriolus oriolus*) | sûr, sûr | ✓ espèce |
| REC_20230518_164120.mp3 | Rossignol philomèle (*Luscinia megarhynchos*) | Rossignol philomèle (*Luscinia megarhynchos*) | sûr | ✓ espèce |

Photos : 9/12 justes (8 à l'espèce, 1 au genre, seul niveau connu pour le hanneton).
Sons : 6/6 justes à l'espèce.
Espèces entendues en plus, non vérifiables : Pic épeiche (*Dendrocopos major*)

Les trois erreurs photo sont marquées « à confirmer » ou « probable » dans le carnet : le branchipe est trouvé au niveau de la famille voisine ; pour l'alisier de Fontainebleau (un hybride rare), l'agent propose un autre alisier et cite le bon parmi ses deux autres pistes ; sur la photo du genévrier, prise de loin, BioCLIP voit la cécidomyie qui fait des galles sur les genévriers. Le pouillot de Bonelli, raté avant, est trouvé : la carte de répartition de BirdNET l'écartait, l'agent le garde parce qu'il est bien observé dans la région en mai. Le pic épeiche « en plus » a été détecté à 95 % au début de l'enregistrement du loriot ; personne ne l'a vérifié à l'oreille.

### Camargue

La deuxième démo change tout : saison, milieu, et surtout des oiseaux photographiés. Le 24 mai 2026, un autre naturaliste d'iNaturalist a longé la digue entre le pertuis de la Comtesse et le phare de la Gacholle ; on a pris 14 de ses photos (CC BY), et 6 enregistrements faits en Camargue (dont le butor étoilé enregistré le même jour par le même promeneur). Carnet complet : [camargue-8b.html](exemple/pc-rtx5080/camargue-8b.html), tableau détaillé : [camargue-8b-score.md](exemple/pc-rtx5080/camargue-8b-score.md).

| | Justes à l'espèce | Ce qui rate |
|---|---|---|
| Photos | **14/14** | rien : la centaurée rude est trouvée (« à confirmer ») grâce au centre de la photo, la fauvette à lunettes malgré son ancien nom (*Sylvia* pour BioCLIP, *Curruca* pour la liste de France) |
| Chants | **5/6** | le butor étoilé (un grondement très grave) : BirdNET entend à la place une bergeronnette printanière, peut-être vraiment présente. La mouette mélanocéphale, écartée avant par la carte de répartition de BirdNET, est trouvée |

La fauvette mélanocéphale, photographiée et entendue, n'a qu'une planche : photo, sonogramme et deux scores. BirdNET entend aussi trois espèces de plus, qu'on ne peut pas vérifier (bergeronnette printanière, rossignol philomèle, fauvette des jardins).

### Sur 200 photos et 60 chants jamais vus

Deux balades, c'est trop peu pour savoir si un réglage aide vraiment ou s'il tombe juste par hasard. Les choix de l'agent sont donc mesurés sur un témoin : 200 photos (70 plantes, 50 insectes, 30 oiseaux, des champignons, araignées, reptiles, amphibiens, mollusques, mammifères et poissons) et 60 enregistrements d'oiseaux, tirés au hasard parmi les observations validées par les naturalistes d'iNaturalist, faites en France en 2026. Aucun modèle ne les a vues : elles sont plus récentes que l'entraînement de BioCLIP 2, et l'année 2026 est exclue des fréquences par lieu et par mois. La liste est dans [`tools/eval_2026.json`](tools/eval_2026.json) ; `python tools/eval_2026.py run` télécharge les médias dans le cache et refait la mesure, `--code` la refait sur une autre version du projet.

| | Avant | Après |
|---|---|---|
| Photos justes à l'espèce | 144/200 (72 %) | **164/200 (82 %)** |
| Photos justes au moins au genre | 163/200 | **176/200** |
| Photos « sûr » justes | 98/102 | **94/95** |
| Chants où la bonne espèce est trouvée | 16/60 (les 38 autres faisaient planter l'écoute) ; 44/60 une fois cette panne corrigée | **52/60** |
| Autres espèces annoncées sur ces 60 chants, panne corrigée | 29 | 28 |

Ce qui a changé :

- **Les enregistrements de téléphone sont lus.** BirdNET a besoin de son 48 kHz : un wav à 44,1 kHz ou un m4a arrêtait l'écoute, faute d'un module de rééchantillonnage. ffmpeg convertit désormais chaque fichier avant l'écoute.
- **BioCLIP regarde aussi le centre de la photo** et fait la moyenne des deux avis : +5 points sur les photos à lui seul.
- **Quand BioCLIP hésite, l'agent nomme quand même l'espèce de France du genre qu'il préfère** (marquée « à confirmer » si besoin) au lieu de s'arrêter au genre : une huppe reste *Upupa epops*, la seule huppe de France.
- **La carte de répartition de BirdNET ne décide plus seule.** Elle écartait des oiseaux rares mais bien présents : le pouillot de Bonelli à Fontainebleau, la mouette mélanocéphale en Camargue, le hibou moyen-duc, l'œdicnème criard du témoin. Un oiseau qu'elle n'attend pas est maintenant gardé s'il représente au moins une observation sur 100 000 autour du lieu, à cette saison ; les égarés (pouillot verdâtre, gobemouche nain) restent écartés.
- **Les anciens noms d'oiseaux sont reconnus** : BirdNET et BioCLIP disent encore *Corvus monedula*, *Troglodytes troglodytes*, *Charadrius dubius*, *Sylvia conspicillata*, quand la liste de France dit *Coloeus*, *Nannus*, *Thinornis*, *Curruca*.
- **Le lieu et la saison pèsent sur le choix des photos** : chaque espèce est pondérée par sa part des observations iNaturalist (jusqu'à fin 2025) autour du lieu de la balade (une zone d'environ 300 km) et par sa fréquence ce mois-là et les deux voisins, au lieu de sa seule fréquence en France. Le poids reste léger : il départage les cas serrés (deux papillons presque jumeaux, l'un du Nord, l'autre du Sud) sans contredire ce que montre la photo.
- **La relecture par Ministral 3 8B ne remplace plus l'avis de BioCLIP** : mesurée sur le même témoin, elle ne corrigeait rien.

Les données hors-ligne se refont avec `tools/build_frequences.py` (une heure et demie de requêtes à iNaturalist) et `tools/build_synonymes.py` ; `tests/test_especes.py` vérifie qu'elles tiennent debout.

## Lancer la démo

Sous Windows, avec [Ollama](https://ollama.com) installé : double-clic sur **`lancer-demo.bat`**. Il télécharge Ministral 3 8B dans Ollama, crée un environnement Python 3.11 (avec [uv](https://docs.astral.sh/uv/) si Python 3.11 manque), installe PyTorch pour la carte NVIDIA s'il y en a une, puis fabrique le carnet de Fontainebleau (page HTML et PDF à imprimer) et l'ouvre, sans rien te demander (ses doutes restent marqués dans le carnet ; pour qu'il te pose ses questions, lance-le à la main, voir plus bas). Testé sur un Windows 11 où seul Python 3.13 était installé : environ 4 minutes d'installation (dont 2,75 Go pour PyTorch), puis le premier carnet.

À la main (Windows, macOS ou Linux, Python 3.11) :

```
python -m venv .venv && .venv\Scripts\activate      (ou source .venv/bin/activate)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128   (carte NVIDIA seulement)
pip install -r requirements.txt
ollama pull ministral-3:8b
python -m carnet demo/balade-fontainebleau --sortie sortie --lieu "Forêt de Fontainebleau"
python -m carnet demo/balade-camargue --sortie sortie-camargue --lieu "Camargue"
```

Ta propre balade : mets tes photos et tes enregistrements dans un dossier, puis `python -m carnet mon-dossier --sortie sortie` ; quand l'agent doute, il te pose ses questions dans la console. Options utiles : `--sans-questions` pour qu'il aille au bout sans rien demander, `--llm ollama:ministral-3:14b` pour écrire avec le 14B, `--llm gguf:modele.gguf` pour lire un fichier GGUF sans Ollama, `--vision none` pour sauter la relecture des photos douteuses, `--peinture opencv` pour peindre avec le filtre classique (c'est automatique sans carte NVIDIA, ou si elle a moins de 10 Go libres), `--hors-ligne` pour n'utiliser que le cache, `--pdf` pour l'imprimer aussi en PDF A4 (`sortie/carnet.pdf`, mis en page par Edge ou Chrome, déjà sur l'ordinateur, sans connexion), `--url-sons <adresse>` pour ajouter dans ce PDF un QR code par chant si tes enregistrements sont en ligne à cette adresse.

Au premier lancement, les modèles se téléchargent (BioCLIP 2 : 1,7 Go ; Ministral 3 8B : 6 Go ; FLUX.2 [klein] 4B : 7,8 Go, seulement avec une carte NVIDIA ; BirdNET est inclus), ainsi que les tuiles de carte, fiches et portraits de la région. Ensuite tout marche sans connexion.

## Pourquoi en local

Tes photos de balade disent où tu vas et quand, souvent près de chez toi. Ici, aucune photo et aucun son ne quittent la machine. Et ça marche au fond des bois, sans réseau, une fois le cache de la région rempli.

## Temps mesurés sur un vrai PC

PC de test : Windows 11, **NVIDIA RTX 5080** (16 Go), Ryzen 7 9800X3D, 64 Go de RAM, Ollama 0.40, Ministral 3 8B en Q4. Les modèles étaient déchargés avant chaque carnet (leur chargement est compté), aucun texte n'était en cache ; seules la carte, les fiches et les portraits de la région étaient déjà téléchargés. Détail complet : [`exemple/pc-rtx5080/machine.txt`](exemple/pc-rtx5080/machine.txt) et les journaux `.log`.

| Étape | Fontainebleau (12 photos, 6 sons) | Camargue (14 photos, 6 sons) |
|---|---|---|
| Écoute (BirdNET, processeur) | 15,7 s | 16,1 s |
| Photos (BioCLIP 2 sur la RTX 5080, chargement compris) | 19,7 s | 20,0 s |
| Relecture des photos douteuses (Ministral 3 8B vision) | 3,4 s (4 photos) | 2,9 s (1 photo) |
| Carte | 0,6 s | 0,1 s |
| Aquarelles (FLUX.2 [klein] 4B, chargement et relecture par BioCLIP compris), portraits, sonogrammes | 89,9 s | 106,3 s |
| Écriture (Ministral 3 8B, 141 et 127 jetons/s) | 10,4 s | 12,5 s |
| **Carnet complet** | **140 s** | **159 s** |

La peinture est l'étape la plus longue : FLUX.2 [klein] 4B peint une planche en 4 s environ, et chaque aquarelle est relue par BioCLIP (repeinte si l'espèce n'y est plus reconnaissable). Avec le filtre classique (`--peinture opencv`), la peinture prend une vingtaine de secondes et le carnet complet environ une minute.

Sur la carte graphique, l'écriture n'est plus le goulot : ce sont la reconnaissance des photos, la peinture et l'écoute. Pour comparer, le même carnet prend environ 15 minutes sans carte graphique (conteneur cloud à 4 cœurs, Ministral 3 8B à 2,4 jetons/s). Le 14B tient aussi dans les 16 Go de la RTX 5080 ; ses carnets ont été faits pendant que d'autres programmes utilisaient la carte, leurs temps ne sont donc pas représentatifs (journaux dans le même dossier).

## Qualité des textes : 8B ou 14B ?

Les notes des quatre carnets du 3 décembre ont été relues une à une (les carnets 8B ont été refaits le 7 décembre avec les aquarelles par IA : leurs notes, réécrites par le même modèle, ont le même genre de défauts, comme une note qui parle des « données fournies »). L'agent ne donne aux modèles que des faits (l'observation et la fiche Wikipédia), écrit lui-même l'heure, le lieu et les doutes, et retire toute phrase qui cite un chiffre absent des faits. Il reste des petites erreurs que ce garde-fou ne voit pas :

- **8B** : délaie davantage et glisse parfois l'heure et le lieu dans la note ; quelques glissements (« en Europe » quand la fiche dit « en France », « présence rare » pour une espèce commune) et un récit qui passe du « j'ai vu » au passif.
- **14B** : écrit plus fluidement et colle mieux à la fiche sur plusieurs notes, mais fait les trois erreurs de fait les plus graves (une sterne « bien distincte des Laridés » alors qu'elle en fait partie, une échasse « d'Australie et d'Amérique ») et suit moins bien les consignes du récit (présent au lieu du passé, météo inventée).

Le 8B reste le choix par défaut : il est plus rapide, et le 14B n'est pas plus fiable sur les faits. Une relecture des faits par une deuxième passe du modèle est la prochaine étape.

## Limites connues

- BioCLIP 2 se trompe sur les photos où le sujet est peu visible (genévrier pris de loin) ou sur les hybrides rares (alisier de Fontainebleau) ; l'agent affiche alors « à confirmer » et propose l'alternative.
- BirdNET rate les sons très graves (butor étoilé) et certains chants faibles : sur le témoin, 8 enregistrements sur 60 restent sans la bonne espèce. Il annonce aussi des oiseaux en plus, souvent vraiment présents au fond de l'enregistrement, mais invérifiables.
- Les anciens noms sont reconnus pour les oiseaux (33 synonymes vérifiés sur iNaturalist, `tools/build_synonymes.py`) et pour les genres dont BioCLIP connaît les deux noms. Ailleurs, un genre renommé récemment peut encore faire retomber l'agent sur le genre.
- La vision de Ministral 3 8B donne un avis, elle ne tranche pas : sur le témoin, quand on la laissait remplacer BioCLIP, elle n'a corrigé aucune photo et en a cassé une à trois (des lichens vus comme « autre animal »). Elle invente aussi des noms d'espèces quand on lui en demande.
- Les notes peuvent contenir une petite erreur de fait (voir plus haut) : le garde-fou ne contrôle que les chiffres.
- Une aquarelle reste une interprétation : malgré la consigne, le recalage des couleurs et la relecture par BioCLIP, un détail fin (une tache, une nervure) peut différer de la photo, qui reste la référence. Les aquarelles IA demandent une carte NVIDIA avec 10 Go libres ; sinon, c'est le filtre classique.

## Tests automatiques

Une centaine de tests vérifient la logique du carnet sans carte graphique, sans connexion et sans télécharger aucun modèle : BioCLIP, BirdNET et Ollama y sont remplacés par des doublures qui répondent ce qu'on leur dicte. Ils tournent à chaque modification, sur GitHub, sous Windows et sous Linux (badge en haut de cette page). Ils vérifient :

- la lecture d'une balade : heure, fuseau et position GPS dans l'EXIF des photos, heure dans le nom des enregistrements, trace GPX, position des sons entre deux photos ;
- la reconnaissance : une espèce absente de France n'est jamais proposée, le lieu et la saison départagent deux espèces jumelles, les anciens noms mènent au nom actuel, l'agent remonte au genre ou à la famille quand l'espèce reste floue ; pour les chants, un oiseau rare mais plausible reste, un égaré part ;
- les questions de l'agent quand il doute, et sa mémoire d'une balade à l'autre ;
- la collection : premières fois, retrouvailles, balade relancée sans rien compter deux fois, ordre des dates, page « Ma collection » ;
- le garde-fou anti-invention : une phrase qui cite un chiffre absent des faits est retirée ;
- la carte, sur des tuiles fabriquées pour l'occasion : itinéraire recalé sur les sentiers, détour absurde refusé, lieu-dit le plus proche ;
- les planches et les chants : filtre aquarelle, recalage des couleurs de l'IA, sonogramme (une note de 2 kHz est dessinée à 2 kHz), extrait du chant ;
- la mise en page : page HTML autonome, version à imprimer avec ses QR codes, PDF A4 imprimé par le navigateur ;
- l'agent de bout en bout, sur une mini-balade de Fontainebleau, jusqu'au carnet.

```
pip install -r tests/requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cpu   (facultatif : tests de la reconnaissance des photos)
python -m pytest
```

La justesse des modèles eux-mêmes se mesure à part, sur le témoin de 200 photos et 60 chants décrit plus haut.

## Crédits

Photos et sons des démos : voir [`demo/balade-fontainebleau/CREDITS.md`](demo/balade-fontainebleau/CREDITS.md) et [`demo/balade-camargue/CREDITS.md`](demo/balade-camargue/CREDITS.md). Liste des espèces de France : iNaturalist. Carte : © contributeurs OpenStreetMap (ODbL), tuiles OpenFreeMap. Fiches : Wikipédia (CC BY-SA). Polices : Caveat et IM Fell English (SIL OFL). Modèles : BirdNET (CC BY-NC-SA 4.0), BioCLIP 2 (MIT), Ministral 3 (Apache 2.0), FLUX.2 [klein] 4B de Black Forest Labs (Apache 2.0). Voix off des vidéos : Pocket TTS de Kyutai (modèle français, CC BY 4.0), voix « Estelle » (CC0).

## Refaire les captures, les PDF et les vidéos

Les PDF de démo viennent de `python -m carnet demo/balade-camargue --sortie sortie-camargue --lieu "Camargue" --sans-questions --pdf --url-sons https://swinn37.github.io/AACC_Carnet-de-terrain/demo/balade-camargue/sons/` (de même pour Fontainebleau). Le modèle écrit un peu différemment à chaque passage : pour que chaque PDF soit bien l'impression du carnet HTML publié, on y a remis les textes de ce carnet (titre, récit, notes, journal), après avoir vérifié que les deux passages donnent exactement les mêmes identifications.

La collection d'exemple vient des deux démos faites dans l'ordre, Fontainebleau puis Camargue, avec `--collection <dossier neuf>`, puis de `python -m carnet.collection --collection <dossier> --sortie exemple/pc-rtx5080/ma-collection.html --lien 2023-05-18=fontainebleau-8b.html --lien 2026-05-24=camargue-8b.html` (pour que la page pointe vers les carnets publiés).

`node tools/video/captures.js <carnet.html> <dossier> [prefixe]` refait les captures (Playwright). `uv run --with numpy --with pillow --with beautifulsoup4 --with jinja2 --with imageio-ffmpeg python tools/video/video.py --carnet <carnet.html> --balade demo/balade-camargue --voix --partie exemple --sortie demo.mp4` monte la vidéo (`--partie presentation` pour la présentation du projet, `tout` pour les deux à la suite) : tout vient du carnet lui-même (page, journal et temps de l'agent, extraits des chants) ; la voix off est générée en local, sur le processeur, par [Pocket TTS](https://github.com/kyutai-labs/pocket-tts), chaque phrase réécoutée par Whisper pour garder la prise la plus juste (`tools/video/voix_off.py`).
