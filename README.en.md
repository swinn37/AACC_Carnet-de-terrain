# Carnet de terrain

[![Tests](https://github.com/swinn37/AACC_Carnet-de-terrain/actions/workflows/tests.yml/badge.svg)](https://github.com/swinn37/AACC_Carnet-de-terrain/actions/workflows/tests.yml)

[Version française](README.md)

**You come back from a walk with photos and bird songs recorded on your phone. Your PC turns them into an illustrated naturalist's field notebook: watercolour plates, songs drawn in ink that you can play, a painted map of your route, notes written like a naturalist's. Everything runs on your own computer: your photos and recordings never leave it.**

| What you bring back from the walk | What your PC makes of it (2 min 49 s on an RTX 5080) |
|---|---|
| ![The walk's folder, straight from the phone](exemple/captures/00-dossier-balade.jpg) | ![Two plates of the notebook: slender-billed gull and little tern, painted in watercolour](exemple/captures/00-carnet-fini.jpg) |
| 14 photos, 6 recordings. No species name, no sorting. | The first two photos, turned into plates: species, time, place, certainty, and the watercolour painted from the photo. |

**[Project page: videos, full notebooks, installation](https://swinn37.github.io/AACC_Carnet-de-terrain/)**

[See the result](#see-the-result) · [Everything Carnet de terrain does](#everything-carnet-de-terrain-does) · [Results](#results-on-real-walks) · [Install and run](#install-and-run) · [FAQ](#faq)

The app, the notebooks and the voice are in French; a notebook can carry its own English version (see [Print it, and in English](#whats-in-the-notebook)).

## See the result

Click an image to play the video. The notebooks shown were made on a Windows PC with an RTX 5080; you hear the real recorded songs, and a French voice-over also made locally.

| Presentation (37 s) | The app, live (72 s) | Fontainebleau forest | Camargue | Néouvielle massif |
|---|---|---|---|---|
| [![Presentation](exemple/captures/fontainebleau-01-couverture.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#presentation) | [![The app](exemple/video/vignette-appli.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#appli) | [![Fontainebleau](exemple/video/vignette-fontainebleau.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#fontainebleau) | [![Camargue](exemple/video/vignette-camargue.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#camargue) | [![Néouvielle](exemple/video/vignette-pyrenees.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/#pyrenees) |

The full notebooks. Each one is a single HTML page, to read online with its songs, or to print:

| Walk | The notebook | To print | In English |
|---|---|---|---|
| Fontainebleau forest, 18 May 2023: 12 photos, 6 recordings | [open](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-8b.html) | [PDF](exemple/pc-rtx5080/fontainebleau-8b.pdf) | [notebook](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-8b.html?lang=en) · [PDF](exemple/pc-rtx5080/fontainebleau-8b.en.pdf) |
| Camargue, salt-marsh dyke, 24 May 2026: 14 photos, 6 recordings | [open](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/camargue-8b.html) | [PDF](exemple/pc-rtx5080/camargue-8b.pdf) | [notebook](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/camargue-8b.html?lang=en) · [PDF](exemple/pc-rtx5080/camargue-8b.en.pdf) |
| Néouvielle massif (Pyrenees), 29 July 2026: 14 photos, 6 recordings | [open](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/pyrenees-8b.html) | [PDF](exemple/pc-rtx5080/pyrenees-8b.pdf) | [notebook](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/pyrenees-8b.html?lang=en) · [PDF](exemple/pc-rtx5080/pyrenees-8b.en.pdf) |
| Fontainebleau forest, the same trail on 7 October 2023: 12 photos, 6 recordings | [open](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-automne-8b.html) | [PDF](exemple/pc-rtx5080/fontainebleau-automne-8b.pdf) | [notebook](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/fontainebleau-automne-8b.html?lang=en) |

Around the notebooks: [Ma collection](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/ma-collection.html) (the first three walks, 44 species), [the same trail in May and in October](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/saisons.html), and the outing sheets prepared before each walk: [Camargue](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/camargue/preparation.html) · [Néouvielle](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/pyrenees/preparation.html) · [Fontainebleau](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/preparations/fontainebleau/preparation.html).

> These examples were made just before four new features: [the walk's summary](#whats-in-the-notebook), [species to protect](#whats-in-the-notebook), [« Le savais-tu ? »](#whats-in-the-notebook) and the songs in [Ma collection](#from-one-walk-to-the-next). They do not show them yet; a notebook made today has them.

![The printed Camargue notebook: cover, map, list, plates, songs](exemple/captures/camargue-09-pdf.jpg)

| | |
|---|---|
| ![Cover](exemple/captures/fontainebleau-01-couverture.jpg) | ![Camargue map](exemple/captures/camargue-02-carte.jpg) |
| The cover: title, story of the day, figures of the walk | The route rebuilt along the real paths, painted in watercolour |
| ![Plates](exemple/captures/fontainebleau-03-planches.jpg) | ![Songs](exemple/captures/fontainebleau-05-chants.jpg) |
| One plate per species, with how sure the agent is | Birds heard: ink sonogram, click to listen |
| ![Seen and heard](exemple/captures/camargue-04-planche.jpg) | ![The agent's decisions](exemple/captures/camargue-06-decisions.jpg) |
| A warbler both photographed and heard | The agent's decisions: what the AI chose on its own, and why |
| ![On a phone, the cover](exemple/captures/fontainebleau-07-telephone-couverture.jpg) | ![On a phone, a plate](exemple/captures/camargue-08-telephone-planche.jpg) |
| On a phone: the cover | On a phone: a plate |

All captures are in [`exemple/captures/`](exemple/captures/).

## Everything Carnet de terrain does

You give it a folder: your photos (JPEG with GPS position, as every phone takes them) and your recordings (mp3, m4a, wav). An agent does the rest, on your computer, and logs every step in the journal printed at the end of the notebook. Each feature's details, guard rails and measurements are in [Comment ça marche](docs/comment-ca-marche.md) (in French).

### The agent

- **It identifies, without claiming more than it knows.** BirdNET 2.4 listens to the recordings, BioCLIP 2 looks at the photos (950,000 species), and an offline list of the 30,000 species observed in France drops what does not live here and favours what is seen around the place in that season. A species is only named from 70 % certainty; otherwise the plate stops at the genus or family, and gives its lead.
- **It investigates its doubts.** For each uncertain photo or song, Ministral 3 8B picks its own tools, by function calling: crop the photo and have it checked again, compare two candidates, look up place and season, ask for a visual second opinion, listen again. Guard rails stop it from claiming more than the measurements. The notebook's **« Les décisions de l'agent »** part shows what it chose on its own, and why, with one file per investigation.
- **It asks you when still in doubt.** It shows you the photo or plays the right passage, with its candidates: you pick one, type another name, or skip. Your answer wins over the models, and it remembers it for later walks.

### What's in the notebook

- **Watercolour plates.** FLUX.2 [klein] 4B paints each photo (same framing, same subject, nothing added), then BioCLIP checks the painting: if the species is no longer recognisable, the agent paints it again. Each bird only heard gets a portrait, and each song an ink sonogram you click to listen to. Without an NVIDIA card with 10 GB free, a classic watercolour filter takes over.
- **The map, and « Revivre la balade ».** The route rebuilt along the real paths, painted in watercolour, with place names; a button replays the day in twenty seconds, each observation appearing where and when it was made.
- **A naturalist's notes.** Ministral 3 8B writes the title, the story of the day, one note per species and a challenge for next time, from facts only: the observation and the species' Wikipedia sheet. A sentence quoting a number found nowhere in the facts is removed.
- **« Le savais-tu ? »** (did you know?). Under each plate, an anecdote taken from the species' Wikipedia article, with its source. The agent checks word by word that the sentence Ministral copied adds nothing to the article; otherwise it quotes the article as it is. No anecdote rather than a false one.
- **Species to protect.** When the walk meets a rare or protected species, its plate says so, from the official INPN statuses shipped in the repository (legal protection, red lists of France and of the region, sensitive species), with what to do and what to avoid. Its location disappears from everything you share.
- **The notebook read aloud.** A French voice made locally (Kyutai's Pocket TTS) reads the notebook in the page, plate by plate, and after each bird you hear its real song. Whisper listens back to every sentence, and the agent has mispronounced names read again.
- **The walk's summary.** To finish, the day's three highlights, picked by Ministral among the encounters the facts make memorable (a first, a surprise, a song recognised for sure...), each with its thumbnail, read aloud.
- **Print it, and in English.** `--pdf` prints the notebook in A4: cover, fold-out map, list of observations, plates, the agent's decisions and log. `--anglais` adds the English version in the same file, with a Français · English link at the top of the page; a translated text that loses a number or a Latin name stays in French.

![Before / after: the photos and their watercolours](exemple/captures/aquarelles-avant-apres.jpg)

### From one walk to the next

- **Ma collection.** Each walk joins your collection. The notebook stamps first times (« Première fois ! », « Premier chant », « Première photo »), and the « Ma collection » page files all your species by group, with their watercolour, the date of the first encounter and the song of every bird heard, to play again.
- **The same trail, from one season to the next.** Walk a trail again in another season: the agent recognises it, puts both walks on one map, shows what changed at the same spots, and explains each missing species by the calendar ("out of season in October: 0.5 % of its observations in France are made in October, 55 % in May").
- **Before the walk, the outing sheet.** Say where you are going, when, and what you would enjoy. The agent looks up what is observed around that place in that season and what your collection is missing, then Ministral keeps four to six species to look out for, each with its reason. The sheet prints or goes to the phone, and back home the notebook takes stock: **« Attendu, vu »** (expected, seen), with the bets that came true and the surprises.

| Ma collection | The same trail, in May and in October |
|---|---|
| [![The Ma collection page of the three walks: 44 species, the walks, then the birds in watercolour](exemple/captures/ma-collection.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/ma-collection.html) | [![The two-season page: both routes on one map, then the observations made at the same spots](exemple/captures/saisons.jpg)](https://swinn37.github.io/AACC_Carnet-de-terrain/exemple/pc-rtx5080/saisons.html) |

### The app and the phone

**The app.** Double-click `lancer-appli.bat` (or `python -m carnet.appli`): it opens in your browser, on your PC. Drop your walk's folder in, or pick an example walk, and watch the agent work: its log step by step, its investigation written on the photo it examines, your photos turning into watercolours one by one, its questions when in doubt. At the end, the notebook appears with, one click away, the PDF, your collection, « Envoyer à un ami » (send to a friend) and « Partager avec la science » (share with science). You can also prepare your next outing there. [The app's video](https://swinn37.github.io/AACC_Carnet-de-terrain/#appli) shows a walk from start to finish.

![The app while painting: the agent's log on the left, the Camargue photos turning into watercolours one by one](exemple/captures/appli-peinture.jpg)

**The phone, a walking companion.** An installable web app ([`telephone/`](telephone/)) that works without a network: the GPS track, photos, videos and sounds, each with the time and place it was taken, and the list of species to look out for, to tick off. Back home, it sends everything to the PC over the home Wi-Fi (or in a .zip archive), the agent starts working, and the notebook's map follows your GPS track.

![The phone app: listening to a song, the walk in progress with its path drawn, then the walk sent to the PC](exemple/captures/telephone.jpg)

### Share

- **Send to a friend.** The notebook is already a single file that opens in any browser, even offline. `python -m carnet.partage sortie/carnet.html` (or the app's button) makes a copy ready to send: named after the place and date, without the link to your collection or the location of species to protect, and under the size your mail service accepts (`--max 5` for 5 MB), without ever touching the songs.
- **Citizen science.** `--sciences` (or « Partager avec la science ») prepares the sure observations for iNaturalist, Faune-France and GBIF (Darwin Core format), with a step-by-step guide. Nothing is sent: you choose where, with your own account.

## Results on real walks

The first three demo walks are real walks by iNaturalist naturalists (their freely licensed photos, with position and time put back in the EXIF), with bird recordings made by other naturalists in the same forest, marsh or mountains. The October one is recomposed on the May trail, and its [credits](demo/balade-fontainebleau-automne/CREDITS.md) say so. The agent never sees the species names: they are only used to score it afterwards, against the naturalists' identifications.

| Walk | Photos: right species as best lead | Songs: right species | What the notebook claims |
|---|---|---|---|
| Fontainebleau forest, May | 9/12 | 6/6 | 6 species and 3 genera, all right; 3 photos stopped at family or higher |
| Camargue | 14/14 | 5/6 | 13 species, all right; 1 photo stopped at "plant" |
| Néouvielle massif | 12/14 | 6/6 | 11 species, all right; 3 photos stopped at family or higher |
| Fontainebleau forest, October | 11/12 | 4/6 | 9 species and 1 genus, all right; 2 photos stopped higher |

Photo-by-photo tables: [Fontainebleau](exemple/pc-rtx5080/fontainebleau-8b-score.md) · [Camargue](exemple/pc-rtx5080/camargue-8b-score.md) · [Néouvielle](exemple/pc-rtx5080/pyrenees-8b-score.md) · [October](exemple/pc-rtx5080/fontainebleau-automne-8b-score.md).

Four walks are few: the agent is also measured on **200 photos and 60 songs made in France in 2026**, which the models had never seen. The right species is its best lead for 168 photos (84 %), at least the right genus for 176; the notebook claims 148 species, 145 of them right; the right species is heard in 52 of the 60 songs. [Details of the measurement](docs/comment-ca-marche.md#mesuré-sur-200-photos-et-60-chants-jamais-vus) (in French).

## Install and run

**On Windows**, with [Ollama](https://ollama.com) installed: download the repository (*Code* button, then *Download ZIP*, or `git clone`), then double-click **`lancer-demo.bat`**. It pulls Ministral 3 8B into Ollama, creates a Python 3.11 environment (Python is downloaded if missing), installs PyTorch for the NVIDIA card if there is one, then makes the Fontainebleau notebook (HTML page and PDF) and opens it. About 4 minutes of installation on the test PC, then the first notebook. Afterwards, **`lancer-appli.bat`** opens the app.

**By hand** (Windows, Linux or macOS, Python 3.10 to 3.12):

```
git clone --depth 1 https://github.com/swinn37/AACC_Carnet-de-terrain
cd AACC_Carnet-de-terrain
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
ollama pull ministral-3:8b
python -m carnet demo/balade-fontainebleau --sortie sortie --lieu "Forêt de Fontainebleau"
```

On Linux or macOS, activate the environment with `source .venv/bin/activate`. With an NVIDIA card, install PyTorch for it before `requirements.txt`: `pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128`. Ollama must be running meanwhile (on Linux, `ollama serve`); if it does not answer, the notebook stops right at launch and says what to do. The PDF needs Edge, Chrome or Chromium on the machine.

On first run the models download (BioCLIP 2: 1.7 GB; Ministral 3 8B: 6 GB; FLUX.2 [klein] 4B: 7.8 GB, NVIDIA card only; Pocket TTS: 0.8 GB; Whisper: 1.5 GB with an NVIDIA card, 0.5 GB otherwise; BirdNET is included), then the area's map tiles, sheets and portraits. After that, everything works offline.

**Your own walk**: put your photos and recordings in a folder, then `python -m carnet my-folder --sortie sortie`. When the agent is in doubt, it asks you in the console.

| Option | What it does |
|---|---|
| `--pdf` | also prints the notebook as an A4 PDF (`sortie/carnet.pdf`) |
| `--anglais` | adds the English version, in the same file |
| `--sans-voix` | skips the reading aloud (a few minutes less) |
| `--sans-questions` | the agent finishes without asking anything and keeps its doubts, marked in the notebook |
| `--partager` | also writes the copy to send to a friend (9 MB at most; `--partager 5` for 5 MB) |
| `--sciences` | prepares the sure observations for citizen science |
| `--lieu "Name"` | the notebook's title (otherwise, the first place name on the route) |
| `--peinture opencv` | the classic watercolour filter instead of FLUX (automatic without an NVIDIA card with 10 GB free) |
| `--llm ollama:ministral-3:14b` | another Ollama model; `--llm none`: without Ollama (fixed rule, template sentences) |
| `--hors-ligne` | uses the cache only, no request |

`python -m carnet --help` lists them all. The other commands:

| Command | What it does |
|---|---|
| `python -m carnet.appli` | the app in the browser (`http://127.0.0.1:8765/`) |
| `python -m carnet.preparation "Saintes-Maries-de-la-Mer" --date 2026-05-24 --envies "surtout les oiseaux"` | the outing sheet, before the walk |
| `python -m carnet.partage sortie/carnet.html --max 5` | the copy to send, under 5 MB |
| `python -m carnet.sciences sortie/` | the citizen-science export, for a notebook already written |
| `python -m carnet.collection --sortie ma-collection.html` | rebuilds the « Ma collection » page |

## FAQ

### Privacy

**Do my photos and recordings go online?** No. The photos, recordings, GPS track and times of your walk never leave your computer: listening, recognition, investigation, painting, writing and voice all run on your PC, and Ministral goes through Ollama, on the computer itself (`127.0.0.1`). There is no account to create and no API key, and the notebook sends no usage statistics.

**So what goes over the network?** Downloads, and only when they are missing from the cache:

| When | To | What the request reveals |
|---|---|---|
| First run | Hugging Face, Ollama | nothing about your walk: these are the models |
| A walk in a new area | OpenFreeMap (map tiles) | the map squares covering the walk, about 2 km wide: the area, not the route or the time |
| A new species in the notebook | Wikipedia, iNaturalist | its Latin name, for its sheet and its « Le savais-tu ? » and, if it was not photographed, for its freely licensed portrait |
| Outing sheet, before the walk (optional) | OpenStreetMap (Nominatim), iNaturalist | the name of the place you are going to, then its position, to learn what is seen there |
| Phone app (optional) | GitHub Pages | the app's page, once; it then works without a network |

With `--hors-ligne`, the notebook makes no request at all. The phone sends the walk to the PC over the home Wi-Fi, never through the internet. The citizen-science export sends nothing: it prepares files. The statuses of protected species are in the repository: the alert makes no request.

**Where is my data kept, and how do I erase everything?**

- the notebook, its PDF and its files: in the folder given with `--sortie` (for the app, `sortie/`, where the folders you drop are copied);
- what the agent remembers: your answers to its questions (`memoire.json`), your collection (a thumbnail per species and per walk, and an excerpt of each song heard), your outing sheets, and the cache of maps, sheets and portraits, in `~/.cache/carnet-de-terrain/` (`--cache` picks another folder);
- the models, in the Hugging Face and Ollama caches;
- on the phone, walks stay in the app until you delete them.

Deleting these folders erases everything.

**Can the app be reached from the network?** No. The PC app only listens on `127.0.0.1` and refuses any request coming from another site. The small server that receives the phone only opens when you click « Recevoir du téléphone », and only accepts the phone that scanned its key.

**If I send a notebook, what am I sharing?** What it shows: the watercolours (new images, without your photos' EXIF data), the song excerpts, the map of your route, the date, the times and the place names. So it tells where and when you walked: choose who you send it to. The « Envoyer à un ami » copy also removes the link to your collection and, for a protected or rare species, everything that locates it (time, place name, map marker, passages of the story that name it).

### Required hardware

**Do I need a graphics card?** No: everything runs on the CPU alone. Watercolours then use the classic filter and Whisper a smaller model. Plan on 32 GB of RAM in that case: with 16 GB, Ollama ran out of memory once while writing (the notebook still finished, with template sentences).

**What does the graphics card bring?** An NVIDIA card runs BioCLIP 2, Whisper and Ministral much faster, and only it allows FLUX.2 [klein] 4B's watercolours, which need 10 GB of free video memory. Test PC: RTX 5080 (16 GB), Ryzen 7 9800X3D, 64 GB of RAM, Windows 11. With another graphics card or a Mac, BioCLIP, FLUX and Whisper stay on the CPU (the notebook only accelerates them with CUDA); Ministral runs wherever Ollama can run it. These setups have not been measured.

**Which operating system?** Windows 11 and Linux: full notebooks have been made on both, and the automated tests run on both at every change. macOS has not been tried yet.

**How much disk space?** About 25 GB free with an NVIDIA card, 15 without: the models (17.8 GB with an NVIDIA card, 9 GB without), the Python environment with PyTorch, and the repository (110 MB with `git clone --depth 1`).

**Do I need a connection?** On first run, for the models, then once per new area (map, sheets, portraits). After that, not at all: it works deep in the woods.

**Which phone?** Any, as long as its photos carry their position (location turned on in the camera app). The phone app works everywhere; sending directly to the PC over Wi-Fi needs an up-to-date Chrome on Android, and on iPhone you use the .zip archive.

### Processing time

**How long does a notebook take?** For a walk of 12 to 14 photos and 6 recordings, models already downloaded:

| | With an RTX 5080 | CPU only (4 cores, 16 GB of RAM) |
|---|---|---|
| The notebook, without the voice | **2 min 49 s to 2 min 56 s** | **12 to 13 min** |
| Reading aloud, on top | 2 min 17 s to 3 min 16 s | 11 min |
| English version, on top | 22 to 29 s | not measured on a real walk |
| « Le savais-tu ? », on top | not measured yet | about 12 s per species |
| The walk's summary, on top | not measured yet | 54 s, and 1 min 47 s for its voice |
| Outing sheet, before the walk | not measured | 2 to 3 min |

The notebook was timed before the summary and « Le savais-tu ? » arrived; they add to its time. Step by step: [measured timings](docs/comment-ca-marche.md#temps-mesurés-sur-un-vrai-pc) (in French).

**And the first time?** Add the installation (about 4 minutes with `lancer-demo.bat` on the test PC) and the model download: at 100 Mbit/s, about 25 minutes with an NVIDIA card.

**What takes the longest?** With the graphics card, painting (FLUX.2 [klein] paints a plate in about 4 s, then BioCLIP checks it) and the voice. Without a graphics card, Ministral, at 4 tokens per second.

**How can it go faster?** `--sans-voix` skips the reading aloud. `--peinture opencv` replaces FLUX with the classic filter: with both, the notebook is out in a little over a minute on the RTX 5080. Without a graphics card, `--llm none` does without Ministral (fixed rule, template sentences).

## Known limitations

- BioCLIP 2 can be wrong when the subject is barely visible or on rare hybrids; the agent then stops at the genus, the family or higher, and gives its lead. The price of this caution: some right species under 70 % are only claimed at genus level.
- BirdNET misses very low sounds (the bittern) and some faint songs. It also reports extra birds, often really there in the background, but unverifiable.
- Notes can still hold a small factual slip: the safeguard only checks numbers. « Le savais-tu ? » is never more accurate than the Wikipedia article it comes from, which the plate links to.
- The voice can stumble on a rare or Latin name; the agent keeps the best take and lists doubtful names in the log.
- The outing sheet announces what people photograph and report on iNaturalist, not everything that lives there: birds heard but not seen are under-represented.
- The statuses of species to protect are those of the 2025 INPN database, and only apply in metropolitan France.
- The citizen-science files have not yet been imported from a real account: check each observation before sending it.
- A watercolour remains an interpretation: a fine detail can differ from the photo, which stays the reference.

## Automated tests

Over 200 tests check the notebook's logic without a GPU, without a network and without downloading any model: BioCLIP, BirdNET and Ollama are replaced by stand-ins that answer what they are told. They cover reading walks, recognition, the agent's guard rails, every feature of the notebook and the app, and run on GitHub, on Windows and Linux, at every change (badge at the top).

```
pip install -r tests/requirements.txt
python -m pytest
```

## Going further

- [Comment ça marche](docs/comment-ca-marche.md) (in French): each step of the agent, its guard rails, and all the measurements.
- [Rebuilding the examples](tools/README.md) (in French): the demo walks, the published notebooks, captures, videos and offline data.

## License

The code in this repository is under the MIT license ([`LICENSE`](LICENSE)). The models downloaded on first run, and the demo photos, sounds and data, keep their own licenses, listed below.

## Credits

Demo photos and sounds: iNaturalist naturalists, under free licenses, author by author in each walk's credits ([Fontainebleau](demo/balade-fontainebleau/CREDITS.md), [Camargue](demo/balade-camargue/CREDITS.md), [Néouvielle](demo/balade-pyrenees/CREDITS.md), [Fontainebleau in autumn](demo/balade-fontainebleau-automne/CREDITS.md)). Species list of France: iNaturalist. Species statuses (protection, red lists, sensitive species): INPN, Base de connaissance Statuts v18 and TAXREF v18 (PatriNat, OFB-MNHN, Licence Ouverte 2.0); départements: IGN Admin Express (Licence Ouverte), through france-geojson. Map: © OpenStreetMap contributors (ODbL), OpenFreeMap tiles. Sheets and anecdotes: Wikipedia (CC BY-SA). Fonts: Caveat and IM Fell English (SIL OFL). Models: BirdNET (CC BY-NC-SA 4.0), BioCLIP 2 (MIT), Ministral 3 (Apache 2.0), FLUX.2 [klein] 4B by Black Forest Labs (Apache 2.0), OpenAI's Whisper (MIT, through faster-whisper). Voice of the notebook and videos: Kyutai's Pocket TTS (French model, CC BY 4.0), "Estelle" voice (CC0).
