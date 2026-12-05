import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import indices as ind  # noqa: E402

FICHE = """---
tags:
  - Sciences
indice_1 : 
  - Pierre Curie
indice_2 : 
  - Radioactivité
indice_3 : 
  - '[[Polonium]]'
  - polonium et radium
indice_4 : 
  - Prix Nobel
indice_1_archive_cm034 : 
  - ancien
questions:
 - Qui découvrit le radium ?
---
![Image](https://upload.wikimedia.org/x.jpg)

###### Questions

Quelle physicienne… ?
"""


def test_lire_ligne_de_ticket():
    d = ind.lire("- [indice] Sciences/Marie Curie · « indice 1 trop révélateur : Pierre Curie »")
    assert d == {"theme": "Sciences", "fiche": "Marie Curie", "rang": 1, "indice": "Pierre Curie"}
    assert ind.lire("- [fausse] Sciences/Marie Curie · « … »") is None


def test_valeurs():
    assert ind.valeurs(FICHE) == ["Pierre Curie", "Radioactivité", "[[Polonium]] · polonium et radium", "Prix Nobel"]


def test_mettre_en_dernier_ne_fait_que_permuter():
    t = ind.mettre_en_dernier(FICHE, "pierre curie")
    assert ind.valeurs(t) == ["Radioactivité", "[[Polonium]] · polonium et radium", "Prix Nobel", "Pierre Curie"]
    # clés à leur place, reste de la fiche intact, archive et questions inchangées
    assert t.count("indice_") == FICHE.count("indice_") and t.split("indice_1_archive")[1] == FICHE.split("indice_1_archive")[1]
    assert t.split("---", 2)[2] == FICHE.split("---", 2)[2]
    assert len(t) == len(FICHE)


def test_reordonner_et_refus():
    t = ind.reordonner(FICHE, [2, 4, 3, 1])
    assert ind.valeurs(t) == ["Radioactivité", "Prix Nobel", "[[Polonium]] · polonium et radium", "Pierre Curie"]
    with pytest.raises(ValueError):
        ind.reordonner(FICHE, [1, 2, 3])
    with pytest.raises(ValueError):
        ind.mettre_en_dernier(FICHE, "Sorbonne")
