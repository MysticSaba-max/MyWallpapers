# Les fonds sur le Steam Workshop

Un script envoie les fonds à Steam, sans passer par l'éditeur. Il faut juste que Steam soit ouvert et connecté.
Titre, description (anglais et français), genre, étiquettes et aperçu viennent du `project.json` de chaque fond.

## Droits

Vidéos de départ (`dwcminh`) : Saba a confirmé le 1er janvier 2027 que la publication est permise.
Si l'auteur est quelqu'un d'autre, ajoute son nom dans la description : « Original art by … ».
ASCII Malenia montre un personnage du jeu Elden Ring, qui appartient à l'éditeur du jeu. Publie-le en dernier :
c'est le seul que Steam pourrait retirer pour cette raison.

## Commandes

À lancer depuis le dossier `MyWallpapers`. Remplace `samurai` par le nom d'un autre dossier, ou par `all` pour tous.

| Je veux… | Commande |
|---|---|
| Envoyer un changement | `python ascii-src/tools/publish.py wallpapers samurai` |
| Le montrer à tout le monde | `python ascii-src/tools/publish.py wallpapers samurai --public` |
| Le cacher | `python ascii-src/tools/publish.py wallpapers samurai --private` |
| Vérifier la page | `python ascii-src/tools/publish.py wallpapers samurai --check` |

Un nouveau fond arrive toujours en **Privé**. Le numéro de la page reste dans `project.json` (`workshopid`) : un
nouvel envoi met à jour la même page, et `pack.py` garde ce numéro.

Steam limite le nombre de pages créées à la suite (code 84) et ne dit pas combien de temps attendre. Pour envoyer
plusieurs nouveaux fonds, ajoute `--queue` : un essai à la fois, avec des pauses de 15 à 60 minutes, pendant 24 heures
au plus. Si ça s'arrête (PC éteint, Steam fermé), relance la même commande : elle reprend où elle en était.

`python ascii-src/tools/publish.py wallpapers all --queue`

## Les 18 fonds

<!-- table -->
| Titre | Genre | Taille | Aperçu | Visible | Steam |
|---|---|---|---|---|---|
| ASCII Aurora | Landscape | 50 Mo | 921 Ko | non envoyé |  |
| ASCII Betrayal | Fantasy | 18 Mo | 766 Ko | non envoyé |  |
| ASCII Betta Fish | Animal | 5 Mo | 745 Ko | non envoyé |  |
| ASCII Christmas Eve | Pixel art | 10 Mo | 870 Ko | non envoyé |  |
| ASCII Christmas Tree | Relaxing | 7 Mo | 729 Ko | non envoyé |  |
| ASCII Field | Landscape | 50 Mo | 779 Ko | non envoyé |  |
| ASCII Jellyfish | Animal | 5 Mo | 901 Ko | non envoyé |  |
| ASCII Lakeside | Nature | 10 Mo | 707 Ko | non envoyé |  |
| ASCII Malenia | Game | 15 Mo | 710 Ko | non envoyé |  |
| ASCII Samurai | Fantasy | 10 Mo | 933 Ko | Privé | [page](https://steamcommunity.com/sharedfiles/filedetails/?id=3867911819) |
| ASCII Seaside | Relaxing | 22 Mo | 730 Ko | non envoyé |  |
| ASCII Solitude | Pixel art | 17 Mo | 930 Ko | non envoyé |  |
| ASCII Sunset | Pixel art | 12 Mo | 969 Ko | non envoyé |  |
| ASCII Waterfall | Nature | 25 Mo | 932 Ko | non envoyé |  |
| ASCII Jellyfish Banner (tall, near) | Animal | 3 Mo | 773 Ko | non envoyé |  |
| ASCII Jellyfish Banner (tall, far) | Animal | 2 Mo | 348 Ko | non envoyé |  |
| ASCII Jellyfish Banner (wide, near) | Animal | 3 Mo | 941 Ko | non envoyé |  |
| ASCII Jellyfish Banner (wide, far) | Animal | 3 Mo | 257 Ko | non envoyé |  |
<!-- fin -->
