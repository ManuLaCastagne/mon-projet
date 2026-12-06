import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import certifier_tv as ct  # noqa: E402
import enrichir as en  # noqa: E402

FICHE = """---
tags:
  - Histoire
---
![Image de Louis XII](https://upload.wikimedia.org/x.jpg)

###### Questions

En 1498, quel roi de France est sacré à Reims ?

###### Description

[[Louis XII]] (1462-1515) est roi de France de 1498 à 1515.

###### Archives questions

Ancienne ?
"""


def test_lire_ligne_du_ticket():
    l = "- [enrichir] Histoire/Gabrielle d'Estrées · jeu TV · « Quelle favorite d'Henri IV ? » · intention : « Faire le lien avec Napoléon III »"
    assert en.lire(l) == {"theme": "Histoire", "fiche": "Gabrielle d'Estrées", "tv": True,
                          "question": "Quelle favorite d'Henri IV ?", "intention": "Faire le lien avec Napoléon III"}
    assert en.lire("- [enrichir] Art/Joconde · « Quel tableau ? » · intention : « Reformuler, trop ambigu »")["tv"] is False
    assert en.lire("- [fausse] Art/Joconde · « Quel tableau ? »") is None


def test_ajouter_question_sans_rien_perdre():
    t = en.ajouter_question(FICHE, "Quel roi de France épouse Anne de Bretagne en 1499 ?", "2026-12-03")
    assert "En 1498, quel roi de France est sacré à Reims ?\n\nQuel roi de France épouse Anne de Bretagne en 1499 ? <!-- cm043 enrichissement 2026-12-03 -->" in t
    assert t.replace("Quel roi de France épouse Anne de Bretagne en 1499 ? <!-- cm043 enrichissement 2026-12-03 -->\n\n", "") == FICHE


def test_question_proche_refusee():
    with pytest.raises(ct.DejaCouverte):
        en.ajouter_question(FICHE, "En 1498, quel roi de France est sacré à Reims ?")


def test_ajouter_a_la_description_avant_les_archives():
    t = en.ajouter_a_description(FICHE, "Il est surnommé le « Père du peuple ».", "2026-12-03")
    assert "est roi de France de 1498 à 1515.\n\nIl est surnommé le « Père du peuple ». <!-- cm043 enrichissement 2026-12-03 -->\n\n###### Archives questions" in t
    assert t.count("Ancienne ?") == 1


def test_description_creee_si_absente():
    sans = FICHE.split("###### Description")[0]
    t = en.ajouter_a_description(sans, "Paragraphe.", "2026-12-03")
    assert t.endswith("###### Description\n\nParagraphe. <!-- cm043 enrichissement 2026-12-03 -->\n")


def test_lire_enrichissement_de_fiche_sans_question():
    """CM-054 : enrichissement depuis la vue fiche, sans question."""
    d = en.lire("- [enrichir] Anatomie/Ganglion · intention : « Ajouter le lien avec Hippocrate »")
    assert d["fiche"] == "Ganglion" and d["question"] is None and d["intention"] == "Ajouter le lien avec Hippocrate"
