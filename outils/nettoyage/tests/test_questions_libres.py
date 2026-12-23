import json
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import questions_libres as ql  # noqa: E402

SANS = """---
tags:
  - Cinéma
questions:
 - En 2019 dans quel film de Quentin Dupieux…
culture_g_score: 55
---
Question : En 2019 dans quel film de [[Quentin Dupieux]] un homme s'offre-t-il...
Question : Quel film de 2019 avec [[Jean Dujardin]] tourne autour d'un blouson en daim ?

###### Description

Comédie absurde, éàü.
"""

AVEC = """---
tags:
  - Cinéma
culture_g_score: 70
---
![Image](https://x/a.jpg)
Question : Je donne les rôles principaux à [[Chris Rock]] dans ma saison 4.

###### Questions

Question existante ? <!-- score: 7 -->

###### Description

Texte.
"""


def test_lister_priorite(tmp_path):
    os.makedirs(tmp_path / "data" / "Cinéma")
    (tmp_path / "data" / "Cinéma" / "Le Daim.md").write_text(SANS, encoding="utf-8")
    (tmp_path / "data" / "Cinéma" / "Fargo.md").write_text(AVEC, encoding="utf-8")
    (tmp_path / "data" / "Cinéma" / "Rien.md").write_text("---\ntags:\n  - Cinéma\n---\n\n###### Questions\n\nQ ?\n", encoding="utf-8")
    l = ql.lister(str(tmp_path), 10)
    assert [f["nom"] for f in l] == ["Le Daim", "Fargo"]  # sans section d'abord, malgré un score plus bas
    assert l[0]["sans_section"] and len(l[0]["lignes"]) == 2 and len(l[0]["tronquees"]) == 1


def test_appliquer_sans_section():
    t, err = ql.appliquer_fiche(SANS, [
        {"ligne": "Quel film de 2019 avec [[Jean Dujardin]] tourne autour d'un blouson en daim ?", "verdict": "deplacer"},
        {"ligne": "En 2019 dans quel film de [[Quentin Dupieux]] un homme s'offre-t-il...", "verdict": "corriger",
         "proposition": "Dans quel film de [[Quentin Dupieux]] (2019) un homme s'offre-t-il un blouson en daim à franges ?"},
    ], "2026-12-23")
    assert not err
    yaml.safe_load(t.split("---")[1])
    avant, q = t.split("###### Questions")
    assert "Question :" not in avant  # plus rien en tête de fiche
    jeu = q.split("######")[0]
    assert "blouson en daim ?" in jeu and "à franges ?" in jeu and "..." not in jeu
    arch = t.split("###### Archives questions")[1]
    assert "Question : En 2019 dans quel film de [[Quentin Dupieux]] un homme s'offre-t-il... <!-- cm072 corriger 2026-12-23 -->" in arch
    assert "<!-- cm072 deplacer 2026-12-23 -->" in arch
    assert t.index("###### Questions") < t.index("###### Description") < t.index("###### Archives questions")
    assert "éàü" in t and "questions:\n - En 2019" in t  # en-tête intact


def test_appliquer_avec_section_et_ecarter():
    t, err = ql.appliquer_fiche(AVEC, [{"ligne": "Je donne les rôles principaux à [[Chris Rock]] dans ma saison 4.", "verdict": "ecarter"}], "2026-12-23")
    assert not err
    jeu = t.split("###### Questions")[1].split("######")[0]
    assert "Chris Rock" not in jeu and "Question existante ? <!-- score: 7 -->" in jeu
    assert "![Image](https://x/a.jpg)" in t and "<!-- cm072 ecarter 2026-12-23 -->" in t


def test_ligne_introuvable_rien_ecrit():
    t, err = ql.appliquer_fiche(SANS, [{"ligne": "Inexistante ?", "verdict": "deplacer"}], "2026-12-23")
    assert err and t == SANS
    t, err = ql.appliquer_fiche(SANS, [{"ligne": "Quel film de 2019 avec [[Jean Dujardin]] tourne autour d'un blouson en daim ?", "verdict": "corriger"}], "2026-12-23")
    assert err and t == SANS  # corriger sans proposition


def test_principal(tmp_path):
    os.chdir(tmp_path)
    os.makedirs("data/Cinéma")
    open("data/Cinéma/Le Daim.md", "w", encoding="utf-8").write(SANS)
    json.dump([{"fiche": "data/Cinéma/Le Daim.md", "ligne": "Quel film de 2019 avec [[Jean Dujardin]] tourne autour d'un blouson en daim ?", "verdict": "deplacer"}],
              open("d.json", "w", encoding="utf-8"), ensure_ascii=False)
    assert ql.principal(["appliquer", "d.json", "--date", "2026-12-23", "--dry-run"]) == 0
    assert open("data/Cinéma/Le Daim.md", encoding="utf-8").read() == SANS
    assert ql.principal(["appliquer", "d.json", "--date", "2026-12-23"]) == 0
    assert "###### Questions" in open("data/Cinéma/Le Daim.md", encoding="utf-8").read()


def test_fiche_sans_entete():
    t, err = ql.appliquer_fiche("Question : Quel numéro pour le [[SAMU]] ?\n", [{"ligne": "Quel numéro pour le [[SAMU]] ?", "verdict": "deplacer"}], "2026-12-23")
    assert not err and "###### Questions\n\nQuel numéro pour le [[SAMU]] ?" in t and t.index("###### Questions") < t.index("###### Archives questions")
