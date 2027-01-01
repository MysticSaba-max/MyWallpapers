# Fonds d'écran ASCII

18 fonds pour Wallpaper Engine, un par vidéo de `dwcminh/apercus-720p` et `dwcminh/banniere`.
Aucune vidéo ni image dedans : une table de lettres et de couleurs, dessinée en direct par WebGL.

- `../wallpapers/<nom>/` : le fond prêt à l'emploi (`project.json`, moteur, `data/`). Ne pas modifier à la main.
- `engine/` : le moteur, le même pour les 18.
- Deux sortes de scènes. 10 fonds relisent les lettres de la vidéo (1:1). Les 8 autres (`px=True`) gardent une table de
  couleurs : la passe `pick` choisit la lettre de chaque case selon la forme et la lumière.
- `tools/workshop.py` : textes du Steam Workshop (anglais, français). Marche à suivre : `../steam-workshop.md`.
- `tools/publish.py` : envoie les fonds sur Steam ou les met à jour, par le client Steam ouvert.
- `tools/scenes.py` : la fiche de chaque scène. `tools/props.py` : les réglages, en anglais et en français.

## Commandes

Après un changement du moteur, des fiches ou des réglages (ici `tools/tables` suffit) :

    python tools/pack.py tools/tables ../wallpapers --code

Refaire les vignettes, ou relier les fonds à Wallpaper Engine :

    node tools/previews.mjs ../wallpapers
    node tools/install.mjs ../wallpapers

## Refaire les tables depuis les vidéos

`tools/extract/` garde les scripts de lecture (chemins en dur, à adapter) : `extract_tx.py` (lettres),
`extract_px.py` (carrés et points), `extract_full.py` (ancienne lecture d'aurora et field), `field/` (marguerites de Field : recherche, suivi,
fond sans fleurs, puis `half.py` pour la table de couleurs de Field et Aurora), `strokes_*.py` puis `fill.py`
(traits de vent de Samurai). Ensuite `tools/tone.py` cale les couleurs, puis `tools/pack.py` sans `--code`.
Les tables pèsent environ 2,5 Go : elles ne sont pas gardées. Seuls les petits `*_meta.json`,
nécessaires à `--code`, sont dans `tools/tables/`.
