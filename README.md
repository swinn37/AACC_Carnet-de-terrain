# Carnet de terrain

[![Tests](https://github.com/swinn37/AACC_Carnet-de-terrain/actions/workflows/tests.yml/badge.svg)](https://github.com/swinn37/AACC_Carnet-de-terrain/actions/workflows/tests.yml)

[English version](README.en.md)

**Tu rentres de balade avec des photos et des chants d'oiseaux enregistrés au téléphone. Ton PC en fait un carnet naturaliste illustré : planches à l'aquarelle, chants dessinés à l'encre et écoutables, carte peinte de ton itinéraire, notes écrites comme par un naturaliste. Tout tourne sur ta machine : tes photos et tes sons ne la quittent jamais.**

| Ce que tu rapportes de la balade | Ce que ton PC en fait, 2 min 49 s plus tard |
|---|---|
| ![Le dossier de la balade, tel qu'il sort du téléphone](exemple/captures/00-dossier-balade.jpg) | ![Deux planches du carnet : goéland railleur et sterne naine, peints à l'aquarelle](exemple/captures/00-carnet-fini.jpg) |
| 14 photos, 6 enregistrements. Aucun nom d'espèce, aucun classement. | Les deux premières photos, devenues des planches : espèce, heure, lieu, certitude, et l'aquarelle peinte d'après la photo. |

**[Page du projet : vidéos, carnets complets, installation](https://swinn37.github.io/AACC_Carnet-de-terrain/)**

Avant d'essayer : [questions fréquentes](#questions-fréquentes) sur la confidentialité, le matériel requis et le temps de traitement.

## Voir le résultat

Vidéos de démo, montées à partir des carnets produits sur un PC Windows avec une RTX 5080 : une présentation du projet, l'appli filmée pendant une vraie balade, puis une vidéo par balade, qui montre seulement le carnet obtenu. On y entend les vrais chants enregistrés, et une voix off faite elle aussi en local, sur le processeur, avec [Pocket TTS](https://github.com/kyutai-labs/pocket-tts) de Kyutai. Clique sur une image pour lancer la vidéo.

| Présentation (37 s) | L'appli en direct (72 s) | Exemple 1 : forêt de Fontainebleau, 18 mai 2023 | Exemple 2 : Camargue, 24 mai 2026 | Exemple 3 : massif du Néouvielle, 29 juillet 2026 |
|---|---|---|---|---|
| [![Présentation](exemple/captures/fontainebleau-01-couverture.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#presentation) | [![L'appli](exemple/video/vignette-appli.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#appli) | [![Fontainebleau](exemple/video/vignette-fontainebleau.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#fontainebleau) | [![Camargue](exemple/video/vignette-camargue.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#camargue) | [![Néouvielle](exemple/video/vignette-pyrenees.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#pyrenees) |

Fichiers vidéo dans le dépôt : [présentation](exemple/video/carnet-de-terrain-presentation.mp4) · [l'appli](exemple/video/carnet-de-terrain-appli.mp4) · [Fontainebleau](exemple/video/carnet-de-terrain-fontainebleau.mp4) · [Camargue](exemple/video/carnet-de-terrain-camargue.mp4) · [Néouvielle](exemple/video/carnet-de-terrain-pyrenees.mp4).

Carnets complets : chacun est une seule page HTML, lisible directement en ligne avec les chants : [Fontainebleau](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-8b.html) · [Camargue](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/camargue-8b.html) · [Néouvielle](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/pyrenees-8b.html). Ils ont tous été produits sur le PC de test, avec Ministral 3 8B, et les deux premiers aussi avec le 14B :

| Balade | Ministral 3 8B (par défaut) | Ministral 3 14B |
|---|---|---|
| Forêt de Fontainebleau : 12 photos, 6 enregistrements, 7 h 21 de marche | [fontainebleau-8b.html](exemple/pc-rtx5080/fontainebleau-8b.html) | [fontainebleau-14b.html](exemple/pc-rtx5080/fontainebleau-14b.html) |
| Camargue, digue des salins : 14 photos, 6 enregistrements, 1 h 10 de marche | [camargue-8b.html](exemple/pc-rtx5080/camargue-8b.html) | [camargue-14b.html](exemple/pc-rtx5080/camargue-14b.html) |
| Massif du Néouvielle, du lac de Cap-de-Long au lac d'Orédon : 14 photos, 6 enregistrements, 3 h 31 de marche | [pyrenees-8b.html](exemple/pc-rtx5080/pyrenees-8b.html) | |

Les mêmes carnets, à imprimer (PDF A4, 4 à 5 Mo) : [Fontainebleau](exemple/pc-rtx5080/fontainebleau-8b.pdf) · [Camargue](exemple/pc-rtx5080/camargue-8b.pdf) · [Néouvielle](exemple/pc-rtx5080/pyrenees-8b.pdf). Couverture illustrée, carte dépliée à l'italienne, relevé des observations, une planche par espèce, les décisions de l'agent et son journal ; chaque chant est dessiné en sonogramme, avec un QR code qui fait jouer l'enregistrement sur le téléphone, à partir du bon passage.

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
| ![Les décisions de l'agent](exemple/captures/camargue-06-decisions.jpg) | ![Les décisions de l'agent dans le Néouvielle](exemple/captures/pyrenees-06-decisions.jpg) |
| Les décisions de l'agent : ce que l'IA a choisi seule, et pourquoi, avec un dossier par enquête | Dans le Néouvielle : 10 doutes examinés, 38 vérifications choisies par Ministral |
| ![Téléphone](exemple/captures/fontainebleau-07-telephone-couverture.jpg) | ![Téléphone, planche](exemple/captures/camargue-08-telephone-planche.jpg) |
| Sur téléphone : la couverture | Sur téléphone : une planche |
| ![Carte du Néouvielle](exemple/captures/pyrenees-02-carte.jpg) | ![Planches du Néouvielle](exemple/captures/pyrenees-03-planches.jpg) |
| Dans les Pyrénées : d'un lac à l'autre, 7 km reconstitués sur les sentiers | Lézard, criquet, accenteur : ce qui n'est pas sûr s'arrête à la famille, avec sa piste |

Toutes les captures sont dans [`exemple/captures/`](exemple/captures/).

## Ce que fait l'agent

Tu lui donnes un dossier : les photos (JPEG avec la position GPS, comme tous les téléphones) et les enregistrements (mp3, m4a, wav). L'agent fait le reste, étape par étape, et note tout dans un journal imprimé à la fin du carnet.

| Étape | Outil local | Ce qu'il en sort |
|---|---|---|
| Lire la balade | EXIF, horodatage des fichiers | heure et lieu de chaque photo, position des sons déduite du trajet |
| Écouter | **BirdNET 2.4** (Cornell Lab), sur le processeur | les oiseaux de chaque enregistrement (tous formats de téléphone, convertis par ffmpeg), avec le meilleur passage |
| Regarder | **BioCLIP 2** (Imageomics), 950 000 espèces du vivant, sur la carte graphique si elle est là | plantes, insectes, papillons, champignons... ; il regarde la photo entière et son centre, où un sujet lointain prend plus de place |
| Vérifier | liste hors-ligne des 30 000 espèces observées en France, avec leurs observations par mois et par zone de la France | écarte les espèces d'autres continents, favorise celles qu'on voit autour du lieu de la balade à cette saison, reconnaît les anciens noms (*Sylvia* devenu *Curruca*) ; un oiseau que la carte de BirdNET n'attend pas est gardé s'il est vu dans la région à cette saison |
| N'affirmer que ce qu'il mesure | probabilités de BioCLIP additionnées par genre, famille, ordre, classe, règne | l'espèce n'est écrite que si elle atteint 70 % ; sinon le carnet s'arrête au genre, à la famille... et garde l'espèce la plus probable comme piste sur la planche ([détails](#quand-lagent-doute-il-enquête)) |
| Enquêter sur ses doutes | **Ministral 3 8B** (Mistral AI, via Ollama), qui appelle lui-même les outils de l'agent | pour chaque photo ou chant pas sûr, il choisit quoi vérifier : recadrer la photo et relancer BioCLIP, comparer deux candidats, consulter le lieu et la saison, demander un deuxième avis visuel (Ministral voit les images), réécouter le chant avec d'autres réglages, te poser la question ; puis il décide jusqu'où affirmer |
| Te demander | toi, dans la console, et sa mémoire locale | quand il doute encore, il te montre ses candidats et te laisse trancher ; il retient ta réponse pour les balades suivantes ([détails](#quand-lagent-doute-il-te-demande)) |
| Dessiner la carte | tuiles OpenStreetMap en cache | itinéraire reconstitué sur les vrais sentiers, lavis aquarelle, lieux-dits ; la balade rejouée sur la carte, observation par observation |
| Vérifier les espèces protégées | base Statuts de l'INPN, embarquée dans le dépôt, et une grille des départements | pour chaque espèce, là où tu l'as vue : sa protection, les listes rouges de France et de la région, les espèces sensibles ; une alerte sur la planche, avec quoi faire et quoi éviter, et la position des plus fragiles gardée secrète dans tout ce qui se partage ([détails](#les-espèces-à-protéger)) |
| Peindre | **FLUX.2 [klein] 4B** (Black Forest Labs), sur la carte graphique ; sans elle, un filtre OpenCV ; librosa | une aquarelle par photo, un portrait pour chaque oiseau entendu, un sonogramme à l'encre par chant |
| Relire les aquarelles | **BioCLIP 2** | vérifie que l'espèce reste reconnaissable sur chaque aquarelle ; sinon l'agent repeint, puis revient au filtre |
| Se documenter | fiches Wikipédia FR en cache | les faits que l'écrivain a le droit d'utiliser |
| Écrire | **Ministral 3 8B** (via Ollama, ou un fichier GGUF avec llama.cpp) | titre, récit de la journée, une note par espèce, un défi pour la prochaine balade |
| Raconter une anecdote | l'article Wikipédia FR entier de chaque espèce, en cache ; **Ministral 3 8B** | un « Le savais-tu ? » par espèce : Ministral choisit une phrase de l'article et la recopie, l'agent la relit mot à mot contre sa source, puis la fait relire par Ministral ; refusée, c'est la phrase de l'article qui est citée, avec son lien ([détails](#le-savais-tu--une-anecdote-vérifiée-par-espèce)) |
| Se souvenir | ta collection, dans un dossier local | range la balade avec toutes les précédentes, signale dans le carnet les premières fois, tient à jour la page « Ma collection » ([détails](#ta-collection-dune-balade-à-lautre)) |
| Comparer les saisons | ta collection, les observations mois par mois de la liste de France, **Ministral 3 8B** | reconnaît un sentier déjà parcouru à une autre saison, met les deux balades côte à côte et explique chaque espèce absente par le calendrier ([détails](#le-même-sentier-dune-saison-à-lautre)) |
| Comparer à ce qu'il avait annoncé | ta fiche de sortie, préparée avant de partir | « Attendu, vu » : les espèces annoncées trouvées, ses paris tenus, les surprises qu'il n'attendait pas ([détails](#avant-la-balade-lagent-prépare-ta-sortie)) |
| Lire le carnet à voix haute | **Pocket TTS** (Kyutai), voix « Estelle », sur le processeur ; **Whisper** large-v3-turbo sur la carte graphique (small sur le processeur sinon) | le carnet lu dans la page, planche par planche, chaque oiseau suivi de son vrai chant ; Whisper réécoute chaque phrase, et l'agent la fait relire si un nom d'espèce ou de lieu est mal entendu |
| Faire le bilan | **Ministral 3 8B**, qui appelle lui-même les outils de l'agent ; **Pocket TTS** | les trois moments forts de la balade, que Ministral choisit parmi les rencontres que les faits rendent marquantes ; la voix finit le carnet par ce bilan ([détails](#le-bilan-de-la-balade-lu-à-voix-haute)) |

Les aquarelles sont peintes d'après tes photos par un modèle de diffusion qui tourne sur la carte graphique, avec la consigne d'en faire une copie fidèle (même cadrage, même sujet, mêmes couleurs, rien d'ajouté). L'agent recale ensuite les couleurs de chaque aquarelle sur celles de la photo, puis la fait relire par BioCLIP : si l'espèce n'y est plus reconnaissable, il la repeint, et au second échec il garde le filtre classique.

![Avant / après des aquarelles](exemple/captures/aquarelles-avant-apres.jpg)

Le carnet se lit aussi à voix haute : un bouton « Écouter le carnet » sous les chiffres de la balade, puis une petite barre en bas de la page (pause, passage suivant, arrêt). La voix lit le titre, le récit, chaque planche dans l'ordre de la page, en entourant celle qu'elle lit, puis le mot de la fin et le bilan de la balade ; après chaque oiseau, c'est son vrai chant enregistré qu'on entend. La voix tourne sur le processeur, en parallèle sur quatre cœurs (6 minutes d'écoute pour la Camargue, préparées en 3 minutes environ quand Whisper a la carte graphique, 5 à 6 minutes sans elle). Elle lit mal les chiffres tels quels : l'agent écrit d'abord les heures, les distances et les pourcentages en toutes lettres, et les noms latins comme ils se prononcent à la française (« Linum strictum », « Linomme strictomme »). Puis Whisper réécoute chaque phrase ; si un nom d'espèce ou de lieu n'y est pas, l'agent la fait relire, jusqu'à quatre fois, et garde la meilleure prise. Il compare à l'oreille, pas à la lettre : « saut de Salomon » vaut « sceau de Salomon », mais « huppé » lu « up » ne passe pas. Les noms encore douteux après quatre prises sont notés dans le journal. `--sans-voix` saute cette étape.

Sous la carte, **« Revivre la balade »** rejoue la journée en une vingtaine de secondes : le trait avance sur les sentiers, l'heure tourne dans un coin de la carte, et chaque observation apparaît à l'endroit et à l'heure où elle a été faite, avec son nom et sa vignette peinte. Le film mêle le temps et la distance à parts égales : une longue halte ne le fige pas, un long trajet sans rien voir n'est pas sauté. Avec la trace GPS du téléphone, il suit les heures de la trace. Tout est dans le fichier du carnet : il se rejoue hors connexion, et la carte imprimée reste la carte entière.

Garde-fous : l'écrivain ne reçoit que des faits (observation + fiche) et a pour consigne de ne rien inventer. Chaque identification affiche sa certitude (« sûr », « probable », « à confirmer ») et le score du modèle qui l'a produite ; quand l'espèce n'est pas sûre, la planche dit jusqu'où l'agent s'arrête et quelle est sa piste.

## Quand l'agent doute, il enquête

**Il n'affirme que ce qu'il mesure.** BioCLIP donne une probabilité à chaque espèce de France ; l'agent additionne celles des espèces d'un même genre, d'une même famille, et ainsi de suite jusqu'au règne. Il n'écrit le nom d'une espèce que si elle atteint 70 %. Sinon il s'arrête au premier rang qui les atteint et garde l'espèce la plus probable comme piste. La planche le dit : « Je m'arrête au genre : l'espèce n'est pas sûre. Sans doute violette des chiens (*Viola canina*)... ». Le seuil a été choisi sur le [témoin de 200 photos](#sur-200-photos-et-60-chants-jamais-vus) : à 70 %, 145 espèces affirmées justes pour 4 fausses (avant, l'agent nommait toujours une espèce : 164 justes, 21 fausses) ; à 65 %, 6 fausses passent ; à 75 %, on perd 4 bonnes.

**Ministral enquête sur chaque doute.** Pour chaque photo ou chant qui n'est pas « sûr », Ministral 3 8B reçoit les faits (les candidats de BioCLIP ou de BirdNET avec leurs scores, et ce que les mesures permettent d'affirmer), puis choisit lui-même ses outils par appel de fonctions, un à la fois, jusqu'à conclure :

| Outil | Ce qu'il fait |
|---|---|
| `regarder_de_plus_pres` | recadre la photo (zone et cadrage au choix de Ministral, qui voit la photo) et relance BioCLIP avec cette vue en plus : la meilleure espèce tient-elle ? |
| `comparer` | met face à face la meilleure piste et un autre candidat déjà cité : avis de BioCLIP, observations près d'ici et à cette saison |
| `lieu_et_saison` | combien de fois une espèce est observée dans un carré de 300 km autour du lieu, et à quelle saison |
| `avis_visuel` | Ministral regarde la photo : plante, animal ou champignon ? En cas de désaccord, l'agent cherche la meilleure piste de BioCLIP dans l'autre règne |
| `reecouter` | relance BirdNET sur l'enregistrement, plus sensible ou avec des fenêtres qui se chevauchent |
| `demander_au_promeneur` | garde la question pour toi, à la fin de l'enquête (seulement si tu es là) |
| `conclure` | jusqu'où affirmer la photo (espèce, genre, famille...), ou garder ou écarter le chant |

Les garde-fous (`carnet/enquete.py`) :

- **il décide de la démarche, les faits viennent des outils** : il ne tape aucun nom d'espèce, il choisit un rang ; sa raison n'est gardée dans le journal que si elle ne cite aucun chiffre absent des résultats des outils ;
- **il ne peut pas affirmer plus que les mesures** (« Refusé : les mesures ne permettent pas d'affirmer l'espèce ; au mieux règne Plantae ») ; s'il veut s'arrêter plus haut qu'elles, il lui faut un fait donné par un outil : un recadrage où BioCLIP change d'avis, une meilleure piste rarement vue près d'ici ou à cette saison, un deuxième avis qui voit un autre règne ; un chant ne s'écarte qu'après une réécoute qui ne l'entend plus ;
- **un budget** : 6 outils par observation, 80 par balade ; s'il n'a pas conclu, la règle décide ; un appel d'outil illisible lui est signalé une fois ;
- **un repli** : si le modèle ne sait pas appeler d'outils (un fichier GGUF lu par llama.cpp, un modèle sans outils) ou si Ollama ne répond plus, l'agent revient à sa règle fixe et le note dans le journal.

Chaque décision s'affiche en direct dans [l'appli](#lappli--glisse-ta-balade-regarde-lagent-travailler), dans [les décisions de l'agent](#les-décisions-de-lagent-dans-le-carnet) et dans le journal du carnet. Extrait du journal, sur la balade de Fontainebleau :

```
J'enquête sur mes doutes — 3 photo(s) et 2 chant(s) pas sûrs : pour chacun, ministral-3:8b choisit ses outils, 6 au plus, puis conclut ; mes mesures bornent ce qu'il peut affirmer
    Sceau-de-Salomon odorant ? (10 h 24) · je regarde de plus près — Zone centre, cadrage serré : la meilleure piste tient, Sceau-de-Salomon odorant (Polygonatum odoratum) à 95 % ; puis Sceau-de-Salomon multiflore (Polygonatum multiflorum) à 5 %.
    [...]
    Sceau-de-Salomon odorant ? (10 h 24) · je conclus — Je m'arrête à l'espèce : Sceau-de-Salomon odorant (Polygonatum odoratum). Pourquoi : « les deux espèces sont bien présentes ici à cette saison, mais la photo correspond mieux au Sceau-de-Salomon odorant (Polygonatum odoratum) selon BioCLIP. »
    Alouette lulu ? (12 h 14) · je réécoute — Réécoute (fenêtres qui se chevauchent) : BirdNET entend encore Alouette lulu (Lullula arborea) jusqu'à 53 % (au premier passage : 40 %).
    [...]
    Oligotrophus juniperinus ? (16 h 30) · je demande un deuxième avis — Désaccord : BioCLIP y voit un animal, le deuxième avis une plante. Meilleure piste de BioCLIP dans ce règne : Arceuthobe (Arceuthobium oxycedri) (1 %). L'identification restera « à confirmer ».
    [...]
Je tranche — 6 espèce(s) affirmée(s), 3 arrêt(s) au genre, 2 arrêt(s) à la famille, 1 arrêt(s) au règne ; 693 jetons, 19 outils appelés
```

Mesuré sur le même témoin (`python tools/eval_2026.py run --agent ollama:ministral-3:8b`) :

| 200 photos et 60 chants de 2026 | Avant | Règle seule | Règle et enquête de Ministral |
|---|---|---|---|
| Meilleure piste juste à l'espèce | 164 | **168** | **168** |
| Espèces affirmées : justes / fausses | 164 / 21 | 145 / 4 | **145 / 3** |
| Affirmations fausses, à tous les rangs | 28 | 9 | 9 |
| Chants : bonne espèce trouvée, espèces en plus | 52/60, 28 | 52/60, 28 | 52/60, 28 |

L'enquête ne change jamais la meilleure piste : elle ne peut que s'arrêter plus haut, avec une raison, ou te demander. Sur le témoin, elle retire une espèce fausse de plus sans perdre de bonne. Sur les démos, elle prend 13 s (Fontainebleau), 15 s (Camargue) et 21 s (Néouvielle).

### Les décisions de l'agent, dans le carnet

Juste avant le journal, le carnet a une partie **« Les décisions de l'agent »** : ce que l'IA a choisi seule, et pourquoi. Un tampon sur la couverture (« 10 doutes examinés ») y mène.

- **quatre comportements en chiffres** : *J'enquête sur mes doutes* (doutes examinés, vérifications choisies par Ministral), *Je n'affirme que ce que je mesure* (planches arrêtées avant l'espèce, demandes de Ministral refusées par les garde-fous, fois où il a été plus prudent que les mesures, espèces écartées car absentes de France), *Je te demande* (questions posées, tes réponses, réponses reprises de sa mémoire) ou *Je garde mes doutes* sans toi, et *Je me relis* (aquarelles relues par BioCLIP et refaites, phrases inventées retirées, phrases de la voix relues après Whisper) ;
- **ce que Ministral a choisi de vérifier**, outil par outil ;
- **un dossier par enquête**, relié à sa planche dans les deux sens : d'où l'agent partait (ce que les mesures permettaient), chaque outil choisi avec son résultat en quelques mots, les refus des garde-fous barrés en rouge, le verdict en tampon (« espèce affirmée », « arrêt à la famille », « remonté à la famille », « chant gardé », « chant écarté », « règle fixe ») et la raison donnée par Ministral, gardée seulement si elle ne cite aucun chiffre inventé.

Sur la planche, une ligne mène à son enquête : « Enquête de l'agent : 3 vérifications, remonté à la famille ↓ ». Dans le PDF, la partie tient sur deux ou trois pages et remplace le détail outil par outil du journal. Dans l'appli, la même enquête s'écrit en direct sur chaque photo et chaque enregistrement, avec un tableau de bord en haut de la table (doutes examinés, vérifications choisies, refus des garde-fous, questions). Tout vient du journal de l'agent : chaque appel d'outil y porte sa photo ou son chant, son résultat en bref et, à la fin, son verdict (`carnet/enquete.py`, mis en page par `carnet/decisions.py`).

## Quand l'agent doute, il te demande

Après son enquête, l'agent te pose la question quand Ministral a jugé que tu pouvais trancher (sans modèle d'enquête, il te demande pour tout ce qui n'est pas « sûr »). Il te la pose dans la console, ou dans [l'appli](#lappli--glisse-ta-balade-regarde-lagent-travailler) avec la photo sous les yeux, avec ses candidats :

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

Ministral décide s'il faut te demander ; la question elle-même est écrite par l'agent, à partir des seuls faits (fichier, heure, candidats des modèles) : il n'y a rien à inventer. Sans console (lancement depuis un script) ou avec `--sans-questions`, l'agent ne demande rien : il applique ce qu'il a appris et garde ses doutes, marqués dans le carnet. C'est ce que fait `lancer-demo.bat`, pour que la démo aille au bout sans t'attendre.

## Ta collection, d'une balade à l'autre

Après chaque carnet, l'agent range la balade dans ta collection et la compare à toutes celles d'avant, dans l'ordre des dates (pas des lancements). Dans le carnet :

- une espèce rencontrée pour la première fois porte le tampon **« Première fois ! »** ; un oiseau déjà vu mais jamais enregistré, **« Premier chant »** ; déjà entendu mais jamais photographié, **« Première photo »** ;
- les autres disent depuis quand elles sont là : « Dans ta collection depuis le 18 mai 2023 (Forêt de Fontainebleau) · 2e rencontre » ;
- la couverture compte les premières fois, et ce chiffre ouvre la page **Ma collection** (`ma-collection.html`, à côté du carnet) : tes balades, puis toutes tes espèces par groupe, avec leur aquarelle, la date et le lieu de la première rencontre, et le nombre de balades où tu les as croisées. Chaque oiseau entendu y garde l'extrait de son chant, celui que fait entendre le carnet : ▶ sur sa vignette pour le réécouter (le plus récent, si tu l'as enregistré à plusieurs balades), ou un bouton « les chants à la suite » pour tout le groupe, chaque oiseau montré pendant qu'il chante.

Avec les trois démos faites dans l'ordre, le carnet de Camargue compte 18 premières fois et une retrouvaille : le rossignol philomèle, déjà entendu à Fontainebleau ; celui du Néouvielle en compte 14, et la collection atteint 44 espèces en trois balades. Voir [la collection des trois balades](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/ma-collection.html).

Les règles du jeu :

- une espèce n'entre dans la collection que « sûre » ou « probable ». Une observation « à confirmer » attend sur le côté, et compte dès que tu la confirmes (relance le carnet de la balade : l'agent te pose la question). Un genre ou une famille ne compte pas comme une espèce ;
- une balade relancée remplace la précédente, rien n'est compté deux fois ; un ancien nom (*Sylvia melanocephala* chez BirdNET) est ramené au nom actuel (*Curruca melanocephala*) ;
- le premier carnet ne tamponne pas chaque planche : sa couverture dit seulement combien d'espèces ouvrent ta collection.

La collection vit dans `~/.cache/carnet-de-terrain/collection/` (un fichier `collection.json`, une vignette par espèce et par balade, et l'extrait de chaque chant enregistré, quelques secondes en MP3, dans `chants/`) et ne quitte pas la machine ; `--collection <dossier>` en choisit un autre, et pour tout oublier, il suffit d'effacer ce dossier. `python -m carnet.collection --sortie ma-collection.html` refait la page à tout moment. Depuis un autre programme, `carnet.collection.resume()` renvoie toute la collection (prête pour JSON) et `carnet.collection.page()` écrit la page. `tests/test_collection.py` vérifie tout cela sans aucun modèle.

## Le même sentier, d'une saison à l'autre

Retourne sur un sentier déjà parcouru, à une autre saison : l'agent s'en aperçoit tout seul. Après chaque carnet, il pose l'itinéraire de la balade (celui recalé sur les vrais sentiers) sur ceux de ta collection. S'il en longe un à moins de 150 m sur au moins 1 km, et sur au moins un quart de la balade, c'est le même sentier ; entre plusieurs, il choisit une balade d'un autre mois, puis celle qui partage le plus de chemin.

Il écrit alors, à côté du carnet, la page **`saisons.html`**, qui met les deux balades face à face :

- **les deux chemins** sur une même carte aquarelle, chacun de sa couleur, avec les endroits revus numérotés ;
- **au même endroit** : les observations faites à moins de 350 m l'une de l'autre, une de chaque saison, côte à côte ; ici comme plus bas, chaque oiseau entendu se réécoute d'un clic (▶), et le pic noir, entendu aux deux saisons, en mai comme en octobre ;
- **ce que la saison a changé** : les espèces sûres ou probables de chaque balade, par groupe (oiseaux, plantes, champignons...) ;
- **seulement en mai, seulement en octobre, aux deux saisons** : chaque espèce absente de l'autre balade reçoit son explication, tirée des observations mois par mois de la liste des espèces de France. Par exemple : « Hors saison en octobre : 0,5 % de ses observations en France sont faites en octobre, 55 % en mai » pour l'ancolie commune. *Hors saison*, c'est moins de 2 % des observations de l'année dans le mois de l'autre balade, et au moins quatre fois moins que le mois où l'espèce a été vue ; *plus rare*, deux fois moins ; sinon elle est *toujours là*, mais pas dans ce carnet ;
- un court récit, écrit par Ministral 3 à partir de ces seuls chiffres et passé au même garde-fou que le carnet : une phrase qui cite un nombre absent des faits est retirée.

Dans le carnet lui-même, la couverture porte un tampon (« 5,0 km déjà parcourus le 18 mai 2023 ») qui ouvre la page, et chaque planche prise près d'une observation de l'autre balade le dit : « Au même endroit le 18 mai 2023 : Pic noir, à 90 m d'ici ». Dans l'appli, un bouton « Les deux saisons » apparaît à côté du carnet. La copie à envoyer à un ami garde ces mentions, sans le lien : la page reste chez toi.

Pour essayer avec les démos, dans le même dossier de collection, mai puis octobre :

```
python -m carnet demo/balade-fontainebleau --sortie sortie-mai --lieu "Forêt de Fontainebleau" --collection essai-saisons
python -m carnet demo/balade-fontainebleau-automne --sortie sortie-octobre --lieu "Forêt de Fontainebleau" --collection essai-saisons
```

Le second carnet reconnaît le sentier du premier, et `sortie-octobre/saisons.html` compare les deux. Publiés : [le carnet d'octobre](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-automne-8b.html) et [la page des deux saisons](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/saisons.html) (5,0 km de sentier en commun, une seule espèce aux deux saisons, le pic noir). `python -m carnet.saisons --collection essai-saisons --balade 2023-10-07` refait la page à tout moment (`--avec 2023-05-18` choisit l'autre balade, `--llm ollama:ministral-3:8b` fait écrire le récit ; sans lui, une phrase écrite par le code).

La balade d'automne de démo (`demo/balade-fontainebleau-automne`) est recomposée, et le dit : trois photos ont été prises le 7 octobre 2023 sur le sentier de la balade de mai, par le même naturaliste ; les neuf autres viennent d'autres naturalistes, en forêt de Fontainebleau, en automne (de 2023 à 2026), à leur vraie position GPS, avec l'heure remise dans l'ordre du parcours ; les six chants sont des enregistrements d'automne, trois à Fontainebleau et trois dans d'autres forêts de France. Tout est sous licence libre, auteur par auteur, dans ses [crédits](demo/balade-fontainebleau-automne/CREDITS.md). `tests/test_saisons.py` vérifie la comparaison sans aucun modèle.

## Avant la balade, l'agent prépare ta sortie

Dis-lui où tu vas et quand, et si tu veux ce qui te ferait plaisir (« surtout les oiseaux », « les fleurs de montagne »). L'agent cherche ce qu'on observe autour de ce lieu à cette saison, regarde ce qui manque à ta collection, puis **Ministral choisit lui-même ses outils** et retient les espèces à guetter. Il en fait une **fiche de sortie** (une page, à imprimer ou à ouvrir sur le téléphone), et la garde : **au retour, le carnet compare ce qu'il avait annoncé à ce que tu as trouvé.**

```
python -m carnet.preparation "Saintes-Maries-de-la-Mer" --date 2026-05-24 --envies "surtout les oiseaux"
```

Dans l'appli, c'est le cadre **« Avant de partir, prépare ta sortie »** : où, quand, tes envies, et l'agent travaille sous tes yeux, outil par outil.

![La fiche de sortie de la Camargue : six espèces à guetter, choisies par Ministral, chacune avec sa raison](exemple/captures/preparation-camargue.jpg)

| Étape | Outil | Ce qu'il en sort |
|---|---|---|
| Situer la balade | OpenStreetMap (Nominatim), une fois, puis le cache ; ou des coordonnées | le point de départ |
| Regarder ce qu'on observe autour | **iNaturalist** : les observations vérifiables à moins de 5 km (10 ou 20 si le coin est peu observé), au mois de la balade et aux deux voisins, jusqu'à la veille ; hors-ligne, la liste des espèces de France et ses observations par zone d'environ 100 km et par mois | les espèces les plus observées ici à cette saison, groupe par groupe |
| Regarder ta collection | ta collection locale | ce qui serait nouveau pour toi |
| Choisir ce que tu pourras guetter | **Ministral 3 8B**, qui appelle lui-même ses outils : `especes_du_coin`, `jamais_vues`, `saison`, `fiche`, `retenir`, `conclure` | quatre à six espèces à guetter, chacune avec sa raison, et un conseil |
| Écrire la fiche | une page HTML autonome | les espèces à guetter avec une photo de référence, les listes à cocher par groupe, le journal de l'agent |

Les garde-fous, comme pour l'enquête :

- **il ne retient qu'une espèce vraiment observée près du lieu à cette saison** : « Refusé : « Aigle royal » n'est pas dans les observations à moins de 5 km, d'avril à juin » ;
- **il choisit la raison, l'agent écrit la phrase** : facile à croiser, pas encore dans ta collection, c'est sa saison, plus discrète, ou tes envies. Chaque raison est vérifiée sur les chiffres des outils (une espèce « plus discrète » doit l'être vraiment) ; une raison fausse est remplacée par le constat des outils. La fiche ne contient donc aucune description inventée ;
- **son conseil perd toute phrase** qui cite un chiffre absent des résultats des outils, nomme une espèce qu'on n'observe pas ici, ou un lieu qu'aucun outil n'a donné ;
- **un budget** de 16 appels d'outils ; sans Ollama, ou avec un modèle qui ne sait pas appeler d'outils, une règle fixe prend les plus observées de chaque groupe, en commençant par tes envies.

Seule la position du lieu part de l'ordinateur, vers OpenStreetMap et iNaturalist, et leurs réponses restent dans le cache : la même sortie se prépare ensuite hors-ligne. Sans réseau du tout, l'agent se rabat sur sa liste hors-ligne, et la fiche dit qu'elle est moins précise.

**Sur le téléphone, la liste te suit.** Sous la fiche, l'appli du PC affiche un QR code : scanné avec le téléphone, il ouvre l'appli du téléphone avec la liste à guetter, gardée dans le téléphone, sans réseau. Pendant la balade, « À guetter » se déplie sous les boutons et se coche au fil des rencontres. La liste voyage dans l'adresse du QR code elle-même (compressée, après le `#`, que le navigateur n'envoie à aucun serveur) : le téléphone n'a besoin ni du PC ni d'internet pour la recevoir.

**Au retour, « Attendu, vu ».** L'agent retrouve la fiche de la balade : celle que le téléphone a emportée, sinon celle faite pour le même jour à moins de 25 km (ou `--preparation preparation.json`). Le carnet gagne une partie **« Attendu, vu »** : combien d'espèces annoncées tu as trouvées, ses paris tenus, et **les surprises**, avec ce que disaient les observations d'avant ta balade (« aucune observation à moins de 5 km à cette saison », tamponnée « pépite »). Chaque planche porte son tampon : « Pari tenu », « Annoncée » ou « Surprise ». Seules les espèces sûres ou probables comptent, comme pour la collection.

**Sur les trois balades de démonstration**, l'agent a préparé chaque sortie comme la veille au soir : observations jusqu'à la veille, Ministral 3 8B, 2 à 3 minutes par fiche sur un processeur de 4 cœurs sans carte graphique. Les fiches : [Camargue](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/camargue/preparation.html) · [Néouvielle](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/pyrenees/preparation.html) · [Fontainebleau](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/fontainebleau/preparation.html). Elles sont rangées avec les balades (`demo/balade-*/preparation.json`), et le carnet de chaque démo les retrouve tout seul.

| Balade | Tes envies | À guetter, choisies par Ministral | Au retour, « Attendu, vu » |
|---|---|---|---|
| Camargue, 24 mai | « surtout les oiseaux » | Flamant rose, Pluvier à collier interrompu, Fauvette à lunettes, Échasse blanche, Aigrette garzette, Pipit rousseline | **2 paris tenus sur 6** (Fauvette à lunettes, Échasse blanche) ; 7 des 28 espèces annoncées trouvées ; 12 surprises, dont la Rousserolle turdoïde et la Cisticole des joncs |
| Néouvielle, 29 juillet | « les fleurs de montagne » | Rhododendron ferrugineux, Dactylorhize tacheté, Grassette à grandes fleurs, Gentiane jaune, Raiponce hémisphérique, Saxifrage cotylédon | **1 pari tenu sur 6** (Rhododendron ferrugineux) ; 7 des 27 annoncées trouvées ; 7 surprises, dont la Pédiculaire des Pyrénées |
| Forêt de Fontainebleau, 18 mai | aucune | Rougegorge familier, Pinson des arbres, Hêtre commun, Pin sylvestre, Cercope sanguin, Lézard vert occidental | **aucun pari tenu** ; aucune des 26 annoncées ; 12 surprises, dont le Pic noir et le Pouillot de Bonelli |

Ce que vaut la liste elle-même, face aux espèces que les naturalistes ont identifiées sur chaque balade (`python tools/eval_preparation.py`) :

| Balade | Espèces de la balade | Dans la liste iNaturalist à 5 km | Dans ses 25 premières | Dans les 25 premières de la liste hors-ligne (100 km) |
|---|---|---|---|---|
| Camargue | 19 | 16 (sur 493 espèces) | 8 | 1 |
| Néouvielle | 18 | 16 (sur 832 espèces) | 6 | 6 |
| Forêt de Fontainebleau | 18 | 13 (sur 899 espèces) | 0 | 0 |

La liste du coin contient presque tout ce qu'on a croisé ; c'est son haut qui dépend de la balade. Au marais et en montagne, les espèces les plus observées sont bien celles qu'on rencontre. À Fontainebleau, la balade a surtout croisé des espèces moins courantes, loin derrière le hêtre et le rougegorge (le Pic noir n'est que 506e de la liste, le Pouillot de Bonelli 197e) : la fiche ne les annonçait pas, et le carnet le dit tel quel, avec ses 12 surprises. La liste hors-ligne fait aussi bien en montagne, mais mal en Camargue, où une ville voisine pèse autant que le marais dans sa zone de 100 km : c'est pourquoi iNaturalist passe d'abord.

`tests/test_preparation.py` vérifie tout cela sans réseau ni modèle : lieu et cache, rayon élargi quand le coin est peu observé, liste hors-ligne, règle et envies, un faux Ministral (espèce absente refusée, raison fausse remplacée, conseil nettoyé, outil inutile non proposé), repli, liste pour le téléphone, fiche retrouvée au retour, « Attendu, vu » dans le carnet, et le cadre de l'appli.

## Le bilan de la balade, lu à voix haute

À la fin du carnet, l'agent fait le bilan : **trois moments forts, qu'il choisit lui-même**, chacun sur une carte avec sa vignette peinte, l'heure, le lieu-dit, un tampon qui dit pourquoi et une phrase. La voix d'Estelle finit la lecture du carnet par ce bilan ; le bouton « Écouter le bilan » le fait entendre seul, et dans l'appli, **la voix le lit d'elle-même dès qu'il est prêt**, à la fin du travail.

- **Les faits d'abord.** L'agent passe en revue les rencontres affirmées (sûres ou probables) et note ce qui rend chacune marquante : une première fois pour ta collection, une surprise que ta fiche de sortie n'annonçait pas (avec le nombre d'observations près d'ici à cette saison), un pari tenu, une espèce vue et entendue, un doute que l'enquête a tranché, le même endroit qu'une autre balade, l'espèce la moins observée du coin à cette saison, un chant que BirdNET reconnaît à 95 % ou plus.
- **Ministral choisit.** Il appelle l'outil `rencontres` (les dix plus marquantes), au besoin `planche` pour le détail de l'une d'elles, puis `retenir` trois fois (un numéro de planche et une raison) et `conclure`. Les garde-fous refusent un numéro qui n'est pas une rencontre affirmée, une raison que les faits ne confirment pas (la rencontre reste, avec sa vraie raison) et un « conclure » avant les trois moments.
- **Le code écrit.** Ministral ne rédige aucune phrase du bilan : chacune est écrite d'après les faits (« Une surprise, absente de ma fiche de sortie ; aucune observation à moins de 5 km à cette saison avant ta balade. »). Sans Ollama, ou si le modèle ne choisit pas, une règle fixe prend la raison la plus forte de chaque rencontre, en variant les raisons et les groupes.

Essai sur les planches du carnet de Camargue, avec le vrai Ministral 3 8B sur le processeur (54 s, sans carte graphique) : il a lu les rencontres, retenu la rousserolle turdoïde (un chant sûr à 99 %), la fauvette des jardins (la moins observée du coin à cette saison) et le lentisque (première fois), puis conclu. Lu par Estelle, ce bilan dure 32 s, préparées en 107 s sur 4 cœurs sans carte graphique (Whisper réécoute chaque phrase). Le journal de l'agent garde chaque outil appelé, les refus et le choix final ; la version anglaise du carnet a son bilan en anglais, sans voix.

## Les espèces à protéger

Quand la balade croise une espèce rare ou protégée, sa planche le dit, et dit quoi faire et quoi éviter en la croisant. **Rien ne vient d'un modèle** : les statuts sont lus dans les textes officiels, embarqués dans le dépôt, et l'alerte est écrite par le code, chaque phrase avec sa source (l'arrêté et son article, la liste rouge et son année, avec le lien).

- **Les données.** La Base de connaissance Statuts de l'INPN (PatriNat, OFB-MNHN, version 18, 2025, Licence Ouverte) : protections nationale, régionales et départementales, listes rouges de France et des régions (UICN), directives européennes Habitats et Oiseaux, plans nationaux d'actions, et listes des espèces sensibles du SINP, dont la localisation précise ne se diffuse pas. 11 752 espèces de la liste de France ont au moins un statut. Le tout tient en 343 ko (`carnet/data/statuts.json.gz`), plus une grille des départements de 23 ko (`carnet/data/departements.bin.gz`, d'après IGN Admin Express) : ce sont les listes de la région et du département de la balade qui s'appliquent. `tools/build_statuts.py` les refait à partir des fichiers de l'INPN.
- **Trois niveaux.** **Alerte**, encadré rouge ouvert sur la planche : espèce menacée en France (en danger critique, en danger, vulnérable), en danger ou disparue dans la région, sur une liste d'espèces sensibles, ou protégée alors que la protection est rare dans son groupe (plantes, insectes...). **Attention**, encadré replié : vulnérable dans la région, quasi menacée, d'intérêt européen, sous plan national d'actions, ou cueillette réglementée dans le département. **Information**, une ligne : protégée, comme presque tous les oiseaux, amphibiens et reptiles. Pour un oiseau, c'est la liste rouge des nicheurs qui compte, celle des hivernants de novembre à février.
- **Quoi faire, quoi éviter.** Les conseils suivent le groupe (un oiseau, une orchidée, un amphibien, une chauve-souris...), la saison (« c'est la saison des nids : reste sur le sentier ») et le statut (ne pas repasser son chant, ne pas publier sa position, la signaler à un atlas), avec ce que la loi interdit d'après l'article cité. Une espèce nommée avec doute, ou seulement au genre, a son alerte au conditionnel : « si c'est bien elle », faire d'abord confirmer l'identification.
- **Dans le carnet.** La planche porte son encadré, la partie **« À protéger »** les rassemble après les planches, et la couverture un tampon rouge (« 6 espèces à protéger »). Le journal de l'agent a son étape, « Je vérifie les espèces protégées » (moins de 0,2 s). La version anglaise refait chaque phrase d'après les mêmes données, sans le modèle.
- **Sa position reste chez toi.** Pour une espèce en alerte, la copie à envoyer (`carnet.partage`) retire l'heure, le lieu-dit, son repère sur la carte (la balade rejouée ne la montre plus), les phrases du récit qui la nomment, l'heure et le lieu-dit de son moment fort dans le bilan, et la voix qui les lit : elle a été vue quelque part le long de la balade, pas à tel endroit. L'export pour la science arrondit sa position au dixième de degré dans le Darwin Core (environ 10 km, avec `informationWithheld`), et range ses photos à part pour iNaturalist (`inaturalist/a-masquer/`), avec la marche à suivre pour en masquer la position.

Sur les balades de démonstration : en Camargue, 6 espèces en alerte (dont le goéland railleur et la sterne naine) et 7 en attention ; dans le Néouvielle, le chocard à bec jaune (espèce sensible de Midi-Pyrénées) et l'apollon ; à Fontainebleau, l'alouette lulu, en danger en Île-de-France. Les carnets publiés n'ont pas encore cette partie : elle y entrera à leur prochaine génération.

## Le savais-tu ? Une anecdote vérifiée par espèce

Sous chaque planche nommée à l'espèce ou au genre, l'agent ajoute **« Le savais-tu ? »** : une anecdote courte, avec sa source, la section de l'article Wikipédia d'où elle vient (un lien à l'écran, la section seule sur papier). Le risque d'un tel encadré, c'est l'anecdote inventée : un petit modèle local enjolive volontiers ce qu'il redit. L'agent suit donc une règle simple : **pas d'anecdote plutôt qu'une anecdote fausse**.

1. **La source.** L'article Wikipédia entier de l'espèce, celui de sa fiche, est lu une fois puis gardé dans le cache local : hors connexion ensuite. Comme pour la fiche, la seule chose envoyée est le titre de l'article (le nom latin).
2. **Le tri.** Le code découpe l'article en phrases et garde celles qui promettent (comportement, usages, croyances, histoire, origine du nom, records), deux au plus par section, et seulement celles qui se lisent seules : ni « ce dernier », ni un « il » qui renverrait à autre chose que l'espèce (« Le pic noir a une calotte rouge. Elle est plus grande chez le mâle » : ce « elle », c'est la calotte). Jamais la classification, ni le statut de protection, ni la phrase d'où vient déjà la note de la planche.
3. **Le choix.** Ministral 3 8B en choisit une par son numéro, ou aucune, et la recopie : il a seulement le droit de remplacer le « il » du début par le nom de l'espèce et de couper la fin.
4. **La relecture, en deux temps.** Le code compare la recopie à sa source, mot à mot : pas un chiffre, un nom propre ni un mot plein de plus, et aucune réserve perdue (« sauf », « pas », « certaines »...). Puis Ministral la relit, dans un appel à part qui ne voit que les deux phrases : il écrit d'abord ce que la recopie ajoute, puis son verdict.
5. **Le repli.** Refusée, la recopie laisse la place à la phrase de l'article, citée telle quelle entre guillemets. Sans phrase qui se lise seule, ou si Ministral n'en choisit aucune, la planche n'a pas d'anecdote.

**Essai sur les 67 espèces des quatre balades de démonstration**, avec Ministral 3 8B : 57 planches reçoivent une anecdote, 10 n'en ont pas (9 sans phrase sûre, 1 sans article Wikipédia). Le modèle enjolive souvent ce qu'il recopie, et 48 recopies sur 57 ont été refusées : 42 par la vérification mot à mot, 6 par la relecture. Parmi elles, la digitale qui aurait fait peindre Van Gogh en jaune (« teintant ses toiles de jaune »), un nid de rousserolle « comme un hamac invisible », une ancolie devenue « fleur mystérieuse ». À chaque fois, c'est la phrase de l'article qui est citée, entre guillemets. Un premier essai tolérait un mot nouveau et a laissé passer « aussi bon que le type » devenu « aussi bon que le cèpe » : la vérification n'en tolère plus aucun. Sur 14 paires de phrases préparées à la main, la relecture en juge 13 correctement et n'accepte aucune phrase fausse. Posée en simple « OUI ou NON », la même question donnait toujours la même réponse (5 justes sur 11) : c'est pour cela que la relecture écrit d'abord ce qu'elle voit, puis tranche.

Temps : 12 s par espèce en moyenne sur un processeur 4 cœurs sans carte graphique (un ou deux appels au modèle), soit environ 3 minutes pour les 16 espèces de Fontainebleau, plus le premier téléchargement des articles ; avec la carte graphique, pas encore mesuré. Rien à installer de plus.

Le journal de l'agent compte les anecdotes et montre chaque recopie refusée, avec la raison. Sans Ollama, la règle cite telle quelle la phrase la mieux notée, si sa note est assez haute. La version anglaise du carnet traduit l'anecdote comme ses autres phrases (relue : mêmes chiffres, mêmes noms latins). Rapport complet de l'essai, espèce par espèce : [`exemple/savais/essai-ministral-3-8b.md`](exemple/savais/essai-ministral-3-8b.md) (`python tools/eval_savais.py`).

## Envoyer un carnet à quelqu'un

Le carnet est déjà un seul fichier : les aquarelles, la carte, les sonogrammes, les chants, la lecture à voix haute et les polices sont dedans, rien n'est chargé ailleurs. Il s'ouvre dans n'importe quel navigateur, sur un téléphone comme sur un PC, même sans connexion.

Reste ce qui ne marche que chez toi. **`python -m carnet.partage sortie/carnet.html`** en écrit une copie prête à partir :

- le lien vers **Ma collection** s'en va, puisque cette page n'existe que sur ta machine ; le compte d'espèces, lui, reste sur la couverture ;
- le carnet parle de toi à la troisième personne (« les photos n'ont jamais quitté l'ordinateur du promeneur ») et dit à celui qui le reçoit que tout tient dans ce fichier ;
- il est nommé pour une boîte aux lettres : `Carnet de terrain - Forêt de Fontainebleau - 18 mai 2023.html` ;
- la position des [espèces à protéger](#les-espèces-à-protéger) n'y est plus : ni l'heure ni le lieu-dit de leur planche, ni leur repère sur la carte, ni les phrases du récit qui les nomment.

Si ta messagerie limite les pièces jointes, `--max 5` descend sous 5 Mo en abîmant le moins possible, dans cet ordre : aquarelles plus petites d'abord (elles font 880 px pour 320 à 540 px affichés), puis voix un peu plus sourde, puis voix retirée. **Les chants enregistrés et leurs sonogrammes ne sont jamais retouchés : ce sont les pièces du relevé.** `--sans-voix` enlève la lecture à voix haute d'un coup. Sur le carnet de Fontainebleau (7,2 Mo) : 5,8 Mo avec `--max 6`, 4,9 Mo avec `--max 5`, 2,7 Mo avec `--max 3`, et la copie dit à chaque fois ce qu'elle a dû faire.

Le carnet peut aussi écrire cette copie dans la foulée, avec `--partager` (sans dépasser 9 Mo ; `--partager 5` pour une autre limite). Dans l'appli, le bouton **« Envoyer à un ami »** la prépare et la propose à enregistrer.

## Partager avec les sciences participatives

Une balade bien relevée sert aussi la science : une espèce vue à telle heure, à tel endroit, c'est exactement ce que collectent iNaturalist, Faune-France et le GBIF. **`python -m carnet ma-balade --sciences`**, ou le bouton **« Partager avec la science »** de l'appli, prépare tes observations pour eux dans `sortie/sciences-participatives/`. Rien n'est envoyé : c'est toi qui choisis où, avec ton compte.

**Seul part ce que le carnet affirme sans doute.** Une espèce « sûre » part à l'espèce. Quand l'agent s'est arrêté au genre avec assurance, le genre part seul, signalé comme tel dans chaque fichier, avec la piste de l'espèce donnée comme piste. Le reste (« probable », « à confirmer », famille et au-dessus) reste dans le carnet, et le mode d'emploi dit pourquoi : une espèce que tu confirmes en répondant aux questions de l'agent part avec les autres. Sur le carnet publié de Fontainebleau : 12 observations sur 19 (9 à l'espèce, 3 au genre), 7 gardées.

| Fichier | Pour | Ce qu'il contient |
|---|---|---|
| `inaturalist/` | iNaturalist | les photos et les chants, nommés « Nom scientifique - date heure ». Une photo garde son heure et sa position (EXIF) et reçoit le nom en mot-clé (XMP) : glissée sur la page d'envoi d'iNaturalist, l'espèce, l'heure et le lieu se remplissent seuls. Pour un chant, l'heure et la position sont dans le mode d'emploi |
| `faune-france.xlsx` | Faune-France, NaturaList | les animaux seulement : date, heure, nom scientifique et français, position (WGS84), lieu-dit, comment l'espèce a été reconnue. Le nombre d'individus est à remplir. L'import de fichier n'est ouvert qu'aux comptes qui en ont reçu le droit ; sinon, le tableau sert à saisir |
| `darwin-core.zip` | GBIF, INPN, atlas, associations | une archive Darwin Core (`occurrence.txt` + `meta.xml`), le format d'échange des données de biodiversité : qui a identifié (BioCLIP 2, BirdNET, ou toi quand tu as confirmé ou corrigé), comment, et un identifiant qui reste le même d'un export à l'autre. L'observateur est laissé vide : c'est toi qui choisis sous quel nom tes données circulent |
| `LISEZ-MOI.txt` | toi | le mode d'emploi pas à pas, la liste de ce qui part (heure, lieu-dit, position) et de ce qui reste, avec la raison |

**Les espèces à protéger partent floutées** là où elles seraient publiques : dans `darwin-core.zip`, leur position est arrondie au dixième de degré, sans lieu-dit, et la ligne le dit (`dataGeneralizations`, `informationWithheld`) ; leurs photos et leurs chants vont dans `inaturalist/a-masquer/`, à envoyer à part en réglant la géoconfidentialité de l'observation sur « Masquée ». Le tableau pour Faune-France garde leur position exacte, dont l'atlas a besoin pour les suivre : il ne se donne qu'à lui.

Pour un carnet déjà écrit : `python -m carnet.sciences sortie/`. Un carnet écrit avant cet export n'a pas encore l'heure et la position de chaque fiche dans son `carnet.json` : ajoute `--balade <dossier>`, l'agent les relit dans les fichiers. Les balades de démonstration sont faites des photos et des sons d'autres naturalistes, et leurs sons ont été recalés sur l'horaire de la balade : leur mode d'emploi le dit en tête, et il ne faut rien en envoyer en son nom.

## Le carnet en anglais aussi

Avec `--anglais`, ou la case **« Aussi en anglais »** de l'appli, le carnet porte aussi sa version anglaise, dans le même fichier : un lien **Français · English** en haut à droite passe de l'une à l'autre (le choix est retenu pour les carnets suivants), et `carnet.html?lang=en` l'ouvre directement en anglais. Les aquarelles, les chants et la carte ne sont qu'une fois dans le fichier : la version anglaise n'ajoute que son texte, quelques dizaines de ko.

La traduction se fait sur l'ordinateur, en trois couches, de la plus sûre à la plus libre :

- les mots fixes de la page, les étapes du journal et leurs détails chiffrés, les phrases types de l'agent (ses doutes, ce qui reste à confirmer, ses conseils), les jours, les mois, les rangs et les certitudes viennent d'un lexique écrit à la main (`carnet/anglais.py`) ; les heures passent à l'anglaise (14:37), les virgules des décimales en points ;
- les noms des espèces viennent d'iNaturalist en anglais : 15 448 des 30 121 espèces de France y ont un nom anglais (`carnet/data/noms_anglais.tsv.gz`, refait par `tools/build_noms_anglais.py`), les autres gardent leur nom latin. Ils sont posés dans les phrases avant la traduction : le modèle ne les traduit jamais lui-même ;
- les phrases écrites par le modèle (récit, notes, défi, détails du journal, dossiers d'enquête) sont traduites par le modèle local, puis relues. Une traduction qui perd ou invente un chiffre, perd ou invente un nom latin, ou reste en français est redemandée une fois, puis refusée : la phrase garde alors son français, et le journal dit combien de phrases sont dans ce cas.

Les carnets d'exemple portent leur version anglaise : [Camargue](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/camargue-8b.html?lang=en) · [Néouvielle](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/pyrenees-8b.html?lang=en) · [Fontainebleau](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-8b.html?lang=en), et leurs PDF anglais : [Camargue](exemple/pc-rtx5080/camargue-8b.en.pdf) · [Néouvielle](exemple/pc-rtx5080/pyrenees-8b.en.pdf) · [Fontainebleau](exemple/pc-rtx5080/fontainebleau-8b.en.pdf).

La voix lit le carnet en français : la version anglaise n'a pas de bouton « Écouter ». Avec `--pdf`, le carnet s'imprime aussi en anglais (`carnet.en.pdf`). Le journal de l'agent, ses doutes et ses conseils suivent des phrases types, traduites sans le modèle : seules passent par Ministral les phrases qu'il a écrites lui-même, une cinquantaine par carnet. Compte 20 à 40 s de plus avec la carte graphique (de 22 à 36 s sur les quatre carnets de démonstration), une dizaine sans elle (sur le processeur, 47 s pour une mini-balade de quatre espèces). La fiche de sortie préparée avant la balade et la page des deux saisons restent en français ; la partie « Attendu, vu » du carnet est traduite.

## Résultats sur trois vraies balades

### Forêt de Fontainebleau

La première démo rejoue une vraie balade : le 18 mai 2023 en forêt de Fontainebleau, un naturaliste d'iNaturalist a photographié et localisé ce qu'il croisait. On a pris 12 de ses photos (licence CC-BY, position et heure remises dans l'EXIF) et 6 enregistrements d'oiseaux faits dans la même forêt par d'autres naturalistes. L'agent ne voit jamais les noms d'espèces : ils servent seulement à le noter après coup (`tools/score_demo.py`).

| Fichier | Identification des naturalistes (iNaturalist) | Identification de l'agent | Certitude affichée | Meilleure piste |
|---|---|---|---|---|
| IMG_20230518_102414.jpg | Sceau-de-Salomon odorant (*Polygonatum odoratum*) | Sceau-de-Salomon odorant (*Polygonatum odoratum*) | probable | ✓ espèce |
| IMG_20230518_111051.jpg | Hanneton (*Melolontha*) | Hanneton forestier (*Melolontha hippocastani*) | sûr | ✓ genre |
| IMG_20230518_122126.jpg | Ancolie commune (*Aquilegia vulgaris*) | Ancolie (*Aquilegia*), genre, piste *Aquilegia vulgaris* | sûr | ✓ espèce |
| IMG_20230518_122956.jpg | Aurore (*Anthocharis cardamines*) | Aurore (*Anthocharis cardamines*) | sûr | ✓ espèce |
| IMG_20230518_125234.jpg | Géranium sanguin (*Geranium sanguineum*) | Géranium sanguin (*Geranium sanguineum*) | probable | ✓ espèce |
| IMG_20230518_135201.jpg | Violette des chiens (*Viola canina*) | Violette (*Viola*), genre, piste *Viola canina* | sûr | ✓ espèce |
| IMG_20230518_144057.jpg | Branchipe stagnal (*Tanymastix stagnalis*) | Animal (*Animalia*), règne, piste *Branchipus schaefferi* | sûr | ✗ |
| IMG_20230518_145228.jpg | Chèvrefeuille des bois (*Lonicera periclymenum*) | Chèvrefeuille (*Lonicera*), genre, piste *Lonicera periclymenum* | sûr | ✓ espèce |
| IMG_20230518_145936.jpg | Alisier de Fontainebleau (*Karpatiosorbus latifolia*) | Plante (*Rosaceae*), famille, piste *Hedlundia mougeotii* | sûr | ✗ |
| IMG_20230518_163036.jpg | genévrier commun (*Juniperus communis*) | Insecte (*Cecidomyiidae*), famille, piste *Oligotrophus juniperinus* | à confirmer | ✗ |
| IMG_20230518_170255.jpg | Hespérie de l’Ormière (*Pyrgus malvae*) | Hespérie de l’Ormière (*Pyrgus malvae*) | sûr | ✓ espèce |
| IMG_20230518_174554.jpg | Muscari à toupet (*Muscari comosum*) | Muscari à toupet (*Muscari comosum*) | sûr | ✓ espèce |
| REC_20230518_103112.mp3 | Fauvette à tête noire (*Sylvia atricapilla*) | Fauvette à tête noire (*Sylvia atricapilla*) | sûr | ✓ espèce |
| REC_20230518_110540.mp3 | Pouillot de Bonelli (*Phylloscopus bonelli*) | Pouillot de Bonelli (*Phylloscopus bonelli*) | probable | ✓ espèce |
| REC_20230518_121405.mp3 | Alouette lulu (*Lullula arborea*) | Alouette lulu (*Lullula arborea*) | à confirmer | ✓ espèce |
| REC_20230518_134430.mp3 | Pic noir (*Dryocopus martius*) | Pic noir (*Dryocopus martius*) | sûr | ✓ espèce |
| REC_20230518_150650.mp3 | Loriot d'Europe (*Oriolus oriolus*) | Pic épeiche (*Dendrocopos major*), Loriot d'Europe (*Oriolus oriolus*) | sûr, sûr | ✓ espèce |
| REC_20230518_164120.mp3 | Rossignol philomèle (*Luscinia megarhynchos*) | Rossignol philomèle (*Luscinia megarhynchos*) | sûr | ✓ espèce |

Photos : 9/12 justes (8 à l'espèce, 1 au genre, seul niveau connu pour le hanneton), en comptant la meilleure piste.
Ce que le carnet affirme : 6 espèces justes et aucune fausse, 3 genres justes, 3 arrêts à la famille ou au règne.
Sons : 6/6 justes à l'espèce.
Espèces entendues en plus, non vérifiables : Pic épeiche (*Dendrocopos major*)

Ce tableau compte la meilleure piste de l'agent. Depuis qu'il n'affirme que ce qu'il mesure, les trois photos ratées ne donnent plus d'espèce fausse : l'alisier de Fontainebleau (un hybride rare) s'arrête à la famille des Rosacées, avec l'alisier de Mougeot comme piste ; le branchipe s'arrête au règne animal (BioCLIP hésite même sur la classe) ; sur la photo du genévrier, prise de loin, BioCLIP voit la cécidomyie qui fait des galles sur les genévriers : l'agent n'affirme que sa famille, « à confirmer », et la planche dit qu'un deuxième avis y voit plutôt une plante. La contrepartie : l'ancolie, la violette et le chèvrefeuille, justes mais sous les 70 %, s'arrêtent au genre, avec leur espèce en piste (la certitude affichée est celle du rang affirmé : « sûr » du genre). Le pouillot de Bonelli, raté avant, est trouvé : la carte de répartition de BirdNET l'écartait, l'agent le garde parce qu'il est bien observé dans la région en mai. Le pic épeiche « en plus » a été détecté à 95 % au début de l'enregistrement du loriot ; personne ne l'a vérifié à l'oreille.

### Camargue

La deuxième démo change tout : saison, milieu, et surtout des oiseaux photographiés. Le 24 mai 2026, un autre naturaliste d'iNaturalist a longé la digue entre le pertuis de la Comtesse et le phare de la Gacholle ; on a pris 14 de ses photos (CC BY), et 6 enregistrements faits en Camargue (dont le butor étoilé enregistré le même jour par le même promeneur). Carnet complet : [camargue-8b.html](exemple/pc-rtx5080/camargue-8b.html), tableau détaillé : [camargue-8b-score.md](exemple/pc-rtx5080/camargue-8b-score.md).

| | Justes à l'espèce | Ce qui rate |
|---|---|---|
| Photos | **14/14** | rien : la fauvette à lunettes est trouvée malgré son ancien nom (*Sylvia* pour BioCLIP, *Curruca* pour la liste de France) ; la centaurée rude est la meilleure piste, mais à 38 % le carnet n'affirme que « plante », « à confirmer » |
| Chants | **5/6** | le butor étoilé (un grondement très grave) : BirdNET entend à la place une bergeronnette printanière, peut-être vraiment présente. La mouette mélanocéphale, écartée avant par la carte de répartition de BirdNET, est trouvée |

La fauvette mélanocéphale, photographiée et entendue, n'a qu'une planche : photo, sonogramme et deux scores. BirdNET entend aussi trois espèces de plus, qu'on ne peut pas vérifier (bergeronnette printanière, rossignol philomèle, fauvette des jardins).

### Massif du Néouvielle (Pyrénées)

La troisième démo monte à 2 000 m. Le 29 juillet 2026, un naturaliste d'iNaturalist a marché du lac de Cap-de-Long au lac d'Orédon, dans le massif du Néouvielle (Hautes-Pyrénées) ; on a pris 14 de ses photos (CC BY) : fleurs de montagne, papillons, un criquet, un lézard, trois oiseaux. Les 6 enregistrements ont été faits dans les Pyrénées par d'autres naturalistes (Hautes-Pyrénées, Ariège, Aude, Canigó). Carnet complet : [pyrenees-8b.html](exemple/pc-rtx5080/pyrenees-8b.html), tableau détaillé : [pyrenees-8b-score.md](exemple/pc-rtx5080/pyrenees-8b-score.md).

| | Justes à l'espèce | Ce qui rate |
|---|---|---|
| Photos | **12/14** | le panicaut de Bourgat, un chardon bleu des Pyrénées : BioCLIP y voit une galle d'acarien (*Aceria*), le deuxième avis une plante, et le carnet n'affirme que « animal », « à confirmer » ; le grand nacré s'arrête à la famille des Nymphalidés, avec une mélitée pour piste. L'œdipode à ailes rouges reste la meilleure piste, mais un recadrage fait basculer BioCLIP : le carnet s'arrête à la famille des criquets |
| Chants | **6/6** | rien : troglodyte, accenteur mouchet, chocard à bec jaune, rougequeue noir, mésange noire et bec-croisé des sapins sont trouvés ; la mésange et le bec-croisé, entendus faiblement, restent « à confirmer » |

La pédiculaire des Pyrénées, une plante qu'on ne trouve que dans ces montagnes, est trouvée : l'agent écarte sa voisine, la pédiculaire arquée, parce qu'elle n'est jamais observée dans la région. L'accenteur mouchet et le rougequeue noir, photographiés et entendus, n'ont chacun qu'une planche. BirdNET entend aussi un pinson des arbres, qu'on ne peut pas vérifier.

### Sur 200 photos et 60 chants jamais vus

Trois balades, c'est trop peu pour savoir si un réglage aide vraiment ou s'il tombe juste par hasard. Les choix de l'agent sont donc mesurés sur un témoin : 200 photos (70 plantes, 50 insectes, 30 oiseaux, des champignons, araignées, reptiles, amphibiens, mollusques, mammifères et poissons) et 60 enregistrements d'oiseaux, tirés au hasard parmi les observations validées par les naturalistes d'iNaturalist, faites en France en 2026. Aucun modèle ne les a vues : elles sont plus récentes que l'entraînement de BioCLIP 2, et l'année 2026 est exclue des fréquences par lieu et par mois. La liste est dans [`tools/eval_2026.json`](tools/eval_2026.json) ; `python tools/eval_2026.py run` télécharge les médias dans le cache et refait la mesure, `--code` la refait sur une autre version du projet.

| | Avant | Après |
|---|---|---|
| Photos justes à l'espèce (meilleure piste) | 144/200 (72 %) | **164/200 (82 %)**, puis **168/200** (voir [l'enquête](#quand-lagent-doute-il-enquête)) |
| Photos justes au moins au genre | 163/200 | **176/200** |
| Photos « sûr » justes | 98/102 | **94/95** |
| Chants où la bonne espèce est trouvée | 16/60 (les 38 autres faisaient planter l'écoute) ; 44/60 une fois cette panne corrigée | **52/60** |
| Autres espèces annoncées sur ces 60 chants, panne corrigée | 29 | 28 |

Ce qui a changé :

- **Les enregistrements de téléphone sont lus.** BirdNET a besoin de son 48 kHz : un wav à 44,1 kHz ou un m4a arrêtait l'écoute, faute d'un module de rééchantillonnage. ffmpeg convertit désormais chaque fichier avant l'écoute.
- **BioCLIP regarde aussi le centre de la photo** et fait la moyenne des deux avis : +5 points sur les photos à lui seul.
- **La meilleure piste est toujours l'espèce de France la plus probable** : une huppe reste *Upupa epops*, la seule huppe de France. Le carnet ne l'affirme que si elle atteint 70 % ; sinon il s'arrête au genre ou plus haut, la piste écrite sur la planche ([l'enquête](#quand-lagent-doute-il-enquête)).
- **La carte de répartition de BirdNET ne décide plus seule.** Elle écartait des oiseaux rares mais bien présents : le pouillot de Bonelli à Fontainebleau, la mouette mélanocéphale en Camargue, le hibou moyen-duc, l'œdicnème criard du témoin. Un oiseau qu'elle n'attend pas est maintenant gardé s'il représente au moins une observation sur 100 000 autour du lieu, à cette saison ; les égarés (pouillot verdâtre, gobemouche nain) restent écartés.
- **Les anciens noms d'oiseaux sont reconnus** : BirdNET et BioCLIP disent encore *Corvus monedula*, *Troglodytes troglodytes*, *Charadrius dubius*, *Sylvia conspicillata*, quand la liste de France dit *Coloeus*, *Nannus*, *Thinornis*, *Curruca*.
- **Le lieu et la saison pèsent sur le choix des photos** : chaque espèce est pondérée par sa part des observations iNaturalist (jusqu'à fin 2025) autour du lieu de la balade (une zone d'environ 300 km) et par sa fréquence ce mois-là et les deux voisins, au lieu de sa seule fréquence en France. Le poids reste léger : il départage les cas serrés (deux papillons presque jumeaux, l'un du Nord, l'autre du Sud) sans contredire ce que montre la photo.
- **La relecture par Ministral 3 8B ne remplace plus l'avis de BioCLIP** : mesurée sur le même témoin, elle ne corrigeait rien. Elle est devenue un outil de l'enquête : un désaccord laisse l'identification « à confirmer ».

Les données hors-ligne se refont avec `tools/build_frequences.py` (une heure et demie de requêtes à iNaturalist) et `tools/build_synonymes.py` ; `tests/test_especes.py` vérifie qu'elles tiennent debout.

## L'appli : glisse ta balade, regarde l'agent travailler

Double-clic sur **`lancer-appli.bat`** (même installation que la démo, ci-dessous) : l'appli s'ouvre dans ton navigateur. Tu y glisses le dossier de ta balade, ou tu choisis une des trois balades d'exemple, et tu vois l'agent travailler en direct :

- **son journal s'écrit étape par étape** dans la marge, avec l'outil employé et le temps passé, et la dernière ligne de ce qu'il est en train de faire ;
- **son enquête s'écrit sur la photo ou le chant qu'il examine** : chaque outil que Ministral choisit, son résultat, les refus des garde-fous, puis le verdict en tampon et la raison ; en haut de la table, un tableau de bord compte les doutes examinés, les vérifications choisies, les refus et les questions ;
- **tes photos sont posées sur la table, puis chacune se change en aquarelle** dès qu'elle est peinte, avec son étiquette d'herbier (numéro, nom, nom latin, heure, certitude) ; les oiseaux seulement entendus arrivent avec leur portrait et leur sonogramme, qu'on clique pour écouter ;
- **quand il doute, il te montre la photo en grand**, ou te fait écouter le bon passage de l'enregistrement, avec ses candidats : tu cliques, tu tapes un autre nom (français ou latin, sans accents, « branchipe stag » suffit, les noms se proposent pendant la frappe), ou « je ne sais pas » ; « finis sans moi » le laisse aller au bout ;
- **le carnet s'affiche à la fin dans l'appli**, avec le PDF à imprimer, ta collection, le dossier du carnet, **« Envoyer à un ami »** et **« Partager avec la science »** à un clic ; quelques minutes plus tard, la page se recharge avec sa lecture à voix haute, et la voix te lit aussitôt le bilan de la balade et ses trois moments forts.

![L'appli pendant la peinture : le journal de l'agent à gauche, les photos de la Camargue qui deviennent des aquarelles une à une](exemple/captures/appli-peinture.jpg)

En vidéo : [l'appli pendant une vraie balade](https://swinn37.github.io/AACC_Carnet-de-terrain/#appli) (72 s, [fichier](exemple/video/carnet-de-terrain-appli.mp4)). On glisse le dossier de la Camargue, l'agent travaille trois minutes sur la RTX 5080 (en accéléré à l'écran), chaque vérification que choisit Ministral s'inscrit sur la photo examinée, il demande si le chant de 14 h 14 est bien celui du coucou gris (BirdNET n'en est sûr qu'à 31 %), on répond, et le carnet arrive dans l'appli.

C'est un petit serveur sur ton ordinateur (`python -m carnet.appli`, adresse `http://127.0.0.1:8765/`), écrit avec la seule bibliothèque standard de Python : il n'accepte que les requêtes de sa propre page, et les fichiers glissés sont recopiés dans `sortie/_envois/`, sur ta machine. Recharger la page en cours de route rejoue tout depuis le début ; une seule balade à la fois, car la carte graphique est partagée entre les modèles. Mêmes options que la ligne de commande pour `--llm`, `--peinture`, `--cache`, `--sans-voix` et `--anglais` (la case « Aussi en anglais » cochée pour toutes les balades).

## Le téléphone, compagnon de balade

Pour suivre une balade comme il faut, le téléphone fait mieux que l'appareil photo seul : **son appli enregistre la trace GPS**, garde chaque photo, vidéo et son **avec l'heure et la position du moment**, et marche **sans réseau**. De retour à la maison, elle **envoie tout au PC par le Wi-Fi**, et l'agent se met au travail tout seul.

![L'appli du téléphone : l'écoute d'un chant, la balade en cours avec son chemin dessiné, puis la balade envoyée au PC](exemple/captures/telephone.jpg)

- **Relier le téléphone, une fois pour toutes** : dans l'appli du PC, « Recevoir du téléphone » affiche un QR code. Scanné avec l'appareil photo du téléphone, il ouvre l'appli (une page web installable, dans `telephone/`, publiée avec ce dépôt), déjà reliée à ce PC. Installe-la sur l'écran d'accueil : elle se rouvre ensuite sans réseau.
- **En balade** : « Commencer la balade », puis trois boutons. *Photo* et *Vidéo* ouvrent l'appareil photo du téléphone ; *Écouter* enregistre le micro tel quel, sans réduction de bruit, aussi longtemps qu'on veut, rangé par tranches de cinq minutes. Le chemin se dessine à l'écran. Les photos prises avec l'appareil photo habituel s'ajoutent après coup (« Ajouter de la galerie ») : la trace leur donne leur place.
- **Au retour** : sur le même Wi-Fi, l'appli du PC ouverte sur « Recevoir du téléphone », touche « Envoyer au PC ». Le PC range la balade comme un dossier ordinaire : position et heure dans l'EXIF des photos, sons horodatés, trace dans `trace.gpx`, et pour chaque vidéo, son son (un oiseau chante peut-être derrière) et une image du milieu. Puis l'agent part, et **la carte suit la trace GPS** au lieu de reconstituer l'itinéraire : seuls ses trous sont refaits par les sentiers.
- **Sans Wi-Fi commun, ou sur iPhone** : « Copie .zip » fait une archive de la balade, à glisser telle quelle dans l'appli du PC.

Rien ne passe par internet : le téléphone parle directement au PC, sur le réseau de la maison. Le PC n'ouvre ce petit serveur (`carnet/telephone.py`, port 8766, `--port-telephone` pour un autre) que sur demande, n'accepte que le téléphone qui a scanné sa clé, et ne garde que des photos, des sons, des vidéos et la fiche de la balade.

Ce qu'il faut savoir avant de partir :
- une appli web ne suit le GPS qu'**écran allumé** : l'appli garde l'écran allumé pendant la balade (on peut l'éteindre, la trace s'interrompt et ses trous sont refaits par les sentiers) ; prévois la batterie ;
- l'envoi direct au PC demande **Chrome à jour sur Android** (accès au réseau local, Chrome 142 et plus), car la page est en https, obligatoire pour le GPS et le micro, et le PC en http sur le réseau de la maison ; ailleurs, la copie .zip ;
- la première fois, **Windows demande d'autoriser Python** sur le réseau privé, et **Chrome d'autoriser l'accès aux appareils du réseau local** : réponds oui aux deux.

## Lancer la démo

Sous Windows, avec [Ollama](https://ollama.com) installé : double-clic sur **`lancer-demo.bat`**. Il télécharge Ministral 3 8B dans Ollama, crée un environnement Python 3.11 (avec [uv](https://docs.astral.sh/uv/) si Python 3.11 manque), installe PyTorch pour la carte NVIDIA s'il y en a une, puis fabrique le carnet de Fontainebleau (page HTML et PDF à imprimer) et l'ouvre, sans rien te demander (ses doutes restent marqués dans le carnet ; pour qu'il te pose ses questions, lance-le à la main, voir plus bas). Testé sur un Windows 11 où seul Python 3.13 était installé : environ 4 minutes d'installation (dont 2,75 Go pour PyTorch), puis le premier carnet.

À la main (Windows, macOS ou Linux, Python 3.11) :

```
git clone --depth 1 https://github.com/swinn37/AACC_Carnet-de-terrain && cd AACC_Carnet-de-terrain   (--depth 1 : sans l'historique, environ 110 Mo au lieu de 310)
python -m venv .venv && .venv\Scripts\activate      (ou source .venv/bin/activate)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128   (carte NVIDIA seulement)
pip install -r requirements.txt
ollama pull ministral-3:8b
python -m carnet demo/balade-fontainebleau --sortie sortie --lieu "Forêt de Fontainebleau"
python -m carnet demo/balade-camargue --sortie sortie-camargue --lieu "Camargue"
```

Ollama doit tourner pendant ce temps (sous Windows et macOS, son appli le lance au démarrage ; sous Linux, `ollama serve`). S'il ne répond pas, ou si le modèle n'est pas encore téléchargé, le carnet s'arrête dès le lancement et dit quoi faire. Pour essayer sans Ollama : `--llm none`, un carnet sans l'enquête ni l'écriture de Ministral (règle fixe, phrases types). Pour le PDF, il faut Edge, Chrome ou Chromium sur la machine.

Ta propre balade : mets tes photos et tes enregistrements dans un dossier, puis `python -m carnet mon-dossier --sortie sortie` ; quand l'agent doute, il te pose ses questions dans la console. Options utiles : `--sans-questions` pour qu'il aille au bout sans rien demander, `--llm ollama:ministral-3:14b` pour écrire avec le 14B, `--llm gguf:modele.gguf` pour lire un fichier GGUF sans Ollama, `--vision none` pour enquêter sans deuxième avis visuel, `--llm none` pour sauter l'enquête et l'écriture (règle fixe, phrases types), `--peinture opencv` pour peindre avec le filtre classique (c'est automatique sans carte NVIDIA, ou si elle a moins de 10 Go libres), `--hors-ligne` pour n'utiliser que le cache, `--pdf` pour l'imprimer aussi en PDF A4 (`sortie/carnet.pdf`, mis en page par Edge ou Chrome, déjà sur l'ordinateur, sans connexion), `--url-sons <adresse>` pour ajouter dans ce PDF un QR code par chant si tes enregistrements sont en ligne à cette adresse, `--sans-voix` pour ne pas lire le carnet à voix haute (quelques minutes de moins), `--partager` pour écrire en plus la copie à envoyer à un ami, `--sciences` pour préparer les observations sûres pour iNaturalist, Faune-France et le GBIF (voir plus haut), `--anglais` pour ajouter la version anglaise du carnet, dans le même fichier (voir plus haut).

Au premier lancement, les modèles se téléchargent (BioCLIP 2 : 1,7 Go ; Ministral 3 8B : 6 Go ; FLUX.2 [klein] 4B : 7,8 Go, seulement avec une carte NVIDIA ; Pocket TTS : 0,8 Go ; Whisper : 1,5 Go avec une carte NVIDIA, 0,5 Go sinon ; BirdNET est inclus), ainsi que les tuiles de carte, fiches et portraits de la région. Ensuite tout marche sans connexion.

## Questions fréquentes

Ce qu'on se demande avant d'essayer : ce qui reste sur ta machine, le matériel qu'il faut, le temps que ça prend.

### Confidentialité

**Mes photos et mes sons partent-ils sur internet ?** Non. Les photos, les enregistrements, la trace GPS et les heures de ta balade ne quittent pas ta machine : l'écoute, la reconnaissance, l'enquête, la peinture, l'écriture et la voix tournent sur ton PC, et Ministral passe par Ollama, sur l'ordinateur lui-même (`127.0.0.1`). Il n'y a ni compte à créer ni clé d'API, et le carnet n'envoie aucune statistique d'usage.

**Alors, qu'est-ce qui passe par le réseau ?** Des téléchargements, seulement quand ils manquent au cache :

| Quand | Vers | Ce que la requête laisse savoir |
|---|---|---|
| Premier lancement | Hugging Face, Ollama | rien de ta balade : ce sont les modèles |
| Balade dans une région nouvelle | OpenFreeMap (tuiles de carte) | les carrés de carte qui couvrent la balade, d'environ 2 km de côté : la région, pas l'itinéraire ni l'heure |
| Espèce nouvelle dans le carnet | Wikipédia, iNaturalist | son nom latin, pour sa fiche et son [« Le savais-tu ? »](#le-savais-tu--une-anecdote-vérifiée-par-espèce) (l'article Wikipédia) et, si elle n'a pas été photographiée, pour son portrait sous licence libre |
| Fiche de sortie, avant la balade (facultative) | OpenStreetMap (Nominatim), iNaturalist | le nom du lieu où tu vas, puis sa position, pour savoir ce qu'on y observe |
| Appli du téléphone (facultative) | GitHub Pages | la page de l'appli, une fois ; elle marche ensuite sans réseau |

Avec `--hors-ligne`, le carnet ne fait plus aucune requête et se contente du cache. Le téléphone envoie la balade au PC directement, par le Wi-Fi de la maison, jamais par internet ; l'adresse du PC et sa clé voyagent dans le QR code, après le `#`, que le navigateur n'envoie à aucun serveur. L'export vers les sciences participatives n'envoie rien : il prépare des fichiers, et c'est toi qui choisis où les déposer ; pour une espèce protégée ou rare, il arrondit la position au dixième de degré dans l'archive Darwin Core et te dit de masquer la position sur iNaturalist. Les listes officielles des espèces protégées (INPN, 366 Ko) sont dans le dépôt : l'alerte ne fait aucune requête.

**Où sont gardées mes données, et comment tout effacer ?**

- le carnet, son PDF et ses fichiers : dans le dossier choisi avec `--sortie` ; dans l'appli, dans `sortie/`, où les dossiers que tu glisses sont recopiés (`sortie/_envois/`) ;
- ce que l'agent retient : tes réponses à ses questions (`memoire.json`), ta collection (une vignette par espèce et par balade, et un extrait de chaque chant entendu, environ 100 Ko par oiseau), tes fiches de sortie, et le cache des cartes, fiches et portraits, dans `~/.cache/carnet-de-terrain/` (`--cache` en choisit un autre) ;
- les modèles, dans les caches de Hugging Face et d'Ollama ;
- sur le téléphone, les balades restent dans l'appli jusqu'à ce que tu les effaces (bouton sous chaque balade).

Effacer ces dossiers efface tout.

**L'appli est-elle visible depuis le réseau ?** Non. L'appli du PC n'écoute que sur `127.0.0.1` et refuse toute requête venue d'un autre site. Le petit serveur qui reçoit le téléphone ne s'ouvre que si tu cliques « Recevoir du téléphone », sur le réseau de la maison, et n'accepte que le téléphone qui a scanné sa clé.

**Si j'envoie un carnet, qu'est-ce que je partage ?** Ce qu'il montre : les aquarelles (des images refaites, sans les données EXIF de tes photos), les extraits de chants, la carte de ton itinéraire, la date, les heures et les lieux-dits. Il dit donc où et quand tu as marché : choisis à qui tu l'envoies. La copie préparée par « Envoyer à un ami » (`python -m carnet.partage`) retire en plus le lien vers ta collection et, pour une [espèce protégée ou rare](#les-espèces-à-protéger), tout ce qui la situe : l'heure et le lieu-dit de sa planche (« lieu gardé secret »), son repère sur la carte et les passages du récit, du journal et du bilan qui la nomment. L'itinéraire, lui, reste visible.

### Matériel requis

**Faut-il une carte graphique ?** Non : tout marche sur le processeur seul. Les aquarelles passent alors au filtre classique (OpenCV) et Whisper à un modèle plus petit. Prévois plutôt 32 Go de RAM dans ce cas : à 16 Go, Ollama a manqué de mémoire une fois pendant l'écriture (le carnet est allé au bout avec des phrases types).

**À quoi sert la carte graphique ?** Une carte NVIDIA fait tourner BioCLIP 2, Whisper et Ministral bien plus vite, et elle seule permet les aquarelles peintes par FLUX.2 [klein] 4B, qui demande 10 Go de mémoire vidéo libres ; avec moins, l'agent prend le filtre classique tout seul. Le PC de test : RTX 5080 (16 Go), Ryzen 7 9800X3D, 64 Go de RAM, Windows 11. Avec une autre carte graphique ou un Mac, BioCLIP, FLUX et Whisper restent sur le processeur (le carnet ne les accélère qu'avec CUDA) ; Ministral, lui, tourne là où Ollama sait le faire tourner. Ces configurations n'ont pas été mesurées.

**Quel système ?** Sous Windows, `lancer-demo.bat` installe tout ; il ne faut qu'[Ollama](https://ollama.com), et Python 3.11 est téléchargé s'il manque (testé sur un Windows 11 où seul Python 3.13 était installé). Sous Linux et macOS, l'installation se fait à la main, avec Python 3.10 à 3.12. Des carnets complets ont été faits sous Windows 11 et sous Linux, et les tests automatiques tournent sous les deux à chaque modification ; macOS n'a pas encore été essayé.

**Combien de place sur le disque ?** Les modèles font 17,8 Go avec une carte NVIDIA, 9 Go sans (détail juste au-dessus). S'y ajoutent l'environnement Python, dont PyTorch (2,75 Go à télécharger pour une carte NVIDIA), et le dépôt (110 Mo avec `--depth 1`). Prévois donc environ 25 Go libres avec une carte NVIDIA, 15 sans.

**Faut-il une connexion ?** Au premier lancement, pour les modèles, puis une fois par région nouvelle (carte, fiches, portraits). Ensuite, plus du tout.

**Quel téléphone ?** N'importe lequel, du moment que ses photos portent leur position (localisation activée dans l'appareil photo) : tu copies le dossier sur le PC, ou tu le glisses dans l'appli. [L'appli du téléphone](#le-téléphone-compagnon-de-balade) ajoute la trace GPS et des sons et vidéos à l'heure et à la position du moment ; l'envoi direct par le Wi-Fi demande Chrome à jour sur Android, et sur iPhone on passe par la copie .zip.

### Temps de traitement

**Combien de temps pour un carnet ?** Pour une balade de 12 à 14 photos et 6 enregistrements, modèles déjà téléchargés :

| | Avec une RTX 5080 | Processeur seul (4 cœurs, 16 Go de RAM) |
|---|---|---|
| Le carnet, sans la voix | **2 min 49 s à 2 min 56 s** | **12 à 13 min** |
| La lecture à voix haute, en plus | 2 min 17 s à 3 min 16 s | 11 min |
| La version anglaise (`--anglais`), en plus | 22 à 29 s | pas mesuré sur une vraie balade (47 s pour une mini-balade de quatre espèces) |
| Le [bilan de la balade](#le-bilan-de-la-balade-lu-à-voix-haute), en plus | pas encore mesuré | 54 s pour le choix des trois moments forts par Ministral, 1 min 47 s pour sa voix (32 s d'écoute) |
| « Le savais-tu ? », en plus | pas encore mesuré | 12 s par espèce environ, soit 3 min pour les 16 espèces de Fontainebleau |
| La fiche de sortie, avant la balade | pas mesuré | 2 à 3 min |

Le détail, étape par étape : [Temps mesurés sur un vrai PC](#temps-mesurés-sur-un-vrai-pc). Sur le processeur seul, les mesures ont été faites sur la balade de Fontainebleau (celles du bilan, sur celle de Camargue). Le bilan et « Le savais-tu ? » sont arrivés après la mesure du carnet : ils s'ajoutent à son temps.

**Et la première fois ?** Compte en plus l'installation (environ 4 minutes avec `lancer-demo.bat` sur le PC de test) et le téléchargement des modèles (17,8 Go avec une carte NVIDIA, 9 Go sans) : à 100 Mbit/s, environ 25 minutes avec une carte NVIDIA. Puis, une fois par région, les tuiles de carte, les fiches et les portraits.

**Qu'est-ce qui prend le plus de temps ?** Avec la carte graphique, la peinture (FLUX.2 [klein] peint une planche en 4 s environ, puis BioCLIP la relit) et la voix, qui tourne sur le processeur pendant que Whisper réécoute chaque phrase. Sans carte graphique, c'est Ministral : environ 6 minutes d'enquête, 5 d'écriture et 3 pour vérifier les « Le savais-tu ? », à 4 jetons par seconde.

**Comment aller plus vite ?** `--sans-voix` saute la lecture à voix haute. `--peinture opencv` remplace FLUX par le filtre classique : avec les deux, le carnet sort en un peu plus d'une minute sur la RTX 5080. Sur le processeur seul, `--llm none` saute l'enquête, l'écriture et la relecture des anecdotes par Ministral (règle fixe, phrases types). `--sans-questions` laisse l'agent aller au bout sans attendre tes réponses.

**Le temps grandit-il avec la balade ?** Surtout avec le nombre de photos, puisque chacune devient une aquarelle, et avec le nombre de doutes : l'enquête a pris 13 s pour 5 doutes à Fontainebleau, 21 s pour 10 dans le Néouvielle. La carte se dessine en moins d'une seconde.

## Pourquoi en local

Tes photos de balade disent où tu vas et quand, souvent près de chez toi. Ici, aucune photo et aucun son ne quittent la machine. Et ça marche au fond des bois, sans réseau, une fois le cache de la région rempli.

## Temps mesurés sur un vrai PC

PC de test : Windows 11, **NVIDIA RTX 5080** (16 Go), Ryzen 7 9800X3D, 64 Go de RAM, Ollama 0.40, Ministral 3 8B en Q4. Les modèles étaient déchargés avant chaque carnet (leur chargement est compté), aucun texte n'était en cache ; seules la carte, les fiches et les portraits de la région étaient déjà téléchargés. La carte graphique était libre ; d'autres programmes restaient ouverts sur le PC. Détail complet : [`exemple/pc-rtx5080/machine.txt`](exemple/pc-rtx5080/machine.txt) et les journaux `.log`.

| Étape | Fontainebleau (12 photos, 6 sons) | Camargue (14 photos, 6 sons) | Néouvielle (14 photos, 6 sons) |
|---|---|---|---|
| Écoute (BirdNET, processeur) | 28,2 s | 17,6 s | 17,2 s |
| Photos (BioCLIP 2 sur la RTX 5080, chargement compris) | 25,8 s | 24,1 s | 24,2 s |
| Enquête sur les doutes (Ministral 3 8B, appels d'outils, chargement compris) | 12,8 s (3 photos, 2 chants, 19 outils) | 15,3 s (4 photos, 2 chants, 25 outils) | 21,3 s (7 photos, 3 chants, 38 outils) |
| Carte | 0,6 s | 0,1 s | 0,2 s |
| Aquarelles (FLUX.2 [klein] 4B, chargement et relecture par BioCLIP compris), portraits, sonogrammes | 95,9 s | 98,6 s | 97,5 s |
| Écriture (Ministral 3 8B, 144, 144 et 146 jetons/s) | 10,7 s | 11,1 s | 10,0 s |
| **Carnet complet, sans la voix** | **176 s** | **169 s** | **172 s** |
| Version anglaise (`--anglais` : Ministral 3 8B traduit, chaque chiffre vérifié) | 22 s (64 textes) | 26 s (80 textes) | 29 s (109 textes) |
| Lecture à voix haute (Pocket TTS sur le processeur, chaque phrase réécoutée par Whisper sur la carte) | 196 s (6 min d'écoute, 6 phrases relues) | 187 s (6 min d'écoute, 10 phrases relues) | 137 s (6 min d'écoute, 2 phrases relues) |
| **Total, anglais et voix compris** | **393 s** | **381 s** | **338 s** |

Deux étapes pèsent le plus. La lecture à voix haute tourne sur le processeur, en parallèle sur quatre cœurs : Pocket TTS dit 6 minutes de texte, Whisper réécoute chaque phrase, et l'agent fait relire celles où un nom est mal entendu. La peinture vient ensuite : FLUX.2 [klein] 4B peint une planche en 4 s environ, et chaque aquarelle est relue par BioCLIP (repeinte si l'espèce n'y est plus reconnaissable). Avec `--sans-voix`, le carnet est prêt en deux minutes et demie à trois minutes ; avec en plus le filtre classique (`--peinture opencv`), la peinture prend une vingtaine de secondes et le carnet un peu plus d'une minute.

Sur la carte graphique, l'écriture n'est plus le goulot : ce sont la voix, la peinture, la reconnaissance des photos et l'écoute. Pour comparer, sans carte graphique (installé depuis zéro en suivant ce README, sur un conteneur Linux à 4 cœurs et 16 Go de RAM, Ministral 3 8B à 4 jetons/s) : 12 à 13 minutes pour le carnet de Fontainebleau, dont 6 pour l'enquête de Ministral et 5 environ pour l'écriture, puis 11 minutes pour la lecture à voix haute (`--sans-voix` pour s'en passer). Ollama y a manqué de mémoire une fois pendant l'écriture (le carnet est allé au bout avec des phrases types) : sans carte graphique, 32 Go de RAM sont plus confortables. Le 14B tient aussi dans les 16 Go de la RTX 5080 ; ses carnets ont été faits pendant que d'autres programmes utilisaient la carte, leurs temps ne sont donc pas représentatifs (journaux dans le même dossier).

## Qualité des textes : 8B ou 14B ?

Les notes des quatre carnets du 3 décembre ont été relues une à une (les carnets 8B ont été refaits le 7 décembre avec la version finale : leurs notes, réécrites par le même modèle, ont le même genre de défauts, comme une bergeronnette printanière « présence rare en Europe occidentale »). L'agent ne donne aux modèles que des faits (l'observation et la fiche Wikipédia), écrit lui-même l'heure, le lieu et les doutes, et retire toute phrase qui cite un chiffre absent des faits. Il reste des petites erreurs que ce garde-fou ne voit pas :

- **8B** : délaie davantage et glisse parfois l'heure et le lieu dans la note ; quelques glissements (« en Europe » quand la fiche dit « en France », « présence rare » pour une espèce commune) et un récit qui passe du « j'ai vu » au passif.
- **14B** : écrit plus fluidement et colle mieux à la fiche sur plusieurs notes, mais fait les trois erreurs de fait les plus graves (une sterne « bien distincte des Laridés » alors qu'elle en fait partie, une échasse « d'Australie et d'Amérique ») et suit moins bien les consignes du récit (présent au lieu du passé, météo inventée).

Le 8B reste le choix par défaut : il est plus rapide, et le 14B n'est pas plus fiable sur les faits. Une relecture des faits par une deuxième passe du modèle est la prochaine étape.

## Limites connues

- BioCLIP 2 se trompe sur les photos où le sujet est peu visible (genévrier pris de loin) ou sur les hybrides rares (alisier de Fontainebleau), et prend parfois une plante pour la galle qu'un acarien y fait (panicaut de Bourgat) ; l'agent s'arrête alors au genre, à la famille ou plus haut, et donne sa piste. Le prix de cette prudence : des espèces justes mais sous les 70 % ne sont affirmées qu'au genre (23 sur les 200 photos du témoin).
- L'enquête de Ministral reste prudente par construction : elle ne peut que s'arrêter plus haut que les mesures ou te demander, jamais affirmer davantage. Sans raison donnée par un outil, elle a tendance à vouloir remonter ; le garde-fou le lui refuse.
- BirdNET rate les sons très graves (butor étoilé) et certains chants faibles : sur le témoin, 8 enregistrements sur 60 restent sans la bonne espèce. Il annonce aussi des oiseaux en plus, souvent vraiment présents au fond de l'enregistrement, mais invérifiables.
- Les anciens noms sont reconnus pour les oiseaux (33 synonymes vérifiés sur iNaturalist, `tools/build_synonymes.py`) et pour les genres dont BioCLIP connaît les deux noms. Ailleurs, un genre renommé récemment peut encore faire retomber l'agent sur le genre.
- La vision de Ministral 3 8B donne un avis, elle ne tranche pas : sur le témoin, quand on la laissait remplacer BioCLIP, elle n'a corrigé aucune photo et en a cassé une à trois (des lichens vus comme « autre animal »). Elle invente aussi des noms d'espèces quand on lui en demande.
- Les notes peuvent contenir une petite erreur de fait (voir plus haut) : le garde-fou ne contrôle que les chiffres.
- « Le savais-tu ? » n'est jamais plus juste que l'article Wikipédia d'où il vient : la planche donne la section et le lien pour aller voir. L'agent ne vérifie que la fidélité à cette source, pas la source elle-même.
- La voix du carnet peut encore buter sur un nom rare ou latin : Whisper ne connaît pas tous les noms d'espèces, et deux prononciations proches lui échappent parfois. L'agent relit, garde la meilleure prise et note dans le journal les noms dont il n'est pas sûr.
- Les statuts des espèces à protéger sont ceux de la version 18 de la base de l'INPN (2025) : un arrêté ou une liste rouge plus récents n'y sont pas. Ils ne valent qu'en France métropolitaine (ailleurs, le carnet n'affiche rien). Les listes d'espèces sensibles du SINP précisent parfois un contexte (en période de nidification, sur un site de reproduction) : le carnet tient l'espèce pour sensible dans tous les cas. 1 615 noms de la liste de France n'ont pas été retrouvés dans TAXREF, surtout des espèces rares ou des noms très récents.
- Les fichiers pour les sciences participatives suivent ce que disent iNaturalist (nom du taxon lu dans le nom du fichier et les mots-clés de la photo), Biolovision (import de Faune-France) et le Darwin Core, mais n'ont pas encore été importés depuis un vrai compte : vérifie chaque observation avant de l'envoyer.
- La fiche de sortie annonce ce que les gens **photographient et signalent** sur iNaturalist, pas tout ce qui vit là : les oiseaux qu'on entend sans les voir y sont moins nombreux qu'en vrai, et un grand lieu (« Camargue ») est pris en son centre ; donne alors un village ou des coordonnées. Sur une longue balade en forêt, riche en espèces, peu de ce qui a été vu figurait dans les 26 annoncées (Fontainebleau, plus bas).
- Une aquarelle reste une interprétation : malgré la consigne, le recalage des couleurs et la relecture par BioCLIP, un détail fin (une tache, une nervure) peut différer de la photo, qui reste la référence. Les aquarelles IA demandent une carte NVIDIA avec 10 Go libres ; sinon, c'est le filtre classique.

## Tests automatiques

Plus de 200 tests vérifient la logique du carnet sans carte graphique, sans connexion et sans télécharger aucun modèle : BioCLIP, BirdNET et Ollama y sont remplacés par des doublures qui répondent ce qu'on leur dicte. Ils tournent à chaque modification, sur GitHub, sous Windows et sous Linux (badge en haut de cette page). Ils vérifient :

- la lecture d'une balade : heure, fuseau et position GPS dans l'EXIF des photos, heure dans le nom des enregistrements, trace GPX, position des sons entre deux photos ;
- la reconnaissance : une espèce absente de France n'est jamais proposée, le lieu et la saison départagent deux espèces jumelles, les anciens noms mènent au nom actuel, l'agent n'affirme que le genre, l'ordre... quand l'espèce n'atteint pas 70 % ; pour les chants, un oiseau rare mais plausible reste, un égaré part ;
- l'enquête, avec un faux Ministral qui appelle des outils écrits d'avance : rang plus fin que les mesures refusé, remontée sans raison refusée, nom jamais cité refusé, budget épuisé, appel illisible, repli quand le modèle ne sait pas appeler d'outils ;
- les décisions de l'agent : un dossier par enquête refait depuis le journal et relié à sa planche, raison inventée écartée, les quatre comportements en chiffres, et leur mise en page à l'écran et sur papier ;
- les questions de l'agent quand il doute, et sa mémoire d'une balade à l'autre ;
- « Le savais-tu ? », avec un faux Ministral : l'article découpé en sections et en phrases (bandeaux, renvois et classification écartés), les phrases qui ne se lisent pas seules (« Il l'émet », « Elle » après « Le pic noir ») jamais proposées, une recopie qui perd « sauf » ou ajoute un chiffre, un nom propre ou des mots refusée par le code, une recopie refusée par la relecture du modèle, la phrase de l'article citée à sa place, rien quand le modèle ne choisit rien, la règle sans modèle, l'article gardé pour la suite hors connexion, la planche à l'écran, sur papier et en anglais ;
- le bilan de la balade, avec un faux Ministral : une rencontre à confirmer refusée, une raison fausse remplacée par la vraie, « conclure » trop tôt refusé, une réponse en phrases qui ne va pas au carnet, la règle fixe sans modèle, les phrases écrites d'après les faits, le bilan lu en dernier par la voix, sa place dans la page, sur papier et en anglais ;
- la collection : premières fois, retrouvailles, balade relancée sans rien compter deux fois, ordre des dates, page « Ma collection » ;
- le même sentier à deux saisons : kilomètres en commun, sentier voisin qui n'est pas le même, endroits revus, « hors saison » ou « toujours là » d'après les observations mois par mois, récit sans chiffre inventé, tampon de couverture, mention sur la planche et copie à envoyer ;
- le garde-fou anti-invention : une phrase qui cite un chiffre absent des faits est retirée ;
- la carte, sur des tuiles fabriquées pour l'occasion : itinéraire recalé sur les sentiers, détour absurde refusé, lieu-dit le plus proche ;
- les planches et les chants : filtre aquarelle, recalage des couleurs de l'IA, sonogramme (une note de 2 kHz est dessinée à 2 kHz), extrait du chant ;
- la mise en page : page HTML autonome, version à imprimer avec ses QR codes, PDF A4 imprimé par le navigateur ;
- la lecture à voix haute, sans charger la voix : nombres et heures en toutes lettres, noms latins à la française, ce que dit la voix planche par planche (y compris quand l'agent s'arrête au genre), comparaison à l'oreille de ce que Whisper a entendu, lecteur dans la page et rien dans la version à imprimer ;
- l'agent de bout en bout, sur une mini-balade de Fontainebleau, jusqu'au carnet ; et sans Ollama, un message clair dès le lancement, pas une erreur après trois minutes de travail ;
- le partage avec les sciences participatives : seul part ce qui est sûr, le genre seul est signalé, une photo garde son EXIF et reçoit son nom en XMP sans être réencodée, le tableur et l'archive Darwin Core se relisent comme les lirait le site qui les reçoit, un vieux carnet se complète avec sa balade, la démo est signalée ;
- la version anglaise, avec un faux traducteur : noms anglais des espèces posés avant le modèle, traduction refusée si un chiffre ou un nom latin change, phrase gardée en français après deux refus, une seule page pour les deux langues sans doubler les images, PDF en anglais ;
- la copie à envoyer : lien vers la collection enlevé, troisième personne, nom du fichier, tout ce qui était dans la page y est encore, et la descente sous une taille demandée sans jamais toucher aux chants ;
- les espèces à protéger : le département d'un point (Corse, côte, frontière, mer), les niveaux d'après les textes (menacée dans la région, espèce sensible, insecte protégé, oiseau protégé comme les autres), la saison des nids, le conditionnel quand l'espèce n'est pas sûre, chaque phrase et chaque conseil en anglais, et leur position gardée secrète dans la copie à envoyer (heure, lieu-dit, repère, récit, voix) et dans l'export pour la science (Darwin Core arrondi, photos à part pour iNaturalist) ;
- la préparation de la sortie : lieu, rayon élargi, liste hors-ligne, envies, un faux Ministral qui retient une espèce absente (refusée) ou donne une raison fausse (remplacée), conseil nettoyé, liste compressée pour le téléphone, fiche retrouvée au retour et « Attendu, vu » dans le carnet ;
- l'appli locale : un dossier envoyé par la page, l'agent suivi en direct, une question posée et répondue, le carnet, le PDF et la copie à envoyer ; et ses garde-fous (aucune requête d'un autre site, aucun fichier écrit ou lu hors de ses dossiers).

```
pip install -r tests/requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cpu   (facultatif : tests de la reconnaissance des photos)
python -m pytest
```

La justesse des modèles eux-mêmes se mesure à part, sur le témoin de 200 photos et 60 chants décrit plus haut.

## Licence

Le code de ce dépôt est sous licence MIT ([`LICENSE`](LICENSE)). Les modèles téléchargés au premier lancement, les photos, les sons et les données des démos gardent leurs propres licences, listées ci-dessous.

## Crédits

Photos et sons des démos : voir [`demo/balade-fontainebleau/CREDITS.md`](demo/balade-fontainebleau/CREDITS.md) et [`demo/balade-camargue/CREDITS.md`](demo/balade-camargue/CREDITS.md) et [`demo/balade-pyrenees/CREDITS.md`](demo/balade-pyrenees/CREDITS.md) et [`demo/balade-fontainebleau-automne/CREDITS.md`](demo/balade-fontainebleau-automne/CREDITS.md). Liste des espèces de France : iNaturalist. Statuts des espèces (protections, listes rouges, espèces sensibles) : INPN, Base de connaissance Statuts v18 et TAXREF v18 (PatriNat, OFB-MNHN, Licence Ouverte 2.0) ; départements : IGN Admin Express (Licence Ouverte), via france-geojson. Carte : © contributeurs OpenStreetMap (ODbL), tuiles OpenFreeMap. Fiches : Wikipédia (CC BY-SA). Polices : Caveat et IM Fell English (SIL OFL). Modèles : BirdNET (CC BY-NC-SA 4.0), BioCLIP 2 (MIT), Ministral 3 (Apache 2.0), FLUX.2 [klein] 4B de Black Forest Labs (Apache 2.0), Whisper d'OpenAI (MIT, via faster-whisper). Voix du carnet et des vidéos : Pocket TTS de Kyutai (modèle français, CC BY 4.0), voix « Estelle » (CC0).

## Refaire les captures, les PDF et les vidéos

Les balades de démo se refont avec `python tools/fetch_demo_walk.py fontainebleau` (ou `camargue`, `pyrenees`, `fontainebleau-automne`) : photos et chants iNaturalist sous licence libre, heure et position remises dans l'EXIF, crédits et vérité dans le dossier.

Les PDF de démo viennent de `python -m carnet demo/balade-camargue --sortie sortie-camargue --lieu "Camargue" --sans-questions --pdf --anglais --url-sons https://swinn37.github.io/AACC_Carnet-de-terrain/demo/balade-camargue/sons/` (de même pour Fontainebleau et le Néouvielle, `--lieu "Massif du Néouvielle"`) : chaque PDF publié sort du même passage que le carnet HTML publié (le modèle écrit un peu différemment à chaque passage).

La collection d'exemple vient des trois démos faites dans l'ordre, Fontainebleau, Camargue puis Néouvielle, avec `--collection <dossier neuf>`, puis de `python -m carnet.collection --collection <dossier> --sortie exemple/pc-rtx5080/ma-collection.html --lien 2023-05-18=fontainebleau-8b.html --lien 2026-05-24=camargue-8b.html --lien 2026-07-29=pyrenees-8b.html` (pour que la page pointe vers les carnets publiés).

La comparaison des deux saisons se fait dans une copie de la collection prise juste après le carnet de Fontainebleau, pour ne rien changer à celle des trois balades et pour comparer au carnet publié : `python -m carnet demo/balade-fontainebleau-automne --sortie sortie-automne --lieu "Forêt de Fontainebleau" --sans-questions --pdf --collection <ce dossier>`, et enfin `python -m carnet.saisons --collection <ce dossier> --balade 2023-10-07 --avec 2023-05-18 --llm ollama:ministral-3:8b --sortie exemple/pc-rtx5080/saisons.html --lien 2023-05-18=fontainebleau-8b.html --lien 2023-10-07=fontainebleau-automne-8b.html`.

`node tools/video/captures.js <carnet.html> <dossier> [prefixe]` refait les captures (Playwright). Dans l'environnement du carnet, `python tools/video/video.py --carnet <carnet.html> --balade demo/balade-camargue --voix --partie exemple --sortie demo.mp4` monte la vidéo (`--partie presentation` pour la présentation du projet, `tout` pour les deux à la suite ; ailleurs, `uv run --with numpy --with pillow --with beautifulsoup4 --with jinja2 --with imageio-ffmpeg python tools/video/video.py ...` marche aussi) : tout vient du carnet lui-même (page, journal et temps de l'agent, extraits des chants) ; la voix off est générée en local, sur le processeur, par [Pocket TTS](https://github.com/kyutai-labs/pocket-tts), chaque phrase réécoutée par Whisper pour garder la prise la plus juste (`carnet/voix.py`, la même voix que celle qui lit le carnet).

La vidéo de l'appli se tourne pendant une vraie balade : `python -m carnet.appli --sans-navigateur --sans-voix --cache <copie du cache> --port 8770`, puis `node tools/video/appli.js http://127.0.0.1:8770/ <dossier de la balade> demo/balade-camargue/ground_truth.json sortie/_film` (Playwright filme l'écran, glisse le dossier et répond aux questions de l'agent comme la balade le dit), et `python tools/video/video_appli.py --film sortie/_film --balade demo/balade-camargue --voix --sortie exemple/video/carnet-de-terrain-appli.mp4` la monte : la souris est redessinée, l'attente accélérée (et signalée à l'écran), la voix off posée sur chaque moment, le chant en question joué là où l'agent doute.
