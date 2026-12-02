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
