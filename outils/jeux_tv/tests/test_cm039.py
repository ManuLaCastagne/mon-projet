import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cm039_extraction as x  # noqa: E402

REF = json.loads((Path(__file__).resolve().parents[1] / "reference" / "TV0p1syaDYU.json").read_text(encoding="utf-8"))

VTT = """WEBVTT
Kind: captions
Language: fr

00:00:10.000 --> 00:00:12.000
quel volcan<00:00:11.000><c> culmine</c>

00:00:12.000 --> 00:00:12.010
quel volcan culmine

00:00:12.010 --> 00:00:14.000
quel volcan culmine
sur l'île Stromboli
"""


def seg(debut, fin, texte):
    return {"debut": debut, "fin": fin, "texte": texte}


def test_reperes_vtt_horodates_sans_repetition():
    assert x.reperes_vtt(VTT) == [{"debut": 10.0, "texte": "quel volcan culmine", "source": "st"},
                                  {"debut": 12.0, "texte": "sur l'île Stromboli", "source": "st"}]


def test_douteux_vides_non_latins_et_repetitions():
    s = [seg(0, 2, "Bonsoir à tous."), seg(2, 3, ""), seg(3, 4, "這個"), seg(10, 11, "Pouf."), seg(11, 12, "Pouf."),
         seg(12, 13, "Pouf."), seg(13, 14, "Pouf."), seg(20, 22, "Ducasse."), seg(22, 23, "Ducasse."), seg(23, 24, "Ducasse.")]
    assert x.douteux(s) == [(2, 4), (10, 14)]  # « Ducasse » trois fois est une répétition normale


def test_reparer_comble_decrochages_trous_et_segments_etires():
    s = [seg(0, 5, "Question pour trois points, quel volcan culmine ?"), seg(5, 6, ""), seg(6, 7, "這個"),
         seg(20, 21, "Stromboli."), seg(21, 35, "Bravo."), seg(35, 38, "On continue avec la question suivante.")]
    st = [{"debut": 6.5, "texte": "réponse du candidat", "source": "st"},
          {"debut": 12.0, "texte": "sur l'île la plus au nord", "source": "st"},
          {"debut": 28.0, "texte": "quel danseur russe", "source": "st"},
          {"debut": 2.0, "texte": "doublon déjà couvert par Whisper", "source": "st"}]
    r, plages = x.reparer(s, st)
    textes = [z["texte"] for z in r]
    assert plages == [(5, 7)]
    assert "這個" not in textes and "" not in textes
    assert "sur l'île la plus au nord" in textes and "réponse du candidat" in textes  # trou laissé par le décrochage
    assert "quel danseur russe" in textes and "Bravo." in textes                       # segment étiré : on ajoute, on garde
    assert "doublon déjà couvert par Whisper" not in textes
    assert [z["debut"] for z in r] == sorted(z["debut"] for z in r)


def test_fenetres_chevauchantes():
    s = [seg(i, i + 1, f"ligne {i}") for i in range(100)]
    f = x.fenetres(s, taille=40, recouvrement=10)
    assert f[0].startswith("[0] ligne 0") and "[39] ligne 39" in f[0]
    assert f[1].startswith("[30] ligne 30")
    assert "[99] ligne 99" in f[-1]


def test_lire_json_tolerant():
    sortie = 'Voici :\n```json\n[{"t": 47, "question": "Volcan éolien", "reponse": "Stromboli", "confiance": "haute"},' \
             ' {"t": 60, "question": "Q sans réponse", "reponse": null}, {"question": "sans t"}]\n```'
    assert x.lire_json(sortie) == [{"t": 47, "question": "Volcan éolien", "reponse": "Stromboli", "confiance": "haute"},
                                   {"t": 60, "question": "Q sans réponse", "reponse": None, "confiance": "basse"}]
    assert x.lire_json("pas de JSON") == [] and x.lire_json("[{cassé") == []


def test_meme_reponse():
    assert x.meme_reponse("Le Prince Noir", "prince noir")
    assert x.meme_reponse("Les raboteurs de parquet", "Raboteurs de parquet (Caillebotte)")
    assert x.meme_reponse("Barbara Hendrix", "Barbara Hendricks")
    assert x.meme_reponse("Nombre de Mach", "Le nombre de Mach")
    assert not x.meme_reponse("Southampton", "Newhaven")
    assert not x.meme_reponse(None, "Newhaven")


def test_fusion_des_fenetres():
    items = [{"t": 47, "question": "Volcan", "reponse": None, "confiance": "basse"},
             {"t": 49, "question": "Volcan éolien", "reponse": "Stromboli", "confiance": "haute"},
             {"t": 99, "question": "Prince de Galles", "reponse": "Prince Noir", "confiance": "haute"},
             {"t": 101, "question": "Prince", "reponse": "le prince noir", "confiance": "moyenne"}]
    f = x.fusionner(items)
    assert [(i["t"], i["reponse"]) for i in f] == [(47, "Stromboli"), (99, "Prince Noir")]


def test_evaluation_parfaite_puis_degradee():
    cibles = [q for q in REF["questions"] if q["cible"]]
    parfaite = [{"t": q["t"] + 5, "question": "…", "reponse": q["reponse"], "confiance": "haute"} for q in cibles]
    e = x.evaluer(parfaite, REF)
    assert (e["cibles"], e["trouvees"], e["reponses_justes"], e["en_trop"]) == (48, 48, 48, 0)
    abimee = parfaite[:40] + [dict(parfaite[40], reponse="Mauvaise réponse"), dict(parfaite[41], reponse=None)]
    abimee += [{"t": 618, "question": "SMS", "reponse": "fromage", "confiance": "haute"},   # question exclue : pas « en trop »
               {"t": 1735, "question": "inventée", "reponse": "Rien", "confiance": "basse"}]
    e = x.evaluer(abimee, REF)
    assert (e["trouvees"], e["reponses_justes"], e["reponses_fausses"], e["sans_reponse"], e["en_trop"]) == (42, 40, 1, 1, 1)
    assert e["taux_questions"] == round(42 / 48, 3)


def test_rapport_lisible():
    r = x.rapport({"TV0p1syaDYU": {"questions": 50, "plages_reparees": [[1002, 1003]], "t_extraction_s": 210.0}},
                  x.evaluer([], REF), "modele-test")
    assert "| TV0p1syaDYU | 50 | 1 | 210.0 |" in r and "Questions trouvées : 0 / 48" in r
