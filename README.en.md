# Carnet de terrain

[![Tests](https://github.com/swinn37/AACC_Carnet-de-terrain/actions/workflows/tests.yml/badge.svg)](https://github.com/swinn37/AACC_Carnet-de-terrain/actions/workflows/tests.yml)

*English summary. The main README, with every detail and table, is in French: [README.md](README.md). The app is in French too; a notebook can carry its own English version (see [The notebook in English](#the-notebook-in-english)).*

**You come back from a walk with photos and bird songs recorded on your phone. Your PC turns them into an illustrated naturalist's field notebook: watercolour plates, songs drawn in ink that you can play, a painted map of your route, notes written like a naturalist's. Everything runs on your own computer: your photos and recordings never leave it.**

**[Project page: videos, full notebooks, installation](https://swinn37.github.io/AACC_Carnet-de-terrain/)**

Before trying it: [FAQ](#faq) on privacy, required hardware and processing time.

## See the result

Demo videos (French voice-over, also generated locally, on the CPU, with Kyutai's [Pocket TTS](https://github.com/kyutai-labs/pocket-tts)), made from notebooks produced on a Windows PC with an RTX 5080. You hear the real recorded songs. Click an image to play.

| Presentation (37 s) | The app, live (72 s) | Example 1: Fontainebleau forest, 18 May 2023 | Example 2: Camargue, 24 May 2026 | Example 3: Néouvielle massif, Pyrenees, 29 July 2026 |
|---|---|---|---|---|
| [![Presentation](exemple/captures/fontainebleau-01-couverture.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#presentation) | [![The app](exemple/video/vignette-appli.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#appli) | [![Fontainebleau](exemple/video/vignette-fontainebleau.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#fontainebleau) | [![Camargue](exemple/video/vignette-camargue.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#camargue) | [![Néouvielle](exemple/video/vignette-pyrenees.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#pyrenees) |

Each notebook is a single self-contained HTML page, songs included, readable online: [Fontainebleau](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-8b.html) · [Camargue](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/camargue-8b.html) · [Néouvielle](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/pyrenees-8b.html). The same notebooks as printable A4 PDFs: [Fontainebleau](exemple/pc-rtx5080/fontainebleau-8b.pdf) · [Camargue](exemple/pc-rtx5080/camargue-8b.pdf) · [Néouvielle](exemple/pc-rtx5080/pyrenees-8b.pdf) (in English: [Fontainebleau](exemple/pc-rtx5080/fontainebleau-8b.en.pdf) · [Camargue](exemple/pc-rtx5080/camargue-8b.en.pdf) · [Néouvielle](exemple/pc-rtx5080/pyrenees-8b.en.pdf)), with an illustrated cover, a fold-out map, a list of observations, one plate per species, the agent's decisions and its log; every song is drawn as a sonogram, with a QR code that plays the recording on a phone, from the right moment.

![The printed Camargue notebook: cover, map, list, plates, songs](exemple/captures/camargue-09-pdf.jpg)

![The agent's decisions in the Camargue notebook: four behaviours in figures, the checks Ministral chose, one file per investigation](exemple/captures/camargue-06-decisions.jpg)

| | |
|---|---|
| ![Cover](exemple/captures/fontainebleau-01-couverture.jpg) | ![Camargue map](exemple/captures/camargue-02-carte.jpg) |
| The cover: title, story of the day, figures of the walk | The route rebuilt along the real paths, painted in watercolour |
| ![Plates](exemple/captures/fontainebleau-03-planches.jpg) | ![Songs](exemple/captures/fontainebleau-05-chants.jpg) |
| One plate per species, with how sure the agent is | Birds heard: ink sonogram, click to listen |

All captures are in [`exemple/captures/`](exemple/captures/).

## What the agent does

You give it a folder: photos (JPEG with GPS position, like any phone takes) and recordings (mp3, m4a, wav). The agent does the rest, step by step, and logs everything in a journal printed at the end of the notebook.

| Step | Local tool | Result |
|---|---|---|
| Read the walk | EXIF, file timestamps | time and place of each photo, position of each recording deduced from the route |
| Listen | **BirdNET 2.4** (Cornell Lab), on the CPU | the birds in each recording (any phone format, converted by ffmpeg), with the best passage |
| Look | **BioCLIP 2** (Imageomics), 950,000 species, on the GPU when there is one | plants, insects, butterflies, fungi...; it looks at the whole photo and at its centre |
| Check | offline list of the 30,000 species observed in France, with their observations per month and per area | drops species from other continents, favours those seen around the walk in that season, knows old names (*Sylvia* now *Curruca*); keeps a bird BirdNET's range map does not expect if it is seen in the area in that season |
| Only claim what it measures | BioCLIP's probabilities summed by genus, family, order, class, kingdom | a species is named only if it reaches 70%; otherwise the notebook stops at the genus, the family... and keeps the likeliest species as a lead |
| Investigate its doubts | **Ministral 3 8B** (Mistral AI, through Ollama), calling the agent's tools itself | for each uncertain photo or song it chooses what to check: crop the photo and run BioCLIP again, compare two candidates, look up place and season, ask for a visual second opinion (Ministral sees images), listen again with other settings, ask you; then it decides how far to claim |
| Ask you | you, in the console or the app, and its local memory | when still in doubt, it shows its candidates and lets you decide; it remembers your answer for later walks |
| Draw the map | cached OpenStreetMap tiles | route rebuilt along the real paths, watercolour washes, place names; the walk replayed on the map, one observation at a time |
| Check protected species | the INPN statuses database, shipped in the repository, and a grid of French départements | for each species, where you saw it: its legal protection, the red lists of France and of the region, the sensitive-species lists; an alert on its plate, with what to do and what to avoid, and the location of the most fragile ones kept secret in everything that is shared ([details](#species-to-protect)) |
| Paint | **FLUX.2 [klein] 4B** (Black Forest Labs), on the GPU; an OpenCV filter without one; librosa | one watercolour per photo, a portrait of each bird heard, an ink sonogram per song |
| Check the paintings | **BioCLIP 2** | the species must still be recognisable on each watercolour; otherwise the agent paints it again, then falls back to the filter |
| Read up | cached French Wikipedia articles | the only facts the writer may use |
| Write | **Ministral 3 8B** (Ollama, or a GGUF file with llama.cpp) | title, story of the day, one note per species, a challenge for the next walk |
| Tell an anecdote | the whole French Wikipedia article of each species, cached; **Ministral 3 8B** | one « Le savais-tu ? » (did you know?) per species: Ministral picks a sentence of the article and copies it, the agent checks it word by word against its source, then has Ministral reread it; if refused, the article's sentence is quoted, with its link ([details](#did-you-know-one-checked-anecdote-per-species)) |
| Remember | your collection, in a local folder | files the walk with all the earlier ones, marks first times in the notebook, keeps the "Ma collection" page up to date |
| Compare seasons | your collection, the month-by-month observations of the France species list, **Ministral 3 8B** | recognises a trail already walked in another season, puts both walks side by side and explains each missing species by the calendar |
| Read the notebook aloud | **Pocket TTS** (Kyutai), on the CPU; **Whisper** large-v3-turbo on the GPU (small on the CPU otherwise) | the notebook read in the page, plate by plate, each bird followed by its real song; Whisper listens back to every sentence and the agent has it read again if a species or place name was misheard |
| Sum up the walk | **Ministral 3 8B**, calling the agent's tools itself; **Pocket TTS** | the walk's three highlights, which Ministral picks among the encounters the facts make memorable; the voice ends the notebook with this summary ([details](#the-summary-of-the-walk-read-aloud)) |

The watercolours are painted from your photos by a diffusion model running on the GPU, told to make a faithful copy (same framing, same subject, same colours, nothing added). The agent then brings each painting's colours back to the photo's, and has BioCLIP check it.

![Watercolours: before / after](exemple/captures/aquarelles-avant-apres.jpg)

Under the map, **« Revivre la balade »** (relive the walk) replays the day in about twenty seconds: the line moves along the paths, the clock turns in a corner of the map, and each observation appears where and when it was made, with its name and painted thumbnail. The replay weighs time and distance equally, so a long stop does not freeze it and a long stretch with nothing seen is not skipped; with the phone's GPS track, it follows the track's times. It is all inside the notebook file and plays offline; the printed map stays the whole map.

Safeguards: the writer only gets facts (the observation and the encyclopedia sheet) and is told to invent nothing; the agent writes times, places and doubts itself, and removes any sentence quoting a number found nowhere in the facts. Every identification shows its certainty ("sûr", "probable", "à confirmer") and the score of the model behind it.

## When in doubt, it investigates

**It only claims what it measures.** The agent names a species only when BioCLIP's probability reaches 70%; otherwise it stops at the first rank (genus, family...) that does, and keeps the likeliest species as a lead on the plate. The threshold was chosen on the 200-photo benchmark below: at 70%, 145 species claimed right for 4 wrong (before: 164 right, 21 wrong).

**Ministral investigates each doubt** by function calling, one tool at a time, until it concludes:

| Tool | What it does |
|---|---|
| `regarder_de_plus_pres` | crops the photo (Ministral picks the area) and runs BioCLIP with this view too |
| `comparer` | compares the best lead with another candidate: BioCLIP's view, observations nearby and in this season |
| `lieu_et_saison` | how often a species is observed within ~300 km, and in which season |
| `avis_visuel` | Ministral looks at the photo: plant, animal or fungus? |
| `reecouter` | runs BirdNET again on the recording, more sensitive or with overlapping windows |
| `demander_au_promeneur` | keeps the question for you, at the end (only if you are there) |
| `conclure` | how far to claim the photo, or keep or drop the song |

Guard rails (`carnet/enquete.py`): the model chooses the approach, the facts come from the tools; it never types a species name, only a rank; it can never claim more than the measurements; stopping higher needs a fact from a tool; budget of 6 tools per observation and 80 per walk; if the model cannot call tools or Ollama stops answering, the agent falls back on its fixed rule and says so in the log.

| 200 photos and 60 songs from 2026 | Before | Rule only | Rule and Ministral's investigation |
|---|---|---|---|
| Best lead right at species level | 164 | **168** | **168** |
| Species claimed: right / wrong | 164 / 21 | 145 / 4 | **145 / 3** |
| Wrong claims, at any rank | 28 | 9 | 9 |

**The agent's decisions, in the notebook.** Just before the log, each notebook has a part called « Les décisions de l'agent » (what the AI chose on its own, and why), reached from a stamp on the cover. Four behaviours in figures (it investigates its doubts, it only claims what it measures, it asks you or keeps its doubts, it rereads itself), the tools Ministral chose to check, then one file per investigation, linked both ways to its plate: where the agent started from, each tool chosen with its result in a few words, the guard rails' refusals struck through in red, the verdict as a stamp and Ministral's reason, kept only if it quotes no invented figure. In the app, the same investigation is written live on each photo and recording, with a small dashboard on top of the table.

## When in doubt, it asks you

After investigating, the agent asks you, in the console or in the app with the photo in front of you: pick a candidate, type another name (French or Latin, accents optional, the beginning is enough), or say you don't know. Your answer wins over the models, and it is kept in `memoire.json` in the local cache, never sent anywhere: the same photo is never asked twice, and on later walks a correction is applied again where BioCLIP still hesitates, kept "probable". With `--sans-questions` (or no console), it asks nothing and keeps its doubts marked in the notebook.

## Your collection, from one walk to the next

Every notebook files its walk in a local collection (`collection.json` and thumbnails in the cache, or `--collection <folder>`): each new species gets a "Première fois !" stamp, a bird heard for the first time "Premier chant", a first photo "Première photo", and the others say since when and how many times you met them. The cover links to `ma-collection.html`, a page in the same style with every walk and every species (where, when, how many times), where every bird heard keeps the clip of its song that the notebook plays: ▶ on its thumbnail to hear it again, or a button that plays the whole group one after another. Only species-level identifications marked "sûr" or "probable" count; first times follow the dates of the walks, not the order they were run. Example: the three demo walks, Fontainebleau, Camargue then Néouvielle (44 species), [`exemple/pc-rtx5080/ma-collection.html`](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/ma-collection.html).

## The same trail, from one season to the next

After each notebook, the agent lays the walk's route (the one snapped to real paths) over those in your collection. If it follows one within 150 m for at least 1 km, and for at least a quarter of the walk, it is the same trail, and the agent writes `saisons.html` next to the notebook: both routes on one watercolour map, the observations made less than 350 m apart shown side by side (each recorded song plays again with one click), the species of each walk by group, and for each species missing from the other walk, an explanation taken from the month-by-month observations of the France species list ("Hors saison en octobre : 0,5 % de ses observations en France sont faites en octobre, 55 % en mai" for the columbine). Ministral 3 only writes a short summary from those figures, through the same number guard as the notebook. The notebook's cover gets a stamp that opens the page, each plate taken near an observation of the other walk says so, and the app shows a **« Les deux saisons »** button. To try it, run `demo/balade-fontainebleau` (May) then `demo/balade-fontainebleau-automne` (October) with the same `--collection` folder; `python -m carnet.saisons --balade 2023-10-07` rebuilds the page. The autumn demo walk is recomposed, and says so: three photos were taken on 7 October 2023 on the May trail by the same naturalist, the nine others by other naturalists in Fontainebleau forest in autumn (2023 to 2026), at their real GPS position and re-timed in route order ([credits](demo/balade-fontainebleau-automne/CREDITS.md)).

## Before the walk, the agent prepares your outing

Tell it where you are going and when, and what you would enjoy ("surtout les oiseaux"). The agent looks up what is observed around that place in that season (iNaturalist's verifiable observations within 5 km, widened to 10 or 20 km where few people record, in the walk's month and the two next to it, up to the day before; offline, its own list of the species of France by area of about 100 km and by month), checks what your collection is missing, then **Ministral picks its own tools** (`especes_du_coin`, `jamais_vues`, `saison`, `fiche`, `retenir`, `conclure`) and keeps four to six species to look out for. It writes an **outing sheet**, one HTML page to print or open on the phone, and keeps it: **back home, the notebook compares what it announced with what you found.**

```
python -m carnet.preparation "Saintes-Maries-de-la-Mer" --date 2026-05-24 --envies "surtout les oiseaux"
```

In the app, it is the **« Avant de partir, prépare ta sortie »** panel. Guard rails: it can only keep a species really observed near the place in that season; it picks the *reason* for each choice (easy to meet, new for you, its season, more discreet, your wishes) and the agent checks it against the tools' numbers and writes the sentence itself, so the sheet holds no invented description; its advice loses any sentence quoting a number, a species or a place that no tool gave; 16 tool calls at most, and a fixed rule without Ollama. Only the place's position leaves the computer (to OpenStreetMap and iNaturalist), and the answers are cached.

The PC app then shows a QR code: scanned with the phone, it opens the phone app with the list, kept on the phone with no network, ready to tick off during the walk (the list travels inside the QR code's address, after the `#`, which browsers never send to a server). Back home, the notebook gains an **« Attendu, vu »** part: how many announced species you found, the agent's bets that came true, and the **surprises**, with what the earlier observations said ("no observation within 5 km in this season"); each plate gets its stamp, « Pari tenu », « Annoncée » or « Surprise ».

On the three demo walks, prepared as on the evening before (observations up to the day before, Ministral 3 8B, 2 to 3 minutes per sheet on a 4-core CPU without a GPU; sheets: [Camargue](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/camargue/preparation.html) · [Néouvielle](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/pyrenees/preparation.html) · [Fontainebleau](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/fontainebleau/preparation.html)): in Camargue, 2 of the 6 bets came true and 7 of the 28 announced species were found; in the Néouvielle, 1 of 6 and 7 of 27; in Fontainebleau, none. Of the species the naturalists identified on each walk, iNaturalist's 5 km list holds 16 of 19, 16 of 18 and 13 of 18, but the Fontainebleau walk mostly met less common ones (the black woodpecker is only 506th in that list), and the notebook says so, with 12 surprises (`python tools/eval_preparation.py`).

## The summary of the walk, read aloud

The notebook ends with the agent's summary: **three highlights it picks itself**, each on a card with its painted thumbnail, time, place, a stamp saying why, and one sentence. The French voice ends its reading of the notebook with it, a « Écouter le bilan » button plays it alone, and in the app **the voice reads it on its own as soon as it is ready**, at the end of the work.

The agent first lists, from the facts, what makes each confirmed encounter memorable: a first for your collection, a surprise your outing sheet did not announce (with the number of nearby observations in this season), a bet won, a species both seen and heard, a doubt the investigation settled, the same spot as another walk, the least observed species around in this season, a song BirdNET recognises at 95 % or more. **Ministral then picks** with its tools (`rencontres`, `planche`, `retenir` three times with a plate number and a reason, `conclure`); guard rails refuse a number that is not a confirmed encounter, a reason the facts do not support (the encounter stays, with its true reason) and an early `conclure`. **The code writes every sentence** from the facts: the model writes none. Without Ollama, a fixed rule picks the strongest reasons, varying reasons and groups. On the Camargue plates, the real Ministral 3 8B on the CPU (54 s, no GPU) kept the great reed warbler (a song 99 % sure), the garden warbler (the least observed around in this season) and the mastic tree (a first), then concluded; read by the voice, the summary lasts 32 s. The English version of the notebook has its summary in English, without a voice.

## Species to protect

When the walk meets a rare or protected species, its plate says so, and says what to do and what to avoid around it. **Nothing comes from a model**: the statuses are read from the official texts, shipped in the repository, and the alert is written by the code, each sentence with its source (the order and its article, the red list and its year, with the link).

- **Data.** The INPN « Base de connaissance Statuts » (PatriNat, OFB-MNHN, version 18, 2025, Licence Ouverte): national, regional and departmental protection, red lists of France and of the regions (IUCN), EU Habitats and Birds directives, national action plans, and the SINP lists of sensitive species, whose precise location is not made public. 11,752 species of the French checklist have at least one status. It all fits in 343 KB (`carnet/data/statuts.json.gz`), plus a 23 KB grid of départements (`carnet/data/departements.bin.gz`, from IGN Admin Express), so the lists of the walk's own region and département apply. `tools/build_statuts.py` rebuilds them from the INPN files.
- **Three levels.** **Alert**, a red box open on the plate: threatened in France (critically endangered, endangered, vulnerable), endangered or gone in the region, on a sensitive-species list, or protected where protection is rare in its group (plants, insects...). **Attention**, a folded box: vulnerable in the region, near threatened, of European interest, under a national action plan, or picking regulated in the département. **Information**, one line: protected, like almost all birds, amphibians and reptiles. For a bird, the breeding red list counts, the wintering one from November to February.
- **What to do, what to avoid.** The advice follows the group (a bird, an orchid, an amphibian, a bat...), the season ("it is nesting season: stay on the path") and the status (no playback of its song, no posting of its location, report it to an atlas), with what the law forbids according to the article quoted. A species named with doubt, or only at genus level, gets its alert in the conditional: "if the ID is right", get the identification confirmed first.
- **In the notebook.** The plate carries its box, the **« À protéger »** part gathers them after the plates, and the cover gets a red stamp ("6 espèces à protéger"). The agent's log has its step, « Je vérifie les espèces protégées » (under 0.2 s). The English version rebuilds every sentence from the same data, without the model.
- **Its location stays with you.** For a species on alert, the copy to send (`carnet.partage`) drops the time, the place name, its marker on the map (the replayed walk no longer shows it), the sentences of the story that name it, the time and place of its highlight in the summary, and the voice that reads them: it was seen somewhere along the walk, not at a given spot. The citizen-science export rounds its position to a tenth of a degree in the Darwin Core archive (about 10 km, with `informationWithheld`), and puts its photos apart for iNaturalist (`inaturalist/a-masquer/`), with the steps to obscure their location.

On the demo walks: in Camargue, 6 species on alert (among them the slender-billed gull and the little tern) and 7 needing attention; in the Néouvielle, the alpine chough (a sensitive species in Midi-Pyrénées) and the Apollo butterfly; in Fontainebleau, the woodlark, endangered in Île-de-France. The published notebooks do not have this part yet: it will appear when they are next generated.

## Did you know? One checked anecdote per species

Under each plate named to species or genus, the agent adds **« Le savais-tu ? »** (did you know?): a short anecdote with its source, the section of the French Wikipedia article it comes from (a link on screen, the section name on paper). The risk with such a box is an invented anecdote, since a small local model readily embellishes what it retells. So the agent follows one rule: **no anecdote rather than a false one**.

1. **The source.** The species' whole Wikipedia article, the one of its encyclopedia sheet, is read once and kept in the local cache, offline afterwards. As for the sheet, the only thing sent is the article title (the Latin name).
2. **Sorting.** The code splits the article into sentences and keeps the promising ones (behaviour, uses, beliefs, history, origin of the name, records), at most two per section, and only those that read on their own: no "the latter", no "it" pointing to something other than the species. Never the classification, the protection status, or the sentence the plate's note already comes from.
3. **The choice.** Ministral 3 8B picks one by its number, or none, and copies it; it may only replace the opening "it" with the species name and cut the end.
4. **Two checks.** The code compares the copy with its source word by word: no number, proper noun or content word that is not in it, and no dropped reservation ("except", "not", "some"...). Then Ministral rereads it in a separate call that only sees the two sentences: it first writes what the copy adds, then its verdict.
5. **Fallback.** When the copy is refused, the article's sentence is quoted as it is. With no sentence that reads on its own, or if Ministral picks none, the plate has no anecdote.

**Trial on the 67 species of the four demo walks**, with Ministral 3 8B: 57 plates get an anecdote, 10 get none (9 without a safe sentence, 1 without a Wikipedia article). The model often embellishes what it copies, and 48 copies out of 57 were refused: 42 by the word-by-word check, 6 by the second reading. Among them, foxglove supposedly making Van Gogh paint in yellow ("tinting his canvases yellow"), a reed warbler nest "like an invisible hammock", a columbine turned into a "mysterious flower". Each time, the article's own sentence is quoted instead. A first trial tolerated one new word and let "as good as the type" become "as good as the cep" (porcini): the check now tolerates none. On 14 hand-made sentence pairs, the second reading judges 13 correctly and accepts no false sentence. Asked as a plain "YES or NO", the same question always got the same answer (5 right out of 11): that is why the second reading first writes what it sees, then decides.

Time: 12 s per species on average on a 4-core processor without a graphics card (one or two model calls), about 3 minutes for the 16 species of Fontainebleau, plus the first download of the articles; with the graphics card, not measured yet. Nothing extra to install.

The agent's log counts the anecdotes and shows every refused copy with its reason. Without Ollama, a fixed rule quotes the best-scored sentence as it is, if its score is high enough. Full report of the trial, species by species: [`exemple/savais/essai-ministral-3-8b.md`](exemple/savais/essai-ministral-3-8b.md) (`python tools/eval_savais.py`).

## Sending a notebook to someone

The notebook is already a single file: watercolours, map, sonograms, bird songs, the reading aloud and the fonts are all inside, nothing is loaded from elsewhere. What is left is what only works on your own machine, and `python -m carnet.partage sortie/carnet.html` writes a copy ready to send: the link to *Ma collection* is dropped (that page lives on your machine only), the notebook speaks of its author in the third person, the file is named for a mailbox — `Carnet de terrain - Forêt de Fontainebleau - 18 mai 2023.html` — and the location of [species to protect](#species-to-protect) is removed (their plate's time and place name, their map marker, the story's sentences that name them). If your mail service limits attachments, `--max 5` goes under 5 MB, least damage first: smaller watercolours, then a duller voice, then no voice at all — the recordings and their sonograms are never touched. `--sans-voix` drops the reading aloud in one go, `--partager` writes that copy right after the notebook, and in the app the **« Envoyer à un ami »** button prepares it.

## Sharing with citizen science

A well-recorded walk is also useful to science. `python -m carnet my-walk --sciences`, or the **« Partager avec la science »** button in the app, prepares your observations in `sortie/sciences-participatives/` — nothing is sent, you choose where, with your own account. **Only what the notebook claims without doubt goes**: a "sure" species at species level, or the genus alone, flagged as such, when the agent confidently stopped there; the rest stays in the notebook with its reason (on the published Fontainebleau notebook, 12 observations out of 19 go). `inaturalist/` holds the photos and recordings named after the taxon (photos keep their EXIF time and GPS and get the name as an XMP keyword, so iNaturalist's uploader fills in species, time and place), `faune-france.xlsx` the animals for Faune-France's import, `darwin-core.zip` a Darwin Core archive for GBIF, atlases and societies, and `LISEZ-MOI.txt` the step-by-step guide. **Species to protect go out blurred** where they would be public: rounded to a tenth of a degree, without place name, in the Darwin Core archive, and their photos and songs in `inaturalist/a-masquer/`, to be uploaded with the observation's geoprivacy set to "Obscured"; the Faune-France spreadsheet keeps their exact position, which the atlas needs to monitor them, and is meant for it only. `python -m carnet.sciences sortie/` does it for a notebook already written (`--balade <folder>` for one written before this export).

## The notebook in English

With `--anglais`, or the **« Aussi en anglais »** box in the app, the notebook also carries its English version, in the same file: a **Français · English** link at the top right switches between them (the choice is remembered), and `carnet.html?lang=en` opens it in English straight away. Watercolours, songs and map are stored once; the English version only adds its text.

The translation runs on your computer too, in three layers, from the safest to the freest: a hand-written lexicon for the page's fixed words, the log's steps and their figures, the agent's set phrases (its doubts, what is still to be confirmed, its advice), days, months, ranks and certainty labels; English species names from iNaturalist (15,448 of the 30,121 species of France have one, the others keep their Latin name), put into the sentences before translation so the model never translates a name itself; and the local model for the sentences the model wrote (story, notes, challenge, log details, investigation files), each one checked afterwards. A translation that loses or invents a number, loses or invents a Latin name, or is still French, is asked for once more, then refused: that sentence stays in French, and the log says how many did. The voice reads the notebook in French, so the English version has no « Listen » button. With `--pdf`, `carnet.en.pdf` is printed too. Only the sentences the model wrote itself go through Ministral, about fifty per notebook: about one more minute with the GPU, some ten without (47 s on the CPU for a four-species mini-walk). The outing sheet prepared before the walk and the two-season page stay in French; the notebook's « Expected, seen » part is translated.

## Results on three real walks

- **Fontainebleau forest** (a real iNaturalist walk, 12 CC-BY photos with position and time put back in the EXIF, and 6 bird recordings from the same forest): photos 9/12 right (best lead), songs 6/6; the notebook claims 6 species and 3 genera, all right. The agent never sees the species names; they are only used to score it afterwards (`tools/score_demo.py`). The three missed photos no longer produce a wrong species: the agent stops at the family or higher and gives its lead.
- **Camargue** (another iNaturalist walk along the salt-marsh dyke, 14 photos, 6 recordings): photos 14/14 (one only claimed as "plant", under 70%), songs 5/6 (the bittern's very low boom is missed).
- **Néouvielle massif, Pyrenees** (a third iNaturalist walk at 2,000 m between two mountain lakes, 14 photos, and 6 bird recordings made in the Pyrenees): photos 12/14, songs 6/6. BioCLIP mistakes Bourgat's eryngo, a blue Pyrenean thistle, for a mite gall, and the notebook only claims "animal", "à confirmer"; the Pyrenean lousewort, found nowhere else, is right.

**Benchmark of 200 photos and 60 songs never seen**: random research-grade iNaturalist observations made in France in 2026, newer than BioCLIP 2's training and excluded from the place-and-season frequencies ([`tools/eval_2026.json`](tools/eval_2026.json); `python tools/eval_2026.py run` downloads the media and measures again).

| | Before | After |
|---|---|---|
| Photos right at species level (best lead) | 144/200 | **168/200** |
| Photos right at least at genus level | 163/200 | **176/200** |
| "Sûr" photos that are right | 98/102 | **94/95** |
| Songs where the right species is found | 16/60 (44/60 once a crash on phone recordings was fixed) | **52/60** |

## The app: drop your walk, watch the agent work

Double-click **`lancer-appli.bat`** (same setup as the demo below): the app opens in your browser. Drop your walk's folder, or pick one of the three example walks, and watch the agent live: its log written step by step, each tool Ministral picks written on the photo or recording it is investigating, your photos laid on the table and turned one by one into watercolours, its questions with the photo shown large or the right passage of the recording, then the finished notebook with its PDF, a button that prepares a copy to send to a friend, and one that prepares the sure observations for citizen science; once the voice is ready, it reads you the summary of the walk and its three highlights.

![The app while painting: the agent's log on the left, the Camargue photos turning into watercolours one by one](exemple/captures/appli-peinture.jpg)

On video: [the app during a real walk](https://swinn37.github.io/AACC_Carnet-de-terrain/#appli) (72 s, French voice-over, [file](exemple/video/carnet-de-terrain-appli.mp4)). The Camargue folder is dropped in, the agent works for three minutes on the RTX 5080 (sped up on screen), every check Ministral chooses appears on the photo it examines, it asks whether the 2:14 pm song really is a common cuckoo (BirdNET is only 31 % sure), gets its answer, and the notebook appears in the app.

It is a small server on your own computer (`python -m carnet.appli`, `http://127.0.0.1:8765/`), written with Python's standard library only, that only accepts requests from its own page.

## The phone, a walking companion

The phone app (`telephone/`, an installable web page published with this repository) records the **GPS track** and keeps every photo, video and sound **with the time and place it was taken**, with **no network**. Back home, it **sends everything to the PC over Wi-Fi**: in the PC app, "Recevoir du téléphone" shows a QR code that opens the phone app already paired with this PC. The PC turns the walk into an ordinary walk folder (position and time in the photos' EXIF, time-stamped sounds, `trace.gpx`, and for each video its sound and one frame), then the agent starts on its own, and **the map follows the GPS track** instead of rebuilding the route along the paths (only its gaps are rebuilt). Nothing goes through the internet: the phone talks to the PC on the home network only, with a key from the QR code (`carnet/telephone.py`, port 8766). Direct sending needs an up-to-date Chrome on Android (local network access); elsewhere, "Copie .zip" makes an archive to drop in the PC app. A web app only follows the GPS while the screen is on: the app keeps it on during the walk.

## Run the demo

On Windows, with [Ollama](https://ollama.com) installed: double-click **`lancer-demo.bat`**. It pulls Ministral 3 8B into Ollama, creates a Python 3.11 environment (with [uv](https://docs.astral.sh/uv/) if Python 3.11 is missing), installs PyTorch for the NVIDIA card if there is one, then makes the Fontainebleau notebook (HTML page and printable PDF) and opens it. About 4 minutes of installation on a Windows 11 PC that only had Python 3.13.

By hand (Windows, macOS or Linux, Python 3.11):

```
git clone --depth 1 https://github.com/swinn37/AACC_Carnet-de-terrain && cd AACC_Carnet-de-terrain   (--depth 1: no history, about 110 MB instead of 310)
python -m venv .venv && .venv\Scripts\activate      (or: source .venv/bin/activate)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128   (NVIDIA card only)
pip install -r requirements.txt
ollama pull ministral-3:8b
python -m carnet demo/balade-fontainebleau --sortie sortie --lieu "Forêt de Fontainebleau"
python -m carnet demo/balade-camargue --sortie sortie-camargue --lieu "Camargue"
```

Ollama must be running meanwhile (on Windows and macOS its app starts it at login; on Linux, `ollama serve`). If it does not answer, or the model is not downloaded yet, the notebook stops right at launch and says what to do. To try without Ollama: `--llm none`, a notebook without Ministral's investigation and writing (fixed rule, template sentences). The PDF needs Edge, Chrome or Chromium on the machine.

Your own walk: put your photos and recordings in a folder, then `python -m carnet my-folder --sortie sortie`. Useful options: `--sans-questions` (ask nothing), `--llm ollama:ministral-3:14b` (write with the 14B), `--llm gguf:model.gguf` (a GGUF file without Ollama), `--llm none` (no investigation, template sentences), `--peinture opencv` (classic filter; automatic without an NVIDIA card or with less than 10 GB free), `--hors-ligne` (cache only), `--pdf` (also print an A4 PDF with the Edge or Chrome already installed, offline), `--sans-voix` (no reading aloud), `--anglais` (add the English version). `python -m carnet --help` lists them all.

On first run the models download (BioCLIP 2: 1.7 GB; Ministral 3 8B: 6 GB; FLUX.2 [klein] 4B: 7.8 GB, NVIDIA card only; Pocket TTS: 0.8 GB; Whisper: 1.5 GB on GPU, 0.5 GB otherwise; BirdNET is included), with the map tiles, encyclopedia sheets and portraits of the area. After that, everything works offline.

## FAQ

What people ask before trying it: what stays on your computer, what hardware you need, how long it takes.

### Privacy

**Do my photos and recordings go online?** No. The photos, recordings, GPS track and times of your walk never leave your computer: listening, recognition, investigation, painting, writing and voice all run on your PC, and Ministral goes through Ollama, on the computer itself (`127.0.0.1`). There is no account to create and no API key, and the notebook sends no usage statistics.

**So what goes over the network?** Downloads, and only when they are missing from the cache:

| When | To | What the request reveals |
|---|---|---|
| First run | Hugging Face, Ollama | nothing about your walk: these are the models |
| A walk in a new area | OpenFreeMap (map tiles) | the map squares covering the walk, about 2 km wide: the area, not the route or the time |
| A new species in the notebook | Wikipedia, iNaturalist | its Latin name, for its sheet and its ["Did you know?"](#did-you-know-one-checked-anecdote-per-species) (the Wikipedia article) and, if it was not photographed, for its freely licensed portrait |
| Outing sheet, before the walk (optional) | OpenStreetMap (Nominatim), iNaturalist | the name of the place you are going to, then its position, to learn what is seen there |
| Phone app (optional) | GitHub Pages | the app's page, once; it then works without a network |

With `--hors-ligne`, the notebook makes no request at all and uses its cache only. The phone sends the walk to the PC directly, over the home Wi-Fi, never through the internet; the PC's address and key travel in the QR code, after the `#`, which the browser sends to no server. The citizen-science export sends nothing: it prepares files, and you choose where to upload them; for a protected or rare species, it rounds the position to a tenth of a degree in the Darwin Core archive and tells you to obscure the position on iNaturalist. The official lists of protected species (INPN, 366 KB) are in the repository: the alert makes no request.

**Where is my data kept, and how do I erase everything?**

- the notebook, its PDF and its files: in the folder given with `--sortie`; in the app, in `sortie/`, where the folders you drop are copied (`sortie/_envois/`);
- what the agent remembers: your answers to its questions (`memoire.json`), your collection (a thumbnail per species and per walk, and an excerpt of each song heard, about 100 KB per bird), your outing sheets, and the cache of maps, sheets and portraits, in `~/.cache/carnet-de-terrain/` (`--cache` picks another folder);
- the models, in the Hugging Face and Ollama caches;
- on the phone, walks stay in the app until you delete them (button under each walk).

Deleting these folders erases everything.

**Can the app be reached from the network?** No. The PC app only listens on `127.0.0.1` and refuses any request coming from another site. The small server that receives the phone only opens when you click "Recevoir du téléphone", on the home network, and only accepts the phone that scanned its key.

**If I send a notebook, what am I sharing?** What it shows: the watercolours (new images, without your photos' EXIF data), the song excerpts, the map of your route, the date, the times and the place names. So it tells where and when you walked: choose who you send it to. The copy prepared by "Envoyer à un ami" (`python -m carnet.partage`) also removes the link to your collection and, for a [protected or rare species](#species-to-protect), everything that locates it: the time and place name on its plate ("location kept secret"), its marker on the map and the passages of the story, log and summary that name it. The route itself stays visible.

### Required hardware

**Do I need a graphics card?** No: everything runs on the CPU alone. Watercolours then use the classic filter (OpenCV) and Whisper a smaller model. Plan on 32 GB of RAM in that case: with 16 GB, Ollama ran out of memory once while writing (the notebook still finished, with template sentences).

**What does the graphics card bring?** An NVIDIA card runs BioCLIP 2, Whisper and Ministral much faster, and only it allows the watercolours painted by FLUX.2 [klein] 4B, which needs 10 GB of free video memory; with less, the agent switches to the classic filter on its own. Test PC: RTX 5080 (16 GB), Ryzen 7 9800X3D, 64 GB of RAM, Windows 11. With another graphics card or a Mac, BioCLIP, FLUX and Whisper stay on the CPU (the notebook only accelerates them with CUDA); Ministral runs wherever Ollama can run it. These setups have not been measured.

**Which operating system?** On Windows, `lancer-demo.bat` installs everything; only [Ollama](https://ollama.com) is needed, and Python 3.11 is downloaded if missing (tested on a Windows 11 PC that only had Python 3.13). On Linux and macOS, install by hand, with Python 3.10 to 3.12. Full notebooks have been made on Windows 11 and on Linux, and the automated tests run on both at every change; macOS has not been tried yet.

**How much disk space?** The models take 17.8 GB with an NVIDIA card, 9 GB without (details just above). Add the Python environment, including PyTorch (a 2.75 GB download for an NVIDIA card), and the repository (110 MB with `--depth 1`). So plan on about 25 GB free with an NVIDIA card, 15 without.

**Do I need a connection?** On first run, for the models, then once per new area (map, sheets, portraits). After that, not at all.

**Which phone?** Any, as long as its photos carry their position (location turned on in the camera app): copy the folder to the PC, or drop it in the app. [The phone app](#the-phone-a-walking-companion) adds the GPS track and sounds and videos tagged with the time and place; sending directly over Wi-Fi needs an up-to-date Chrome on Android, and on iPhone you use the .zip copy.

### Processing time

**How long does a notebook take?** For a walk of 12 to 14 photos and 6 recordings, models already downloaded:

| | With an RTX 5080 | CPU only (4 cores, 16 GB of RAM) |
|---|---|---|
| The notebook, without the voice | **2 min 49 s to 2 min 56 s** | **12 to 13 min** |
| Reading aloud, on top | 2 min 17 s to 3 min 16 s | 11 min |
| English version (`--anglais`), on top | 22 to 29 s | not measured on a real walk (47 s for a mini-walk of four species) |
| The [walk's summary](#the-summary-of-the-walk-read-aloud) (three highlights), on top | not measured yet | 54 s for Ministral to pick the three highlights, 1 min 47 s for its voice (32 s of listening) |
| "Did you know?", on top | not measured yet | about 12 s per species, so 3 min for the 16 Fontainebleau species |
| Outing sheet, before the walk | not measured | 2 to 3 min |

Step by step: [Timings on a real PC](#timings-on-a-real-pc). CPU-only figures were measured on the Fontainebleau walk (the summary's, on the Camargue walk). The summary and "Did you know?" came after the notebook was timed: they add to its time.

**And the first time?** Add the installation (about 4 minutes with `lancer-demo.bat` on the test PC) and the model download (17.8 GB with an NVIDIA card, 9 GB without): at 100 Mbit/s, about 25 minutes with an NVIDIA card. Then, once per area, the map tiles, sheets and portraits.

**What takes the longest?** With the graphics card, painting (FLUX.2 [klein] paints a plate in about 4 s, then BioCLIP checks it) and the voice, which runs on the CPU while Whisper listens back to every sentence. Without a graphics card, Ministral: about 6 minutes of investigation, 5 of writing and 3 to check the "Did you know?" anecdotes, at 4 tokens per second.

**How can it go faster?** `--sans-voix` skips the reading aloud. `--peinture opencv` replaces FLUX with the classic filter: with both, the notebook is out in a little over a minute on the RTX 5080. On the CPU alone, `--llm none` skips Ministral's investigation, writing and anecdote check (fixed rule, template sentences). `--sans-questions` lets the agent finish without waiting for your answers.

**Does the time grow with the walk?** Mostly with the number of photos, since each becomes a watercolour, and with the number of doubts: the investigation took 13 s for 5 doubts at Fontainebleau, 21 s for 10 in the Néouvielle. The map is drawn in under a second.

## Why local

Your walk photos tell where you go and when, often near home. Here, no photo and no sound ever leaves the machine. And it works deep in the woods, without a network, once the area's cache is filled.

## Timings on a real PC

Test PC: Windows 11, **NVIDIA RTX 5080** (16 GB), Ryzen 7 9800X3D, 64 GB RAM, Ollama 0.40, Ministral 3 8B Q4; models unloaded before each notebook (loading included), no text cached; the GPU was free, other programs were open on the PC. Details: [`exemple/pc-rtx5080/machine.txt`](exemple/pc-rtx5080/machine.txt) and the `.log` files.

| Step | Fontainebleau (12 photos, 6 songs) | Camargue (14 photos, 6 songs) | Néouvielle (14 photos, 6 songs) |
|---|---|---|---|
| Listening (BirdNET, CPU) | 28.2 s | 17.6 s | 17.2 s |
| Photos (BioCLIP 2 on the RTX 5080, loading included) | 25.8 s | 24.1 s | 24.2 s |
| Investigating doubts (Ministral 3 8B, tool calls, loading included) | 12.8 s (19 tools) | 15.3 s (25 tools) | 21.3 s (38 tools) |
| Map | 0.6 s | 0.1 s | 0.2 s |
| Watercolours (FLUX.2 [klein] 4B, loading and BioCLIP check included), portraits, sonograms | 95.9 s | 98.6 s | 97.5 s |
| Writing (Ministral 3 8B, 144, 144 and 146 tokens/s) | 10.7 s | 11.1 s | 10.0 s |
| **Whole notebook, without the voice** | **176 s** | **169 s** | **172 s** |
| English version (`--anglais`: Ministral 3 8B translates, every number checked) | 22 s (64 texts) | 26 s (80 texts) | 29 s (109 texts) |
| Reading aloud (Pocket TTS on the CPU, every sentence checked by Whisper on the GPU) | 196 s (6 min of listening) | 187 s (6 min of listening) | 137 s (6 min of listening) |
| **Total, English and voice included** | **393 s** | **381 s** | **338 s** |

With `--sans-voix` the notebook is ready in two and a half to three minutes; with the classic filter too (`--peinture opencv`), in a little over a minute. Without a GPU (installed from scratch following this README, on a 4-core Linux container with 16 GB of RAM, Ministral 3 8B at 4 tokens/s): 12 to 13 minutes for the Fontainebleau notebook, 6 of them for Ministral's investigation and about 5 for the writing, then 11 minutes for the reading aloud (`--sans-voix` skips it). Ollama ran out of memory once while writing there (the notebook still finished, with template sentences): without a GPU, 32 GB of RAM is more comfortable.

## Known limitations

- BioCLIP 2 can be wrong when the subject is barely visible or for rare hybrids; the agent then stops at the genus, the family or higher, and gives its lead. The price of this caution: some right species under 70% are only claimed at genus level (23 of the 200 benchmark photos).
- BirdNET misses very low sounds (bittern) and some faint songs: 8 of the 60 benchmark recordings stay without the right species. It also reports extra birds, often really there in the background but unverifiable.
- Notes can still hold a small factual slip: the safeguard only checks numbers. Ministral 3 14B writes more fluently but is not more factual than the 8B, which stays the default.
- « Le savais-tu ? » is never more accurate than the Wikipedia article it comes from: the plate gives the section and the link to check. The agent only checks faithfulness to that source, not the source itself.
- The voice can still stumble on a rare or Latin name; the agent keeps the best take and lists doubtful names in the log.
- The outing sheet announces what people **photograph and report** on iNaturalist, not everything that lives there: birds heard but not seen are under-represented, and a large area ("Camargue") is taken at its centre; give a village or coordinates instead.
- The statuses of species to protect are those of version 18 of the INPN database (2025): a newer order or red list is not in it. They only apply in metropolitan France (elsewhere the notebook shows nothing). The SINP sensitive-species lists sometimes name a context (during nesting, at a breeding site): the notebook treats the species as sensitive in every case. 1,615 names of the French checklist were not found in TAXREF, mostly rare species or very recent names.
- A watercolour remains an interpretation: a fine detail can differ from the photo, which stays the reference. AI watercolours need an NVIDIA card with 10 GB free; otherwise, the classic filter.

## Automated tests

Over 200 tests check the notebook's logic without a GPU, without a network and without downloading any model: BioCLIP, BirdNET and Ollama are replaced by stand-ins that answer what they are told. They run on every change, on GitHub, on Windows and Linux (badge at the top). They cover reading a walk (EXIF time zone and GPS, GPX), recognition decisions (no species from another continent, place and season, old names, stopping at the genus), the investigation's guard rails, the questions and memory, the walk's summary (a fake Ministral whose unconfirmed pick, wrong reason and early `conclure` are refused), the number safeguard, the map on hand-made tiles, watercolour filter and sonograms, HTML and PDF layout, reading aloud, the English version (a translation is refused when a number or a Latin name changes), the copy prepared to be sent, species to protect (département of a point, levels from the texts, nesting season, conditional when unsure, every sentence and piece of advice in English, location kept secret in the copy to send and in the citizen-science export), the citizen-science export (what goes and what stays, EXIF kept and XMP added without re-encoding, the spreadsheet and Darwin Core archive read back), the outing preparation (with a fake Ministral whose wrong picks and reasons are refused) and « Attendu, vu », « Le savais-tu ? » (sentences that do not read on their own never offered, a copy that drops « sauf » or adds a number, a name or words refused by the code, a copy refused by the model's second reading, the article's sentence quoted instead, nothing when the model picks nothing), the agent end to end on a mini-walk, a clear message at launch when Ollama is not running, and the local app.

```
pip install -r tests/requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cpu   (optional: photo recognition tests)
python -m pytest
```

## License

The code in this repository is under the MIT license ([`LICENSE`](LICENSE)). The models downloaded on first run, and the demo photos, sounds and data, keep their own licenses, listed below.

## Credits

Demo photos and sounds: see [`demo/balade-fontainebleau/CREDITS.md`](demo/balade-fontainebleau/CREDITS.md), [`demo/balade-camargue/CREDITS.md`](demo/balade-camargue/CREDITS.md), [`demo/balade-pyrenees/CREDITS.md`](demo/balade-pyrenees/CREDITS.md) and [`demo/balade-fontainebleau-automne/CREDITS.md`](demo/balade-fontainebleau-automne/CREDITS.md). Species list of France: iNaturalist. Species statuses (protection, red lists, sensitive species): INPN, Base de connaissance Statuts v18 and TAXREF v18 (PatriNat, OFB-MNHN, Licence Ouverte 2.0); départements: IGN Admin Express (Licence Ouverte), through france-geojson. Map: © OpenStreetMap contributors (ODbL), OpenFreeMap tiles. Encyclopedia sheets: Wikipedia (CC BY-SA). Fonts: Caveat and IM Fell English (SIL OFL). Models: BirdNET (CC BY-NC-SA 4.0), BioCLIP 2 (MIT), Ministral 3 (Apache 2.0), FLUX.2 [klein] 4B by Black Forest Labs (Apache 2.0), OpenAI's Whisper (MIT, through faster-whisper). Voice of the notebook and videos: Kyutai's Pocket TTS (French model, CC BY 4.0), "Estelle" voice (CC0).
