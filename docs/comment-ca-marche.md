# Carnet de terrain : comment ça marche

Ce document détaille ce que fait l'agent, les garde-fous qui l'encadrent et ce qui a été mesuré. Pour découvrir le projet, commence par le [README](../README.md).

**L'agent** : [étape par étape](#lagent-étape-par-étape) · [n'affirmer que ce qu'il mesure](#naffirmer-que-ce-quil-mesure) · [l'enquête de Ministral](#lenquête-de-ministral) · [les décisions de l'agent](#les-décisions-de-lagent) · [les questions et la mémoire](#les-questions-et-la-mémoire)

**Le carnet** : [aquarelles](#les-aquarelles) · [carte](#la-carte-et-la-balade-rejouée) · [voix](#la-lecture-à-voix-haute) · [bilan](#le-bilan-de-la-balade) · [espèces à protéger](#les-espèces-à-protéger) · [« Le savais-tu ? »](#une-anecdote-par-espèce) · [anglais](#le-carnet-en-anglais)

**Autour du carnet** : [collection](#ta-collection) · [saisons](#le-même-sentier-dune-saison-à-lautre) · [fiche de sortie](#la-fiche-de-sortie-avant-la-balade) · [partage](#envoyer-un-carnet-à-quelquun) · [sciences participatives](#les-sciences-participatives) · [appli](#lappli) · [téléphone](#le-téléphone)

**Les mesures** : [trois vraies balades](#résultats-sur-les-balades-de-démonstration) · [200 photos et 60 chants](#mesuré-sur-200-photos-et-60-chants-jamais-vus) · [temps](#temps-mesurés-sur-un-vrai-pc) · [tests](#ce-que-vérifient-les-tests) · [limites](#limites-en-détail)

## L'agent, étape par étape

| Étape | Outil local | Ce qu'il en sort |
|---|---|---|
| Lire la balade | EXIF, horodatage des fichiers, trace GPX du téléphone | heure et lieu de chaque photo, position des sons déduite du trajet |
| Écouter | **BirdNET 2.4** (Cornell Lab), sur le processeur | les oiseaux de chaque enregistrement (tous formats de téléphone, convertis par ffmpeg), avec le meilleur passage |
| Regarder | **BioCLIP 2** (Imageomics), 950 000 espèces du vivant, sur la carte graphique si elle est là | plantes, insectes, papillons, champignons... ; il regarde la photo entière et son centre, où un sujet lointain prend plus de place |
| Vérifier | liste hors-ligne des 30 000 espèces observées en France, avec leurs observations par mois et par zone | écarte les espèces d'autres continents, favorise celles qu'on voit autour du lieu à cette saison, reconnaît les anciens noms (*Sylvia* devenu *Curruca*) |
| N'affirmer que ce qu'il mesure | probabilités de BioCLIP additionnées par genre, famille, ordre, classe, règne | l'espèce n'est écrite qu'à 70 % ; sinon le carnet s'arrête au genre, à la famille..., avec l'espèce la plus probable comme piste |
| Enquêter sur ses doutes | **Ministral 3 8B** (Mistral AI, via Ollama), qui appelle lui-même les outils de l'agent | pour chaque photo ou chant pas sûr, il choisit quoi vérifier, puis décide jusqu'où affirmer |
| Te demander | toi, dans la console ou l'appli, et sa mémoire locale | quand il doute encore, tu tranches ; il retient ta réponse |
| Dessiner la carte | tuiles OpenStreetMap en cache | itinéraire reconstitué sur les vrais sentiers, lavis aquarelle, lieux-dits, la balade rejouée |
| Vérifier les espèces protégées | base Statuts de l'INPN et grille des départements, embarquées | protection et listes rouges là où tu as vu l'espèce, une alerte sur la planche, sa position gardée secrète dans ce qui se partage |
| Peindre | **FLUX.2 [klein] 4B** (Black Forest Labs), sur la carte graphique ; sans elle, un filtre OpenCV ; librosa | une aquarelle par photo, un portrait pour chaque oiseau entendu, un sonogramme à l'encre par chant |
| Relire les aquarelles | **BioCLIP 2** | l'espèce doit rester reconnaissable sur chaque aquarelle ; sinon l'agent repeint, puis revient au filtre |
| Se documenter | fiches Wikipédia FR en cache | les faits que l'écrivain a le droit d'utiliser |
| Écrire | **Ministral 3 8B** (via Ollama, ou un fichier GGUF avec llama.cpp) | titre, récit de la journée, une note par espèce, un défi pour la prochaine balade |
| Raconter une anecdote | l'article Wikipédia FR entier de chaque espèce, en cache ; **Ministral 3 8B** | un « Le savais-tu ? » par espèce, vérifié contre sa source |
| Se souvenir | ta collection, dans un dossier local | les premières fois tamponnées, la page « Ma collection » |
| Comparer les saisons | ta collection, les observations mois par mois ; **Ministral 3 8B** | le même sentier reconnu, les deux balades côte à côte |
| Comparer à ce qu'il avait annoncé | ta fiche de sortie | « Attendu, vu » : paris tenus et surprises |
| Lire le carnet à voix haute | **Pocket TTS** (Kyutai), voix « Estelle », sur le processeur ; **Whisper** large-v3-turbo sur la carte graphique (small sur le processeur) | le carnet lu planche par planche, chaque oiseau suivi de son vrai chant |
| Faire le bilan | **Ministral 3 8B**, qui appelle lui-même les outils de l'agent ; **Pocket TTS** | les trois moments forts de la balade, lus pour finir |

L'écrivain ne reçoit que des faits (l'observation et sa fiche) et a pour consigne de ne rien inventer ; l'agent écrit lui-même l'heure, le lieu et les doutes, et retire toute phrase qui cite un chiffre absent des faits. Chaque identification affiche sa certitude (« sûr », « probable », « à confirmer ») et le score du modèle qui l'a produite.

## N'affirmer que ce qu'il mesure

BioCLIP donne une probabilité à chaque espèce de France ; l'agent additionne celles des espèces d'un même genre, d'une même famille, et ainsi de suite jusqu'au règne. Il n'écrit le nom d'une espèce que si elle atteint 70 %. Sinon il s'arrête au premier rang qui les atteint et garde l'espèce la plus probable comme piste. La planche le dit : « Je m'arrête au genre : l'espèce n'est pas sûre. Sans doute violette des chiens (*Viola canina*)... ».

Le seuil a été choisi sur le [témoin de 200 photos](#mesuré-sur-200-photos-et-60-chants-jamais-vus) : à 70 %, 145 espèces affirmées justes pour 4 fausses ; à 65 %, 6 fausses passent ; à 75 %, on perd 4 bonnes.

## L'enquête de Ministral

Pour chaque photo ou chant qui n'est pas « sûr », Ministral 3 8B reçoit les faits (les candidats de BioCLIP ou de BirdNET avec leurs scores, et ce que les mesures permettent d'affirmer), puis choisit lui-même ses outils par appel de fonctions, un à la fois, jusqu'à conclure :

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

- **il décide de la démarche, les faits viennent des outils** : il ne tape aucun nom d'espèce, il choisit un rang ; sa raison n'est gardée que si elle ne cite aucun chiffre absent des résultats des outils ;
- **il ne peut pas affirmer plus que les mesures** (« Refusé : les mesures ne permettent pas d'affirmer l'espèce ; au mieux règne Plantae ») ; pour s'arrêter plus haut qu'elles, il lui faut un fait donné par un outil : un recadrage où BioCLIP change d'avis, une meilleure piste rarement vue près d'ici ou à cette saison, un deuxième avis qui voit un autre règne ; un chant ne s'écarte qu'après une réécoute qui ne l'entend plus ;
- **un budget** : 6 outils par observation, 80 par balade ; s'il n'a pas conclu, la règle décide ; un appel d'outil illisible lui est signalé une fois ;
- **un repli** : si le modèle ne sait pas appeler d'outils (un fichier GGUF, un modèle sans outils) ou si Ollama ne répond plus, l'agent revient à sa règle fixe et le note dans le journal.

Extrait du journal, sur la balade de Fontainebleau :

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

L'enquête ne change jamais la meilleure piste : elle ne peut que s'arrêter plus haut, avec une raison, ou te demander. Sur le témoin de 200 photos et 60 chants (`python tools/eval_2026.py run --agent ollama:ministral-3:8b`) :

| | Règle seule | Règle et enquête de Ministral |
|---|---|---|
| Meilleure piste juste à l'espèce | 168 | 168 |
| Espèces affirmées : justes / fausses | 145 / 4 | **145 / 3** |
| Affirmations fausses, à tous les rangs | 9 | 9 |
| Chants : bonne espèce trouvée, espèces en plus | 52/60, 28 | 52/60, 28 |

Elle retire une espèce fausse de plus sans perdre de bonne. Sur les démos, elle prend 13 s (Fontainebleau), 15 s (Camargue) et 21 s (Néouvielle) sur la RTX 5080.

## Les décisions de l'agent

Juste avant le journal, le carnet a une partie **« Les décisions de l'agent »** : ce que l'IA a choisi seule, et pourquoi. Un tampon sur la couverture (« 10 doutes examinés ») y mène.

- **quatre comportements en chiffres** : *J'enquête sur mes doutes* (doutes examinés, vérifications choisies par Ministral), *Je n'affirme que ce que je mesure* (planches arrêtées avant l'espèce, demandes refusées par les garde-fous, fois où Ministral a été plus prudent que les mesures, espèces écartées car absentes de France), *Je te demande* (questions, réponses, réponses reprises de sa mémoire) ou *Je garde mes doutes* sans toi, et *Je me relis* (aquarelles relues et refaites, phrases inventées retirées, phrases de la voix relues après Whisper) ;
- **ce que Ministral a choisi de vérifier**, outil par outil ;
- **un dossier par enquête**, relié à sa planche dans les deux sens : d'où l'agent partait, chaque outil choisi avec son résultat en quelques mots, les refus des garde-fous barrés en rouge, le verdict en tampon (« espèce affirmée », « arrêt à la famille », « chant gardé », « chant écarté », « règle fixe »...) et la raison donnée par Ministral, gardée seulement si elle ne cite aucun chiffre inventé.

Sur la planche, une ligne mène à son enquête : « Enquête de l'agent : 3 vérifications, remonté à la famille ↓ ». Dans le PDF, la partie tient sur deux ou trois pages. Dans l'appli, la même enquête s'écrit en direct sur chaque photo et chaque enregistrement, avec un tableau de bord en haut de la table. Tout vient du journal de l'agent (`carnet/enquete.py`, mis en page par `carnet/decisions.py`).

## Les questions et la mémoire

Après son enquête, l'agent te pose la question quand Ministral a jugé que tu pouvais trancher (sans modèle d'enquête, il te demande pour tout ce qui n'est pas « sûr »). Dans la console :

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

Sur la photo du genévrier, prise de loin, BioCLIP proposait trois petites bêtes qui vivent sur le genévrier, sans le genévrier lui-même. Tu réponds par un numéro, par un autre nom (français ou latin, sans accents si tu veux, le début du nom suffit), `v` pour ouvrir la photo, `e` pour écouter l'enregistrement, ou Entrée si tu ne sais pas. Dans l'appli, la photo s'affiche en grand, ou le bon passage de l'enregistrement se joue, et les noms se proposent pendant la frappe.

- **ta réponse passe avant les modèles** : la planche devient « sûr » et dit « confirmé par toi » ou « corrigé par toi (BioCLIP 2 proposait …) » ; un chant que tu écartes disparaît du carnet ;
- **il s'en souvient** : les réponses vont dans `memoire.json`, dans le cache local (`~/.cache/carnet-de-terrain/`). La même photo ne te sera jamais redemandée. Sur une balade suivante, si BioCLIP hésite encore sur la même proposition, l'agent applique ta correction, mais la garde « probable » et rappelle ce que BioCLIP proposait ; si tu lui dis ensuite que BioCLIP avait raison, il oublie la règle. Pour tout oublier, efface `memoire.json` ;
- **tout est dans le journal de l'agent** : questions posées, réponses, corrections, réponses reprises de la mémoire, doutes laissés en l'état.

Ministral décide s'il faut te demander ; la question elle-même est écrite par l'agent, à partir des seuls faits. Sans console (lancement depuis un script) ou avec `--sans-questions`, l'agent ne demande rien : il applique ce qu'il a appris et garde ses doutes, marqués dans le carnet. C'est ce que fait `lancer-demo.bat`.

## Les aquarelles

Les aquarelles sont peintes d'après tes photos par FLUX.2 [klein] 4B, sur la carte graphique, avec la consigne d'en faire une copie fidèle (même cadrage, même sujet, mêmes couleurs, rien d'ajouté). L'agent recale ensuite les couleurs de chaque aquarelle sur celles de la photo, puis la fait relire par BioCLIP : si l'espèce n'y est plus reconnaissable, il la repeint, et au second échec il garde le filtre classique. Il faut 10 Go de mémoire vidéo libres ; avec moins, ou sans carte NVIDIA, l'agent prend le filtre classique (OpenCV) tout seul. `--peinture opencv` le choisit d'office.

![Avant / après des aquarelles](../exemple/captures/aquarelles-avant-apres.jpg)

## La carte et la balade rejouée

L'itinéraire est recalé sur les vrais sentiers d'OpenStreetMap (tuiles OpenFreeMap, gardées en cache), peint en lavis, avec les lieux-dits. Avec la trace GPS du téléphone, la carte suit la trace, et seuls ses trous sont refaits par les sentiers.

Sous la carte, **« Revivre la balade »** rejoue la journée en une vingtaine de secondes : le trait avance sur les sentiers, l'heure tourne dans un coin, et chaque observation apparaît à l'endroit et à l'heure où elle a été faite, avec son nom et sa vignette peinte. Le film mêle le temps et la distance à parts égales : une longue halte ne le fige pas, un long trajet sans rien voir n'est pas sauté. Tout est dans le fichier du carnet : il se rejoue hors connexion, et la carte imprimée reste la carte entière.

## La lecture à voix haute

Un bouton « Écouter le carnet » sous les chiffres de la balade, puis une petite barre en bas de la page (pause, passage suivant, arrêt). La voix lit le titre, le récit, chaque planche dans l'ordre de la page, en entourant celle qu'elle lit, puis le mot de la fin et le bilan ; après chaque oiseau, c'est son vrai chant enregistré qu'on entend.

La voix tourne sur le processeur, en parallèle sur quatre cœurs : 6 minutes d'écoute pour la Camargue, préparées en 3 minutes environ quand Whisper a la carte graphique. Elle lit mal les chiffres tels quels : l'agent écrit d'abord les heures, les distances et les pourcentages en toutes lettres, et les noms latins comme ils se prononcent à la française (« Linum strictum », « Linomme strictomme »). Puis Whisper réécoute chaque phrase ; si un nom d'espèce ou de lieu n'y est pas, l'agent la fait relire, jusqu'à quatre fois, et garde la meilleure prise. Il compare à l'oreille, pas à la lettre : « saut de Salomon » vaut « sceau de Salomon », mais « huppé » lu « up » ne passe pas. Les noms encore douteux sont notés dans le journal. `--sans-voix` saute cette étape.

## Le bilan de la balade

À la fin du carnet, l'agent fait le bilan : **trois moments forts, qu'il choisit lui-même**, chacun sur une carte avec sa vignette peinte, l'heure, le lieu-dit, un tampon qui dit pourquoi et une phrase. La voix finit la lecture du carnet par ce bilan ; le bouton « Écouter le bilan » le fait entendre seul, et dans l'appli, la voix le lit d'elle-même dès qu'il est prêt.

- **Les faits d'abord.** L'agent passe en revue les rencontres affirmées (sûres ou probables) et note ce qui rend chacune marquante : une première fois pour ta collection, une surprise que ta fiche de sortie n'annonçait pas, un pari tenu, une espèce vue et entendue, un doute que l'enquête a tranché, le même endroit qu'une autre balade, l'espèce la moins observée du coin à cette saison, un chant que BirdNET reconnaît à 95 % ou plus.
- **Ministral choisit.** Il appelle l'outil `rencontres` (les dix plus marquantes), au besoin `planche` pour le détail de l'une d'elles, puis `retenir` trois fois (un numéro de planche et une raison) et `conclure`. Les garde-fous refusent un numéro qui n'est pas une rencontre affirmée, une raison que les faits ne confirment pas (la rencontre reste, avec sa vraie raison) et un « conclure » avant les trois moments.
- **Le code écrit.** Ministral ne rédige aucune phrase du bilan : chacune est écrite d'après les faits (« Une surprise, absente de ma fiche de sortie ; aucune observation à moins de 5 km à cette saison avant ta balade. »). Sans Ollama, une règle fixe prend la raison la plus forte de chaque rencontre, en variant les raisons et les groupes.

Essai sur les planches du carnet de Camargue, avec Ministral 3 8B sur le processeur (54 s, sans carte graphique) : il a retenu la rousserolle turdoïde (un chant sûr à 99 %), la fauvette des jardins (la moins observée du coin à cette saison) et le lentisque (première fois). Lu par la voix, ce bilan dure 32 s, préparées en 107 s sur 4 cœurs. La version anglaise du carnet a son bilan en anglais, sans voix.

## Les espèces à protéger

Quand la balade croise une espèce rare ou protégée, sa planche le dit, et dit quoi faire et quoi éviter en la croisant. **Rien ne vient d'un modèle** : les statuts sont lus dans les textes officiels, embarqués dans le dépôt, et l'alerte est écrite par le code, chaque phrase avec sa source (l'arrêté et son article, la liste rouge et son année, avec le lien).

- **Les données.** La Base de connaissance Statuts de l'INPN (PatriNat, OFB-MNHN, version 18, 2025, Licence Ouverte) : protections nationale, régionales et départementales, listes rouges de France et des régions (UICN), directives européennes Habitats et Oiseaux, plans nationaux d'actions, et listes des espèces sensibles du SINP, dont la localisation précise ne se diffuse pas. 11 752 espèces de la liste de France ont au moins un statut. Le tout tient en 343 ko (`carnet/data/statuts.json.gz`), plus une grille des départements de 23 ko (`carnet/data/departements.bin.gz`, d'après IGN Admin Express) : ce sont les listes de la région et du département de la balade qui s'appliquent.
- **Trois niveaux.** **Alerte**, encadré rouge ouvert sur la planche : espèce menacée en France (en danger critique, en danger, vulnérable), en danger ou disparue dans la région, sur une liste d'espèces sensibles, ou protégée alors que la protection est rare dans son groupe (plantes, insectes...). **Attention**, encadré replié : vulnérable dans la région, quasi menacée, d'intérêt européen, sous plan national d'actions, ou cueillette réglementée dans le département. **Information**, une ligne : protégée, comme presque tous les oiseaux, amphibiens et reptiles. Pour un oiseau, c'est la liste rouge des nicheurs qui compte, celle des hivernants de novembre à février.
- **Quoi faire, quoi éviter.** Les conseils suivent le groupe (un oiseau, une orchidée, un amphibien, une chauve-souris...), la saison (« c'est la saison des nids : reste sur le sentier ») et le statut (ne pas repasser son chant, ne pas publier sa position, la signaler à un atlas), avec ce que la loi interdit d'après l'article cité. Une espèce nommée avec doute, ou seulement au genre, a son alerte au conditionnel : « si c'est bien elle ».
- **Dans le carnet.** La planche porte son encadré, la partie **« À protéger »** les rassemble après les planches, et la couverture un tampon rouge (« 6 espèces à protéger »). La version anglaise refait chaque phrase d'après les mêmes données, sans le modèle.
- **Sa position reste chez toi.** Pour une espèce en alerte, la copie à envoyer retire l'heure, le lieu-dit, son repère sur la carte (la balade rejouée ne la montre plus), les phrases du récit qui la nomment, l'heure et le lieu-dit de son moment fort dans le bilan, et la voix qui les lit. L'export pour la science arrondit sa position au dixième de degré dans le Darwin Core (environ 10 km, avec `informationWithheld`), et range ses photos à part pour iNaturalist (`inaturalist/a-masquer/`), avec la marche à suivre pour en masquer la position.

Sur les balades de démonstration : en Camargue, 6 espèces en alerte (dont le goéland railleur et la sterne naine) et 7 en attention ; dans le Néouvielle, le chocard à bec jaune (espèce sensible de Midi-Pyrénées) et l'apollon ; à Fontainebleau, l'alouette lulu, en danger en Île-de-France. Les carnets d'exemple publiés n'ont pas encore cette partie.

## Une anecdote par espèce

Sous chaque planche nommée à l'espèce ou au genre, l'agent ajoute **« Le savais-tu ? »** : une anecdote courte, avec sa source, la section de l'article Wikipédia d'où elle vient (un lien à l'écran, la section seule sur papier). Le risque d'un tel encadré, c'est l'anecdote inventée : un petit modèle local enjolive volontiers ce qu'il redit. L'agent suit donc une règle simple : **pas d'anecdote plutôt qu'une anecdote fausse**.

1. **La source.** L'article Wikipédia entier de l'espèce est lu une fois puis gardé dans le cache local. La seule chose envoyée est le titre de l'article (le nom latin).
2. **Le tri.** Le code découpe l'article en phrases et garde celles qui promettent (comportement, usages, croyances, histoire, origine du nom, records), deux au plus par section, et seulement celles qui se lisent seules : ni « ce dernier », ni un « il » qui renverrait à autre chose que l'espèce. Jamais la classification, ni le statut de protection, ni la phrase d'où vient déjà la note de la planche.
3. **Le choix.** Ministral 3 8B en choisit une par son numéro, ou aucune, et la recopie : il a seulement le droit de remplacer le « il » du début par le nom de l'espèce et de couper la fin.
4. **La relecture, en deux temps.** Le code compare la recopie à sa source, mot à mot : pas un chiffre, un nom propre ni un mot plein de plus, et aucune réserve perdue (« sauf », « pas », « certaines »...). Puis Ministral la relit, dans un appel à part qui ne voit que les deux phrases : il écrit d'abord ce que la recopie ajoute, puis son verdict.
5. **Le repli.** Refusée, la recopie laisse la place à la phrase de l'article, citée telle quelle entre guillemets. Sans phrase qui se lise seule, ou si Ministral n'en choisit aucune, la planche n'a pas d'anecdote.

**Essai sur les 67 espèces des quatre balades de démonstration**, avec Ministral 3 8B : 57 planches reçoivent une anecdote, 10 n'en ont pas (9 sans phrase sûre, 1 sans article). Le modèle enjolive souvent ce qu'il recopie : 48 recopies sur 57 ont été refusées, 42 par la vérification mot à mot, 6 par la relecture. Parmi elles, la digitale qui aurait fait peindre Van Gogh en jaune (« teintant ses toiles de jaune »), un nid de rousserolle « comme un hamac invisible », une ancolie devenue « fleur mystérieuse ». À chaque fois, c'est la phrase de l'article qui est citée. Sur 14 paires de phrases préparées à la main, la relecture en juge 13 correctement et n'accepte aucune phrase fausse ; posée en simple « OUI ou NON », la même question donnait toujours la même réponse, d'où la relecture qui écrit d'abord ce qu'elle voit, puis tranche. Rapport complet, espèce par espèce : [`exemple/savais/essai-ministral-3-8b.md`](../exemple/savais/essai-ministral-3-8b.md).

Temps : 12 s par espèce en moyenne sur un processeur 4 cœurs sans carte graphique (un ou deux appels au modèle), plus le premier téléchargement des articles ; avec la carte graphique, pas encore mesuré. Sans Ollama, la règle cite telle quelle la phrase la mieux notée, si sa note est assez haute.

## Le carnet en anglais

Avec `--anglais`, ou la case « Aussi en anglais » de l'appli, le carnet porte aussi sa version anglaise, dans le même fichier : un lien **Français · English** en haut à droite passe de l'une à l'autre (le choix est retenu), et `carnet.html?lang=en` l'ouvre directement en anglais. Les aquarelles, les chants et la carte ne sont qu'une fois dans le fichier : la version anglaise n'ajoute que son texte, quelques dizaines de ko. La traduction se fait sur l'ordinateur, en trois couches, de la plus sûre à la plus libre :

- les mots fixes de la page, les étapes du journal, les phrases types de l'agent, les jours, les mois, les rangs et les certitudes viennent d'un lexique écrit à la main (`carnet/anglais.py`) ; les heures passent à l'anglaise (14:37), les virgules des décimales en points ;
- les noms des espèces viennent d'iNaturalist en anglais : 15 448 des 30 121 espèces de France y ont un nom anglais (`carnet/data/noms_anglais.tsv.gz`), les autres gardent leur nom latin. Ils sont posés dans les phrases avant la traduction : le modèle ne les traduit jamais lui-même ;
- les phrases écrites par le modèle (récit, notes, défi, dossiers d'enquête...) sont traduites par le modèle local, puis relues. Une traduction qui perd ou invente un chiffre, perd ou invente un nom latin, ou reste en français est redemandée une fois, puis refusée : la phrase garde alors son français, et le journal dit combien de phrases sont dans ce cas.

Compte 22 à 36 s de plus avec la carte graphique sur les quatre carnets de démonstration ; sans elle, ce n'est pas mesuré sur une vraie balade (47 s pour une mini-balade de quatre espèces). Avec `--pdf`, le carnet s'imprime aussi en anglais (`carnet.en.pdf`). La voix lit le carnet en français : la version anglaise n'a pas de bouton « Écouter ». La fiche de sortie et la page des deux saisons restent en français.

## Ta collection

Après chaque carnet, l'agent range la balade dans ta collection et la compare à toutes celles d'avant, dans l'ordre des dates (pas des lancements) :

- une espèce rencontrée pour la première fois porte le tampon **« Première fois ! »** ; un oiseau déjà vu mais jamais enregistré, **« Premier chant »** ; déjà entendu mais jamais photographié, **« Première photo »** ;
- les autres disent depuis quand elles sont là : « Dans ta collection depuis le 18 mai 2023 (Forêt de Fontainebleau) · 2e rencontre » ;
- la couverture compte les premières fois, et ce chiffre ouvre la page **Ma collection** (`ma-collection.html`, à côté du carnet) : tes balades, puis toutes tes espèces par groupe, avec leur aquarelle, la date et le lieu de la première rencontre, et le nombre de balades où tu les as croisées. Chaque oiseau entendu y garde l'extrait de son chant : ▶ sur sa vignette pour le réécouter, ou « les chants à la suite » pour tout le groupe.

Une espèce n'entre dans la collection que « sûre » ou « probable » ; une observation « à confirmer » compte dès que tu la confirmes. Un genre ou une famille ne compte pas comme une espèce. Une balade relancée remplace la précédente, et un ancien nom (*Sylvia melanocephala* chez BirdNET) est ramené au nom actuel (*Curruca melanocephala*). Avec les trois démos faites dans l'ordre, le carnet de Camargue compte 18 premières fois et une retrouvaille (le rossignol philomèle, déjà entendu à Fontainebleau), et la collection atteint 44 espèces en trois balades.

La collection vit dans `~/.cache/carnet-de-terrain/collection/` (`collection.json`, une vignette par espèce et par balade, et l'extrait de chaque chant dans `chants/`) ; `--collection <dossier>` en choisit une autre, et pour tout oublier, il suffit d'effacer ce dossier. `python -m carnet.collection --sortie ma-collection.html` refait la page à tout moment.

## Le même sentier, d'une saison à l'autre

Après chaque carnet, l'agent pose l'itinéraire de la balade sur ceux de ta collection. S'il en longe un à moins de 150 m sur au moins 1 km, et sur au moins un quart de la balade, c'est le même sentier ; entre plusieurs, il choisit une balade d'un autre mois, puis celle qui partage le plus de chemin. Il écrit alors, à côté du carnet, la page **`saisons.html`** :

- **les deux chemins** sur une même carte aquarelle, chacun de sa couleur, avec les endroits revus numérotés ;
- **au même endroit** : les observations faites à moins de 350 m l'une de l'autre, une de chaque saison, côte à côte, chaque oiseau entendu à réécouter ;
- **ce que la saison a changé** : les espèces sûres ou probables de chaque balade, par groupe ;
- **seulement en mai, seulement en octobre, aux deux saisons** : chaque espèce absente de l'autre balade reçoit son explication, tirée des observations mois par mois de la liste des espèces de France (« Hors saison en octobre : 0,5 % de ses observations en France sont faites en octobre, 55 % en mai » pour l'ancolie commune). *Hors saison*, c'est moins de 2 % des observations de l'année dans le mois de l'autre balade, et au moins quatre fois moins que le mois où l'espèce a été vue ; *plus rare*, deux fois moins ; sinon elle est *toujours là*, mais pas dans ce carnet ;
- un court récit, écrit par Ministral 3 à partir de ces seuls chiffres et passé au même garde-fou que le carnet.

Dans le carnet, la couverture porte un tampon (« 5,0 km déjà parcourus le 18 mai 2023 ») qui ouvre la page, et chaque planche prise près d'une observation de l'autre balade le dit (« Au même endroit le 18 mai 2023 : Pic noir, à 90 m d'ici »). Dans l'appli, un bouton « Les deux saisons » apparaît à côté du carnet. Pour essayer avec les démos, dans un même dossier de collection, mai puis octobre :

```
python -m carnet demo/balade-fontainebleau --sortie sortie-mai --lieu "Forêt de Fontainebleau" --collection essai-saisons
python -m carnet demo/balade-fontainebleau-automne --sortie sortie-octobre --lieu "Forêt de Fontainebleau" --collection essai-saisons
```

Le second carnet reconnaît le sentier du premier, et `sortie-octobre/saisons.html` compare les deux. `python -m carnet.saisons --collection essai-saisons --balade 2023-10-07` refait la page (`--avec 2023-05-18` choisit l'autre balade, `--llm ollama:ministral-3:8b` fait écrire le récit). La balade d'octobre est recomposée, et le dit : trois photos ont été prises le 7 octobre 2023 sur le sentier de mai, par le même naturaliste ; les neuf autres viennent d'autres naturalistes, en forêt de Fontainebleau, en automne (de 2023 à 2026), à leur vraie position GPS, avec l'heure remise dans l'ordre du parcours ; les six chants sont des enregistrements d'automne, trois à Fontainebleau et trois dans d'autres forêts de France ([crédits](../demo/balade-fontainebleau-automne/CREDITS.md)).

## La fiche de sortie, avant la balade

Dis à l'agent où tu vas et quand, et si tu veux ce qui te ferait plaisir. **Ministral choisit lui-même ses outils** et retient les espèces à guetter. Il en fait une fiche de sortie (une page, à imprimer ou à ouvrir sur le téléphone), et la garde : au retour, le carnet compare ce qu'il avait annoncé à ce que tu as trouvé.

```
python -m carnet.preparation "Saintes-Maries-de-la-Mer" --date 2026-05-24 --envies "surtout les oiseaux"
```

![La fiche de sortie de la Camargue : six espèces à guetter, choisies par Ministral, chacune avec sa raison](../exemple/captures/preparation-camargue.jpg)

| Étape | Outil | Ce qu'il en sort |
|---|---|---|
| Situer la balade | OpenStreetMap (Nominatim), une fois, puis le cache ; ou `--position LAT,LON` | le point de départ |
| Regarder ce qu'on observe autour | **iNaturalist** : les observations vérifiables à moins de 5 km (10 ou 20 si le coin est peu observé), au mois de la balade et aux deux voisins, jusqu'à la veille ; hors-ligne, la liste des espèces de France par zone d'environ 100 km et par mois | les espèces les plus observées ici à cette saison, groupe par groupe |
| Regarder ta collection | ta collection locale | ce qui serait nouveau pour toi |
| Choisir ce que tu pourras guetter | **Ministral 3 8B**, qui appelle lui-même ses outils : `especes_du_coin`, `jamais_vues`, `saison`, `fiche`, `retenir`, `conclure` | quatre à six espèces à guetter, chacune avec sa raison, et un conseil |
| Écrire la fiche | une page HTML autonome | les espèces à guetter avec une photo de référence, les listes à cocher par groupe, le journal de l'agent |

Les garde-fous : il ne retient qu'une espèce vraiment observée près du lieu à cette saison (« Refusé : « Aigle royal » n'est pas dans les observations à moins de 5 km, d'avril à juin ») ; il choisit la raison (facile à croiser, pas encore dans ta collection, c'est sa saison, plus discrète, tes envies), l'agent la vérifie sur les chiffres des outils et écrit la phrase, si bien que la fiche ne contient aucune description inventée ; son conseil perd toute phrase qui cite un chiffre, une espèce ou un lieu qu'aucun outil n'a donnés ; 16 appels d'outils au plus, et une règle fixe sans Ollama. Seule la position du lieu part de l'ordinateur, et les réponses restent dans le cache.

**Sur le téléphone**, l'appli du PC affiche un QR code sous la fiche : scanné, il ouvre l'appli du téléphone avec la liste à guetter, à cocher pendant la balade, sans réseau. La liste voyage dans l'adresse du QR code elle-même, après le `#`, que le navigateur n'envoie à aucun serveur.

**Au retour, « Attendu, vu ».** L'agent retrouve la fiche de la balade (celle que le téléphone a emportée, sinon celle faite pour le même jour à moins de 25 km, ou `--preparation preparation.json`). Le carnet gagne une partie **« Attendu, vu »** : combien d'espèces annoncées tu as trouvées, ses paris tenus, et les surprises, avec ce que disaient les observations d'avant ta balade. Chaque planche porte son tampon : « Pari tenu », « Annoncée » ou « Surprise ».

Sur les trois balades de démonstration, préparées comme la veille au soir (observations jusqu'à la veille, 2 à 3 minutes par fiche sur un processeur de 4 cœurs) :

| Balade | Tes envies | À guetter, choisies par Ministral | Au retour, « Attendu, vu » |
|---|---|---|---|
| Camargue, 24 mai | « surtout les oiseaux » | Flamant rose, Pluvier à collier interrompu, Fauvette à lunettes, Échasse blanche, Aigrette garzette, Pipit rousseline | **2 paris tenus sur 6** ; 7 des 28 espèces annoncées trouvées ; 12 surprises, dont la Rousserolle turdoïde |
| Néouvielle, 29 juillet | « les fleurs de montagne » | Rhododendron ferrugineux, Dactylorhize tacheté, Grassette à grandes fleurs, Gentiane jaune, Raiponce hémisphérique, Saxifrage cotylédon | **1 pari tenu sur 6** ; 7 des 27 annoncées trouvées ; 7 surprises, dont la Pédiculaire des Pyrénées |
| Forêt de Fontainebleau, 18 mai | aucune | Rougegorge familier, Pinson des arbres, Hêtre commun, Pin sylvestre, Cercope sanguin, Lézard vert occidental | **aucun pari tenu** ; aucune des 26 annoncées ; 12 surprises, dont le Pic noir |

Ce que vaut la liste elle-même, face aux espèces que les naturalistes ont identifiées (`python tools/eval_preparation.py`) :

| Balade | Espèces de la balade | Dans la liste iNaturalist à 5 km | Dans ses 25 premières | Dans les 25 premières de la liste hors-ligne (100 km) |
|---|---|---|---|---|
| Camargue | 19 | 16 (sur 493 espèces) | 8 | 1 |
| Néouvielle | 18 | 16 (sur 832 espèces) | 6 | 6 |
| Forêt de Fontainebleau | 18 | 13 (sur 899 espèces) | 0 | 0 |

La liste du coin contient presque tout ce qu'on a croisé ; c'est son haut qui dépend de la balade. Au marais et en montagne, les espèces les plus observées sont bien celles qu'on rencontre. À Fontainebleau, la balade a surtout croisé des espèces moins courantes (le Pic noir n'est que 506e de la liste) : la fiche ne les annonçait pas, et le carnet le dit tel quel. La liste hors-ligne fait aussi bien en montagne, mais mal en Camargue, où une ville voisine pèse autant que le marais dans sa zone de 100 km : c'est pourquoi iNaturalist passe d'abord.

## Envoyer un carnet à quelqu'un

Le carnet est déjà un seul fichier : les aquarelles, la carte, les sonogrammes, les chants, la lecture à voix haute et les polices sont dedans. **`python -m carnet.partage sortie/carnet.html`** (ou `--partager`, ou le bouton « Envoyer à un ami » de l'appli) en écrit une copie prête à partir :

- le lien vers **Ma collection** s'en va, puisque cette page n'existe que sur ta machine ;
- le carnet parle de toi à la troisième personne (« les photos n'ont jamais quitté l'ordinateur du promeneur ») ;
- il est nommé pour une boîte aux lettres : `Carnet de terrain - Forêt de Fontainebleau - 18 mai 2023.html` ;
- la position des espèces à protéger n'y est plus.

Si ta messagerie limite les pièces jointes, `--max 5` descend sous 5 Mo en abîmant le moins possible : aquarelles plus petites d'abord, puis voix un peu plus sourde, puis voix retirée. **Les chants enregistrés et leurs sonogrammes ne sont jamais retouchés.** Sur le carnet de Fontainebleau (7,2 Mo) : 5,8 Mo avec `--max 6`, 4,9 Mo avec `--max 5`, 2,7 Mo avec `--max 3`, et la copie dit à chaque fois ce qu'elle a dû faire. `--partager` vise 9 Mo par défaut.

## Les sciences participatives

**`python -m carnet ma-balade --sciences`**, ou le bouton « Partager avec la science » de l'appli, prépare tes observations dans `sortie/sciences-participatives/`. Rien n'est envoyé : c'est toi qui choisis où, avec ton compte.

**Seul part ce que le carnet affirme sans doute.** Une espèce « sûre » part à l'espèce ; quand l'agent s'est arrêté au genre avec assurance, le genre part seul, signalé comme tel. Le reste reste dans le carnet, et le mode d'emploi dit pourquoi. Sur le carnet publié de Fontainebleau : 12 observations sur 19 (9 à l'espèce, 3 au genre).

| Fichier | Pour | Ce qu'il contient |
|---|---|---|
| `inaturalist/` | iNaturalist | les photos et les chants, nommés « Nom scientifique - date heure ». Une photo garde son heure et sa position (EXIF) et reçoit le nom en mot-clé (XMP) : glissée sur la page d'envoi d'iNaturalist, l'espèce, l'heure et le lieu se remplissent seuls |
| `faune-france.xlsx` | Faune-France, NaturaList | les animaux : date, heure, nom scientifique et français, position, lieu-dit, comment l'espèce a été reconnue ; le nombre d'individus est à remplir |
| `darwin-core.zip` | GBIF, INPN, atlas, associations | une archive Darwin Core (`occurrence.txt` + `meta.xml`) : qui a identifié (BioCLIP 2, BirdNET, ou toi), comment, et un identifiant stable d'un export à l'autre ; l'observateur est laissé vide, à toi de choisir sous quel nom tes données circulent |
| `LISEZ-MOI.txt` | toi | le mode d'emploi pas à pas, ce qui part et ce qui reste, avec la raison |

Les espèces à protéger partent floutées là où elles seraient publiques : position arrondie au dixième de degré dans `darwin-core.zip`, photos et chants à part dans `inaturalist/a-masquer/`, à envoyer avec la géoconfidentialité « Masquée ». Le tableau pour Faune-France garde leur position exacte, dont l'atlas a besoin pour les suivre.

Pour un carnet déjà écrit : `python -m carnet.sciences sortie/` (`--balade <dossier>` pour un carnet écrit avant cet export). Les balades de démonstration sont faites des photos et des sons d'autres naturalistes : leur mode d'emploi le dit en tête, et il ne faut rien en envoyer en son nom.

## L'appli

`lancer-appli.bat`, ou `python -m carnet.appli` : un petit serveur sur ton ordinateur (`http://127.0.0.1:8765/`), écrit avec la seule bibliothèque standard de Python, qui n'accepte que les requêtes de sa propre page. Les fichiers glissés sont recopiés dans `sortie/_envois/`. Une seule balade à la fois, car la carte graphique est partagée entre les modèles. Mêmes options que la ligne de commande pour `--llm`, `--peinture`, `--cache`, `--sans-voix` et `--anglais` ; `--port` et `--port-telephone` changent les ports.

- **son journal s'écrit étape par étape** dans la marge, avec l'outil employé et le temps passé ;
- **son enquête s'écrit sur la photo ou le chant qu'il examine**, avec un tableau de bord en haut de la table ;
- **tes photos sont posées sur la table, puis chacune se change en aquarelle** dès qu'elle est peinte, avec son étiquette d'herbier ;
- **quand il doute, il te montre la photo en grand** ou te fait écouter le passage, avec ses candidats ; « finis sans moi » le laisse aller au bout ;
- **le carnet s'affiche à la fin**, avec le PDF, ta collection, le dossier du carnet, « Envoyer à un ami » et « Partager avec la science » ; quelques minutes plus tard, la page se recharge avec sa lecture à voix haute, et la voix lit le bilan de la balade ;
- **« Avant de partir, prépare ta sortie »** fait la fiche de sortie sous tes yeux, outil par outil ; **« Recevoir du téléphone »** relie l'appli du téléphone.

## Le téléphone

L'appli du téléphone est une page web installable ([`telephone/`](../telephone/), publiée avec ce dépôt). Elle enregistre la trace GPS, garde chaque photo, vidéo et son avec l'heure et la position du moment, et marche sans réseau.

- **Relier le téléphone, une fois pour toutes** : dans l'appli du PC, « Recevoir du téléphone » affiche un QR code. Scanné, il ouvre l'appli du téléphone, déjà reliée à ce PC. Installe-la sur l'écran d'accueil : elle se rouvre ensuite sans réseau.
- **En balade** : « Commencer la balade », puis *Photo*, *Vidéo* et *Écouter* (le micro tel quel, sans réduction de bruit, rangé par tranches de cinq minutes). Le chemin se dessine à l'écran. Les photos de l'appareil photo habituel s'ajoutent après coup : la trace leur donne leur place.
- **Au retour** : sur le même Wi-Fi, « Envoyer au PC ». Le PC range la balade comme un dossier ordinaire (position et heure dans l'EXIF des photos, sons horodatés, `trace.gpx`, et pour chaque vidéo son son et une image), puis l'agent part, et la carte suit la trace GPS.
- **Sans Wi-Fi commun, ou sur iPhone** : « Copie .zip » fait une archive de la balade, à glisser dans l'appli du PC.

Rien ne passe par internet : le téléphone parle directement au PC. Le PC n'ouvre ce petit serveur (`carnet/telephone.py`, port 8766) que sur demande, et n'accepte que le téléphone qui a scanné sa clé. À savoir : une appli web ne suit le GPS qu'écran allumé (l'appli le garde allumé ; prévois la batterie) ; l'envoi direct demande Chrome à jour sur Android (accès au réseau local) ; la première fois, Windows demande d'autoriser Python sur le réseau privé, et Chrome l'accès aux appareils du réseau local.

## Résultats sur les balades de démonstration

L'agent ne voit jamais les noms d'espèces : ils sont gardés dans `ground_truth.json`, et servent seulement à le noter ensuite (`tools/score_demo.py`). Les scores comptent la meilleure piste de l'agent, puis ce que le carnet affirme.

### Forêt de Fontainebleau, 18 mai 2023

Un naturaliste d'iNaturalist a photographié ce qu'il croisait ; 12 de ses photos (CC BY, position et heure remises dans l'EXIF) et 6 enregistrements d'oiseaux faits dans la même forêt par d'autres naturalistes.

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

Photos : 9/12 justes en meilleure piste (8 à l'espèce, 1 au genre, seul niveau connu pour le hanneton). Ce que le carnet affirme : 6 espèces justes et aucune fausse, 3 genres justes, 3 arrêts à la famille ou au règne. Sons : 6/6 justes à l'espèce, et un pic épeiche en plus, détecté à 95 % au début de l'enregistrement du loriot, que personne n'a vérifié à l'oreille.

Les trois photos ratées ne donnent pas d'espèce fausse : l'alisier de Fontainebleau (un hybride rare) s'arrête à la famille des Rosacées ; le branchipe s'arrête au règne animal ; sur la photo du genévrier, prise de loin, BioCLIP voit la cécidomyie qui fait des galles sur les genévriers, et la planche dit qu'un deuxième avis y voit plutôt une plante. L'ancolie, la violette et le chèvrefeuille, justes mais sous les 70 %, s'arrêtent au genre, avec leur espèce en piste. Le pouillot de Bonelli est trouvé parce que l'agent ne laisse pas la carte de répartition de BirdNET décider seule.

### Camargue, 24 mai 2026

Un autre naturaliste a longé la digue entre le pertuis de la Comtesse et le phare de la Gacholle : 14 de ses photos (CC BY), et 6 enregistrements faits en Camargue, dont le butor étoilé enregistré le même jour par le même promeneur. Tableau détaillé : [camargue-8b-score.md](../exemple/pc-rtx5080/camargue-8b-score.md).

| | Justes à l'espèce | Ce qui rate |
|---|---|---|
| Photos | **14/14** | rien : la fauvette à lunettes est trouvée malgré son ancien nom (*Sylvia* pour BioCLIP, *Curruca* pour la liste de France) ; la centaurée rude est la meilleure piste, mais à 38 % le carnet n'affirme que « plante », « à confirmer » |
| Chants | **5/6** | le butor étoilé (un grondement très grave) : BirdNET entend à la place une bergeronnette printanière, peut-être vraiment présente |

La fauvette mélanocéphale, photographiée et entendue, n'a qu'une planche : photo, sonogramme et deux scores. BirdNET entend aussi trois espèces de plus, invérifiables.

### Massif du Néouvielle, 29 juillet 2026

À 2 000 m, du lac de Cap-de-Long au lac d'Orédon (Hautes-Pyrénées) : 14 photos d'un naturaliste d'iNaturalist (CC BY), fleurs de montagne, papillons, un criquet, un lézard, trois oiseaux, et 6 enregistrements faits dans les Pyrénées par d'autres naturalistes. Tableau détaillé : [pyrenees-8b-score.md](../exemple/pc-rtx5080/pyrenees-8b-score.md).

| | Justes à l'espèce | Ce qui rate |
|---|---|---|
| Photos | **12/14** | le panicaut de Bourgat, un chardon bleu des Pyrénées : BioCLIP y voit une galle d'acarien, le deuxième avis une plante, et le carnet n'affirme que « animal », « à confirmer » ; le grand nacré s'arrête à la famille des Nymphalidés. L'œdipode à ailes rouges reste la meilleure piste, mais un recadrage fait basculer BioCLIP : le carnet s'arrête à la famille des criquets |
| Chants | **6/6** | rien ; la mésange noire et le bec-croisé des sapins, entendus faiblement, restent « à confirmer » |

La pédiculaire des Pyrénées, qu'on ne trouve que dans ces montagnes, est trouvée : l'agent écarte sa voisine, la pédiculaire arquée, jamais observée dans la région.

### Forêt de Fontainebleau, 7 octobre 2023

La balade d'automne sur le sentier de mai (recomposée, voir [plus haut](#le-même-sentier-dune-saison-à-lautre)) : 11/12 photos justes en meilleure piste ; le carnet affirme 9 espèces et 1 genre, tous justes, et s'arrête plus haut pour 2 photos ; 4/6 chants justes. Tableau détaillé : [fontainebleau-automne-8b-score.md](../exemple/pc-rtx5080/fontainebleau-automne-8b-score.md).

## Mesuré sur 200 photos et 60 chants jamais vus

Quatre balades, c'est trop peu pour savoir si un réglage aide vraiment. Les choix de l'agent sont donc mesurés sur un témoin : 200 photos (70 plantes, 50 insectes, 30 oiseaux, des champignons, araignées, reptiles, amphibiens, mollusques, mammifères et poissons) et 60 enregistrements d'oiseaux, tirés au hasard parmi les observations validées par les naturalistes d'iNaturalist, faites en France en 2026. Aucun modèle ne les a vues : elles sont plus récentes que l'entraînement de BioCLIP 2, et l'année 2026 est exclue des fréquences par lieu et par mois. La liste est dans [`tools/eval_2026.json`](../tools/eval_2026.json) ; `python tools/eval_2026.py run` télécharge les médias dans le cache et refait la mesure.

| | |
|---|---|
| Photos justes à l'espèce (meilleure piste) | **168/200** (84 %) |
| Photos justes au moins au genre | **176/200** |
| Espèces affirmées par le carnet : justes / fausses | **145 / 3** |
| Chants où la bonne espèce est trouvée | **52/60** |
| Autres espèces annoncées sur ces 60 chants | 28 |

Ce qui compte dans ces chiffres :

- **Les enregistrements de téléphone sont lus.** BirdNET attend du 48 kHz : ffmpeg convertit chaque fichier (m4a, wav à 44,1 kHz...) avant l'écoute.
- **BioCLIP regarde aussi le centre de la photo** et fait la moyenne des deux avis : +5 points sur les photos à lui seul.
- **La meilleure piste est toujours l'espèce de France la plus probable** : une huppe reste *Upupa epops*, la seule huppe de France. Le carnet ne l'affirme qu'à 70 %.
- **La carte de répartition de BirdNET ne décide pas seule.** Elle écarterait des oiseaux rares mais bien présents (le pouillot de Bonelli à Fontainebleau, la mouette mélanocéphale en Camargue, le hibou moyen-duc et l'œdicnème criard du témoin). Un oiseau qu'elle n'attend pas est gardé s'il représente au moins une observation sur 100 000 autour du lieu, à cette saison ; les égarés (pouillot verdâtre, gobemouche nain) restent écartés.
- **Les anciens noms d'oiseaux sont reconnus** : BirdNET et BioCLIP disent encore *Corvus monedula*, *Troglodytes troglodytes*, *Charadrius dubius*, *Sylvia conspicillata*, quand la liste de France dit *Coloeus*, *Nannus*, *Thinornis*, *Curruca* (33 synonymes vérifiés sur iNaturalist).
- **Le lieu et la saison pèsent sur le choix des photos** : chaque espèce est pondérée par sa part des observations iNaturalist (jusqu'à fin 2025) dans une zone d'environ 300 km autour du lieu, et par sa fréquence ce mois-là et les deux voisins. Le poids reste léger : il départage les cas serrés (deux papillons presque jumeaux, l'un du Nord, l'autre du Sud) sans contredire ce que montre la photo.
- **La vision de Ministral donne un avis, elle ne tranche pas** : mesurée sur le même témoin, elle ne corrigeait aucune photo quand on la laissait remplacer BioCLIP, et en cassait une à trois. Elle est donc un outil de l'enquête : un désaccord laisse l'identification « à confirmer ».

## Temps mesurés sur un vrai PC

PC de test : Windows 11, **NVIDIA RTX 5080** (16 Go), Ryzen 7 9800X3D, 64 Go de RAM, Ollama 0.40, Ministral 3 8B en Q4. Les modèles étaient déchargés avant chaque carnet (leur chargement est compté), aucun texte n'était en cache ; seules la carte, les fiches et les portraits de la région étaient déjà téléchargés. Détail : [`exemple/pc-rtx5080/machine.txt`](../exemple/pc-rtx5080/machine.txt) et les journaux `.log` du même dossier. Ces carnets ont été faits avant le bilan de la balade et « Le savais-tu ? », qui s'y ajoutent.

| Étape | Fontainebleau (12 photos, 6 sons) | Camargue (14 photos, 6 sons) | Néouvielle (14 photos, 6 sons) |
|---|---|---|---|
| Écoute (BirdNET, processeur) | 28,2 s | 17,6 s | 17,2 s |
| Photos (BioCLIP 2 sur la RTX 5080, chargement compris) | 25,8 s | 24,1 s | 24,2 s |
| Enquête sur les doutes (Ministral 3 8B, appels d'outils, chargement compris) | 12,8 s (3 photos, 2 chants, 19 outils) | 15,3 s (4 photos, 2 chants, 25 outils) | 21,3 s (7 photos, 3 chants, 38 outils) |
| Carte | 0,6 s | 0,1 s | 0,2 s |
| Aquarelles (FLUX.2 [klein] 4B, chargement et relecture par BioCLIP compris), portraits, sonogrammes | 95,9 s | 98,6 s | 97,5 s |
| Écriture (Ministral 3 8B, 144, 144 et 146 jetons/s) | 10,7 s | 11,1 s | 10,0 s |
| **Carnet complet, sans la voix** | **176 s** | **169 s** | **172 s** |
| Version anglaise (`--anglais`) | 22 s (64 textes) | 26 s (80 textes) | 29 s (109 textes) |
| Lecture à voix haute (Pocket TTS sur le processeur, chaque phrase réécoutée par Whisper sur la carte) | 196 s (6 min d'écoute, 6 phrases relues) | 187 s (6 min d'écoute, 10 phrases relues) | 137 s (6 min d'écoute, 2 phrases relues) |
| **Total, anglais et voix compris** | **393 s** | **381 s** | **338 s** |

Sur la carte graphique, l'écriture n'est plus le goulot : ce sont la voix, la peinture, la reconnaissance des photos et l'écoute. Avec `--sans-voix`, le carnet est prêt en deux minutes et demie à trois minutes ; avec en plus le filtre classique (`--peinture opencv`), la peinture prend une vingtaine de secondes et le carnet un peu plus d'une minute. Le temps grandit surtout avec le nombre de photos, puisque chacune devient une aquarelle, et avec le nombre de doutes.

Sans carte graphique (installé depuis zéro en suivant le README, sur un conteneur Linux à 4 cœurs et 16 Go de RAM, Ministral 3 8B à 4 jetons/s) : 12 à 13 minutes pour le carnet de Fontainebleau, dont 6 pour l'enquête de Ministral et 5 environ pour l'écriture, puis 11 minutes pour la lecture à voix haute. Ollama y a manqué de mémoire une fois pendant l'écriture (le carnet est allé au bout avec des phrases types) : sans carte graphique, 32 Go de RAM sont plus confortables.

L'installation avec `lancer-demo.bat`, sur le même PC de test, a pris environ 4 minutes, dont 2,75 Go pour PyTorch ([sortie console](../exemple/pc-rtx5080/installation.log)) ; les modèles se téléchargent ensuite, au premier carnet.

Ministral 3 14B (`--llm ollama:ministral-3:14b`) tient aussi dans les 16 Go de la RTX 5080. Essayé sur deux balades, il écrit plus fluidement mais n'a pas été plus juste sur les faits : le 8B, plus rapide, reste le modèle par défaut.

## Ce que vérifient les tests

Plus de 200 tests, sans carte graphique, sans connexion et sans modèle : BioCLIP, BirdNET et Ollama y sont remplacés par des doublures qui répondent ce qu'on leur dicte. Ils tournent sur GitHub, sous Windows et sous Linux, à chaque modification. Ils vérifient :

- la lecture d'une balade : heure, fuseau et position GPS dans l'EXIF des photos, heure dans le nom des enregistrements, trace GPX, position des sons entre deux photos ;
- la reconnaissance : une espèce absente de France n'est jamais proposée, le lieu et la saison départagent deux espèces jumelles, les anciens noms mènent au nom actuel, l'agent n'affirme que le genre, l'ordre... quand l'espèce n'atteint pas 70 % ; pour les chants, un oiseau rare mais plausible reste, un égaré part ;
- l'enquête, avec un faux Ministral qui appelle des outils écrits d'avance : rang plus fin que les mesures refusé, remontée sans raison refusée, nom jamais cité refusé, budget épuisé, appel illisible, repli quand le modèle ne sait pas appeler d'outils ; et les décisions de l'agent, refaites depuis le journal ;
- les questions de l'agent et sa mémoire d'une balade à l'autre ;
- le garde-fou anti-invention : une phrase qui cite un chiffre absent des faits est retirée ;
- « Le savais-tu ? », le bilan de la balade et la fiche de sortie, chacun avec un faux Ministral dont les mauvais choix sont refusés, et leur règle sans modèle ;
- la collection, le même sentier à deux saisons, « Attendu, vu » ;
- la carte sur des tuiles fabriquées pour l'occasion, les aquarelles, les sonogrammes, la mise en page HTML et PDF, la lecture à voix haute (sans charger la voix) ;
- les espèces à protéger (département d'un point, niveaux d'après les textes, saison des nids, conditionnel, position gardée secrète), la copie à envoyer, l'export pour les sciences participatives, la version anglaise ;
- l'agent de bout en bout sur une mini-balade, un message clair au lancement quand Ollama ne tourne pas, et l'appli locale avec ses garde-fous (aucune requête d'un autre site, aucun fichier lu ou écrit hors de ses dossiers).

```
pip install -r tests/requirements.txt
python -m pytest
```

Sans PyTorch, les tests de la reconnaissance des photos sont sautés ; la version pour processeur suffit : `pip install torch --index-url https://download.pytorch.org/whl/cpu`.

## Limites, en détail

- BioCLIP 2 se trompe sur les photos où le sujet est peu visible (genévrier pris de loin), sur les hybrides rares (alisier de Fontainebleau), et prend parfois une plante pour la galle qu'un acarien y fait (panicaut de Bourgat). Des espèces justes mais sous les 70 % ne sont affirmées qu'au genre : 23 sur les 200 photos du témoin.
- L'enquête de Ministral reste prudente par construction : elle ne peut que s'arrêter plus haut que les mesures ou te demander, jamais affirmer davantage.
- BirdNET rate les sons très graves et certains chants faibles : sur le témoin, 8 enregistrements sur 60 restent sans la bonne espèce.
- Les anciens noms sont reconnus pour les oiseaux et pour les genres dont BioCLIP connaît les deux noms ; ailleurs, un genre renommé récemment peut faire retomber l'agent sur le genre.
- Les notes de Ministral 3 8B gardent de petits glissements que le garde-fou des chiffres ne voit pas (« en Europe » quand la fiche dit « en France », « présence rare » pour une espèce commune).
- Les statuts des espèces à protéger sont ceux de la version 18 de la base de l'INPN (2025). Les listes d'espèces sensibles précisent parfois un contexte (en période de nidification) : le carnet tient l'espèce pour sensible dans tous les cas. 1 615 noms de la liste de France n'ont pas été retrouvés dans TAXREF, surtout des espèces rares ou des noms très récents.
- La fiche de sortie prend un grand lieu (« Camargue ») en son centre : donne alors un village ou des coordonnées.
- Les fichiers pour les sciences participatives suivent ce que disent iNaturalist, Biolovision (import de Faune-France) et le Darwin Core, mais n'ont pas encore été importés depuis un vrai compte.
