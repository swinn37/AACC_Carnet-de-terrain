# Carnet de terrain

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
| Écouter | **BirdNET 2.4** (Cornell Lab), sur le processeur | les oiseaux de chaque enregistrement, avec le meilleur passage |
| Regarder | **BioCLIP 2** (Imageomics), 950 000 espèces du vivant, sur la carte graphique si elle est là | plantes, insectes, papillons, champignons... |
| Vérifier | liste hors-ligne des 30 000 espèces observées en France | écarte les espèces d'autres continents et favorise les espèces fréquentes |
| Relire les doutes | **Ministral 3 8B**, qui voit les images (Mistral AI, via Ollama) | dit si c'est une plante ou un animal quand BioCLIP hésite ; l'agent relance alors la recherche dans le bon règne |
| Te demander | toi, dans la console, et sa mémoire locale | quand il doute encore, il te montre ses candidats et te laisse trancher ; il retient ta réponse pour les balades suivantes ([détails](#quand-lagent-doute-il-te-demande)) |
| Dessiner la carte | tuiles OpenStreetMap en cache | itinéraire reconstitué sur les vrais sentiers, lavis aquarelle, lieux-dits |
| Peindre | **FLUX.2 [klein] 4B** (Black Forest Labs), sur la carte graphique ; sans elle, un filtre OpenCV ; librosa | une aquarelle par photo, un portrait pour chaque oiseau entendu, un sonogramme à l'encre par chant |
| Relire les aquarelles | **BioCLIP 2** | vérifie que l'espèce reste reconnaissable sur chaque aquarelle ; sinon l'agent repeint, puis revient au filtre |
| Se documenter | fiches Wikipédia FR en cache | les faits que l'écrivain a le droit d'utiliser |
| Écrire | **Ministral 3 8B** (via Ollama, ou un fichier GGUF avec llama.cpp) | titre, récit de la journée, une note par espèce, un défi pour la prochaine balade |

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

## Résultats sur deux vraies balades

### Forêt de Fontainebleau

La première démo rejoue une vraie balade : le 18 mai 2023 en forêt de Fontainebleau, un naturaliste d'iNaturalist a photographié et localisé ce qu'il croisait. On a pris 12 de ses photos (licence CC-BY, position et heure remises dans l'EXIF) et 6 enregistrements d'oiseaux faits dans la même forêt par d'autres naturalistes. L'agent ne voit jamais les noms d'espèces : ils servent seulement à le noter après coup (`tools/score_demo.py`).

| Fichier | Identification des naturalistes (iNaturalist) | Identification de l'agent | Certitude affichée | Résultat |
|---|---|---|---|---|
| IMG_20230518_102414.jpg | Sceau-de-Salomon odorant (*Polygonatum odoratum*) | Sceau-de-Salomon odorant (*Polygonatum odoratum*) | probable | ✓ espèce |
| IMG_20230518_111051.jpg | un hanneton (*Melolontha*, genre seulement) | Hanneton forestier (*Melolontha hippocastani*) | sûr | ✓ genre |
| IMG_20230518_122126.jpg | Ancolie commune (*Aquilegia vulgaris*) | Ancolie commune (*Aquilegia vulgaris*) | probable | ✓ espèce |
| IMG_20230518_122956.jpg | Aurore (*Anthocharis cardamines*) | Aurore (*Anthocharis cardamines*) | sûr | ✓ espèce |
| IMG_20230518_125234.jpg | Géranium sanguin (*Geranium sanguineum*) | Géranium sanguin (*Geranium sanguineum*) | sûr | ✓ espèce |
| IMG_20230518_135201.jpg | Violette des chiens (*Viola canina*) | Violette des chiens (*Viola canina*) | à confirmer | ✓ espèce |
| IMG_20230518_144057.jpg | Branchipe stagnal (*Tanymastix stagnalis*) | Branchipe (*Chirocephalidae*) | à confirmer | ✗ |
| IMG_20230518_145228.jpg | Chèvrefeuille des bois (*Lonicera periclymenum*) | Chèvrefeuille des bois (*Lonicera periclymenum*) | sûr | ✓ espèce |
| IMG_20230518_145936.jpg | Alisier de Fontainebleau (*Karpatiosorbus latifolia*) | Alisier (*Aria*) | à confirmer | ✗ |
| IMG_20230518_163036.jpg | genévrier commun (*Juniperus communis*) | Arceuthobe (*Arceuthobium oxycedri*) | à confirmer | ✗ |
| IMG_20230518_170255.jpg | Hespérie de l’Ormière (*Pyrgus malvae*) | Hespérie de l’Ormière (*Pyrgus malvae*) | probable | ✓ espèce |
| IMG_20230518_174554.jpg | Muscari à toupet (*Muscari comosum*) | Muscari à toupet (*Muscari comosum*) | sûr | ✓ espèce |
| REC_20230518_103112.mp3 | Fauvette à tête noire (*Sylvia atricapilla*) | Fauvette à tête noire (*Sylvia atricapilla*) | sûr | ✓ espèce |
| REC_20230518_110540.mp3 | Pouillot de Bonelli (*Phylloscopus bonelli*) | — |  | ✗ |
| REC_20230518_121405.mp3 | Alouette lulu (*Lullula arborea*) | Alouette lulu (*Lullula arborea*) | à confirmer | ✓ espèce |
| REC_20230518_134430.mp3 | Pic noir (*Dryocopus martius*) | Pic noir (*Dryocopus martius*) | sûr | ✓ espèce |
| REC_20230518_150650.mp3 | Loriot d'Europe (*Oriolus oriolus*) | Pic épeiche (*Dendrocopos major*), Loriot d'Europe (*Oriolus oriolus*) | sûr, sûr | ✓ espèce |
| REC_20230518_164120.mp3 | Rossignol philomèle (*Luscinia megarhynchos*) | Rossignol philomèle (*Luscinia megarhynchos*) | sûr | ✓ espèce |

Photos : 9/12 justes (8 à l'espèce, 1 au genre, seul niveau connu pour le hanneton).
Sons : 5/6 justes à l'espèce.
Espèces entendues en plus, non vérifiables : Pic épeiche (*Dendrocopos major*)

Les trois erreurs photo sont toutes marquées « à confirmer » dans le carnet : le branchipe est trouvé au niveau de la famille voisine, l'alisier de Fontainebleau (un hybride rare) au niveau du genre, et le genévrier, photographié de loin, reste raté. Le pic épeiche « en plus » a été détecté à 95 % au début de l'enregistrement du loriot ; personne ne l'a vérifié à l'oreille.

### Camargue

La deuxième démo change tout : saison, milieu, et surtout des oiseaux photographiés. Le 24 mai 2026, un autre naturaliste d'iNaturalist a longé la digue entre le pertuis de la Comtesse et le phare de la Gacholle ; on a pris 14 de ses photos (CC BY), et 6 enregistrements faits en Camargue (dont le butor étoilé enregistré le même jour par le même promeneur). Carnet complet : [camargue-8b.html](exemple/pc-rtx5080/camargue-8b.html), tableau détaillé : [camargue-8b-score.md](exemple/pc-rtx5080/camargue-8b-score.md).

| | Justes à l'espèce | Ce qui rate |
|---|---|---|
| Photos | **12/14** (13/14 au moins au genre) | la centaurée rude reste au genre *Centaurea* ; la fauvette à lunettes sort en « *Sylvia* », son ancien genre : BioCLIP connaît l'ancien nom, la liste de France le nouveau (*Curruca*) |
| Chants | **4/6** | le butor étoilé (un grondement très grave) : BirdNET entend à la place une bergeronnette printanière, peut-être vraiment présente ; la mouette mélanocéphale, pas reconnue |

La fauvette mélanocéphale, photographiée et entendue, n'a qu'une planche : photo, sonogramme et deux scores. BirdNET entend aussi trois espèces de plus, qu'on ne peut pas vérifier (bergeronnette printanière, rossignol philomèle, fauvette des jardins).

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
| Écoute (BirdNET, processeur) | 16,9 s | 7,5 s |
| Photos (BioCLIP 2 sur la RTX 5080, chargement compris) | 21,2 s | 11,0 s |
| Relecture des photos douteuses (Ministral 3 8B vision) | 3,6 s (4 photos) | 0 s (aucune) |
| Carte | 1,2 s | 0,5 s |
| Aquarelles, portraits, sonogrammes | 18,9 s | 18,4 s |
| Écriture (Ministral 3 8B, 144 jetons/s) | 8,2 s | 10,3 s |
| **Carnet complet** | **73 s** | **49 s** |

Ces temps sont ceux du filtre aquarelle classique. Avec les aquarelles peintes par FLUX.2 [klein] 4B, la peinture de Fontainebleau (12 planches et 6 portraits, chacun relu par BioCLIP, chargement du modèle compris) prend 142 s, et le carnet complet 189 s ; une planche seule se peint en 4 s environ.

Sur la carte graphique, l'écriture n'est plus le goulot : ce sont la reconnaissance des photos, la peinture et l'écoute. Pour comparer, le même carnet prend environ 15 minutes sans carte graphique (conteneur cloud à 4 cœurs, Ministral 3 8B à 2,4 jetons/s). Le 14B tient aussi dans les 16 Go de la RTX 5080 ; ses carnets ont été faits pendant que d'autres programmes utilisaient la carte, leurs temps ne sont donc pas représentatifs (journaux dans le même dossier).

## Qualité des textes : 8B ou 14B ?

Les notes des quatre carnets ont été relues une à une. L'agent ne donne aux modèles que des faits (l'observation et la fiche Wikipédia), écrit lui-même l'heure, le lieu et les doutes, et retire toute phrase qui cite un chiffre absent des faits. Il reste des petites erreurs que ce garde-fou ne voit pas :

- **8B** : délaie davantage et glisse parfois l'heure et le lieu dans la note ; quelques glissements (« en Europe » quand la fiche dit « en France », « présence rare » pour une espèce commune) et un récit qui passe du « j'ai vu » au passif.
- **14B** : écrit plus fluidement et colle mieux à la fiche sur plusieurs notes, mais fait les trois erreurs de fait les plus graves (une sterne « bien distincte des Laridés » alors qu'elle en fait partie, une échasse « d'Australie et d'Amérique ») et suit moins bien les consignes du récit (présent au lieu du passé, météo inventée).

Le 8B reste le choix par défaut : il est plus rapide, et le 14B n'est pas plus fiable sur les faits. Une relecture des faits par une deuxième passe du modèle est la prochaine étape.

## Limites connues

- BioCLIP 2 se trompe sur les photos où le sujet est peu visible (genévrier pris de loin) ou sur les hybrides rares (alisier de Fontainebleau) ; l'agent affiche alors « à confirmer » et propose l'alternative.
- BirdNET rate les chants faibles ou courts (pouillot de Bonelli de 22 s sur fond de vent) et les sons très graves (butor étoilé).
- Quand un genre a changé de nom (*Sylvia* devenu *Curruca*), BioCLIP et la liste de France ne se comprennent plus : l'agent retombe sur le genre.
- La vision de Ministral sert d'arbitre plante/animal, pas de juge : elle invente des noms d'espèces quand on lui en demande.
- Les notes peuvent contenir une petite erreur de fait (voir plus haut) : le garde-fou ne contrôle que les chiffres.
- Une aquarelle reste une interprétation : malgré la consigne, le recalage des couleurs et la relecture par BioCLIP, un détail fin (une tache, une nervure) peut différer de la photo, qui reste la référence. Les aquarelles IA demandent une carte NVIDIA avec 10 Go libres ; sinon, c'est le filtre classique.

## Crédits

Photos et sons des démos : voir [`demo/balade-fontainebleau/CREDITS.md`](demo/balade-fontainebleau/CREDITS.md) et [`demo/balade-camargue/CREDITS.md`](demo/balade-camargue/CREDITS.md). Liste des espèces de France : iNaturalist. Carte : © contributeurs OpenStreetMap (ODbL), tuiles OpenFreeMap. Fiches : Wikipédia (CC BY-SA). Polices : Caveat et IM Fell English (SIL OFL). Modèles : BirdNET (CC BY-NC-SA 4.0), BioCLIP 2 (MIT), Ministral 3 (Apache 2.0), FLUX.2 [klein] 4B de Black Forest Labs (Apache 2.0). Voix off des vidéos : Pocket TTS de Kyutai (modèle français, CC BY 4.0), voix « Estelle » (CC0).

## Refaire les captures, les PDF et les vidéos

Les PDF de démo viennent de `python -m carnet demo/balade-camargue --sortie sortie-camargue --lieu "Camargue" --sans-questions --pdf --url-sons https://swinn37.github.io/AACC_Carnet-de-terrain/demo/balade-camargue/sons/` (de même pour Fontainebleau). Le modèle écrit un peu différemment à chaque passage : pour que chaque PDF soit bien l'impression du carnet HTML publié, on y a remis les textes de ce carnet (titre, récit, notes, journal), après avoir vérifié que les deux passages donnent exactement les mêmes identifications.

`node tools/video/captures.js <carnet.html> <dossier> [prefixe]` refait les captures (Playwright). `uv run --with numpy --with pillow --with beautifulsoup4 --with jinja2 --with imageio-ffmpeg python tools/video/video.py --carnet <carnet.html> --balade demo/balade-camargue --voix --partie exemple --sortie demo.mp4` monte la vidéo (`--partie presentation` pour la présentation du projet, `tout` pour les deux à la suite) : tout vient du carnet lui-même (page, journal et temps de l'agent, extraits des chants) ; la voix off est générée en local, sur le processeur, par [Pocket TTS](https://github.com/kyutai-labs/pocket-tts), chaque phrase réécoutée par Whisper pour garder la prise la plus juste (`tools/video/voix_off.py`).
