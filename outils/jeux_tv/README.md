# Corpus jeux TV — CM-038, pique d'acquisition

Objectif : mesurer, sur 5 émissions de *Questions pour un champion* tirées de la chaîne YouTube officielle,
ce que valent les sous-titres YouTube comparés à une transcription locale MLX Whisper. On mesure le temps,
la taille et l'accord entre les deux textes. Aucun jeton Claude n'est consommé.

## Installation (une seule fois, sur l'iMac)

```bash
# 1. ffmpeg (décodage audio)
brew install ffmpeg

# 2. Un dossier à part, pour ne pas toucher au coffre Obsidian
git clone --depth 1 -b cm038/acquisition-qpuc https://github.com/ManuLaCastagne/mon-projet.git ~/CultureMax-outils

# 3. Un environnement Python dédié
python3 -m venv ~/.venv-culturemax
source ~/.venv-culturemax/bin/activate
pip install -U yt-dlp mlx-whisper pytest
```

## Lancer la pique

```bash
source ~/.venv-culturemax/bin/activate
cd ~/CultureMax-outils/outils/jeux_tv
python -m pytest -q tests        # 5 tests, une seconde
python cm038_acquisition.py      # 5 émissions ; compter environ 10 à 20 minutes la première fois
```

- La première transcription télécharge le modèle Whisper, environ 1,6 Go, une seule fois.
- Si la recherche ne trouve pas les émissions, relance avec l'adresse de la chaîne officielle
  (`--chaine https://www.youtube.com/@...`) ou avec des émissions choisies (`--videos URL1 URL2 ...`).
- Pour ajouter l'essai France.tv (TLMVPSP), passe l'adresse d'une émission : `--francetv URL`.
- Après une coupure, il suffit de relancer : ce qui est fait n'est pas refait.

## Ce qui sort

| Où | Quoi | Versionné |
|---|---|---|
| `~/CultureMax-corpus/<id>/` | sous-titres, audio, transcription Whisper, mesures | **non**, jamais |
| `outils/jeux_tv/resultats/` | `rapport_cm038.md` et `mesures_cm038.json` : chiffres et identifiants seulement | oui |

Les textes des émissions ne quittent pas l'iMac. Ils servent à l'extraction (CM-039), puis ils seront
détruits, comme le prévoit l'exception de fouille de textes et de données.

## Me renvoyer les mesures

```bash
cd ~/CultureMax-outils
git add outils/jeux_tv/resultats
git commit -m "CM-038 : mesures d'acquisition"
git push
```

Pour CM-039, j'aurai besoin de lire une transcription, et une seule. Deux façons de me la donner :
- connecter le dossier `~/CultureMax-corpus` à cette conversation dans l'app Claude pour Mac
  (menu « + » puis « Ajouter un dossier ») ;
- ou joindre le fichier `whisper.txt` d'une émission.

# CM-039 — extraction locale et évaluation

On extrait les questions et les réponses de chaque émission sur l'iMac, avec un petit modèle local (MLX,
environ 4,5 Go, téléchargé une seule fois). Aucun jeton Claude n'est consommé. Le résultat est comparé à
l'émission de référence que tu as validée (`reference/TV0p1syaDYU.json`).

```bash
source ~/.venv-culturemax/bin/activate
cd ~/CultureMax-outils && git pull
cd outils/jeux_tv
pip install -U mlx-lm
python -m pytest -q tests              # 14 tests
python cm038_acquisition.py            # relance : refait seulement le son manquant (erreur 403 du 02/12)
python cm039_extraction.py             # extraction des 5 émissions, puis évaluation
```

- Les passages où Whisper décroche ou se tait sont complétés par les sous-titres YouTube du même moment.
- `~/CultureMax-corpus/<id>/extraction.json` reste sur l'iMac.
- `resultats/rapport_cm039.md` ne contient que des chiffres et des réponses courtes : pousse-le comme pour CM-038.
- Pour essayer un autre modèle : `--modele mlx-community/<nom>`.
