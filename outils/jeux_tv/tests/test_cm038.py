import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cm038_acquisition as a  # noqa: E402

# Forme des sous-titres automatiques YouTube : chaque repère reprend la ligne précédente (défilement).
VTT_AUTO = """WEBVTT
Kind: captions
Language: fr

00:00:01.000 --> 00:00:03.000 align:start position:0%
bonsoir<00:00:01.500><c> et</c><00:00:02.000><c> bienvenue</c>

00:00:03.000 --> 00:00:03.010 align:start position:0%
bonsoir et bienvenue

00:00:03.010 --> 00:00:05.000 align:start position:0%
bonsoir et bienvenue
je suis une ville&nbsp;d'Italie

00:00:05.000 --> 00:00:07.000 align:start position:0%
je suis une ville d'Italie
top
"""


def test_vtt_auto_sans_repetitions():
    assert a.vtt_en_texte(VTT_AUTO) == "bonsoir et bienvenue je suis une ville d'Italie top"


def test_mots_et_accord():
    assert a.mots("Élysée, l'été !") == ["elysee", "l", "ete"]
    assert a.accord("Je suis Rome. Top !", "je suis rome top") == 1.0
    assert a.accord("", "x") == 0.0
    assert 0.4 < a.accord("je suis une ville d italie", "je suis un fleuve d italie") < 0.9


def test_indices():
    i = a.indices_questions("Je suis né à Rome ? Top ! Je suis… TOP")
    assert i == {"mots": 9, "points_interrogation": 1, "top": 2, "je_suis": 2}


def test_filtre_emission():
    assert a.est_emission({"channel": "Questions pour un Champion", "duration": 1260})
    assert not a.est_emission({"channel": "Questions pour un Champion", "duration": 90})  # extrait
    assert not a.est_emission({"channel": "Fan de quiz", "duration": 1260})  # autre chaîne


def test_rapport_sans_texte_d_emission():
    r = a.rapport([{"id": "abc", "date": "20261130", "duree_s": 1260, "sous_titres_auto": ["fr"], "sous_titres": {"mots": 4000},
                    "t_whisper_s": 30.0, "whisper": {"mots": 4100, "facteur_temps_reel": 42.0, "points_interrogation": 80},
                    "accord_sous_titres_whisper": 0.81}])
    assert "| 20261130 abc | 21 min | auto | 4000 | 30.0 | 42.0 | 4100 | 0.81 | 80 |  |" in r
