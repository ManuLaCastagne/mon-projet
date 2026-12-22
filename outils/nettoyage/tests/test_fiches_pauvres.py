import json
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fiches_pauvres as fp  # noqa: E402

DESC = "Film de gangsters de Quentin Tarantino sorti en 1992, avec Harvey Keitel, Tim Roth, Michael Madsen et Steve Buscemi. " * 4

PAUVRE = """---
tags:
  - Cinéma
indice_1 :
  - film de casse
culture_g_score: 80
revue_claude: 2026-12-08
---

###### Questions

Quel film de [[Quentin Tarantino]] (1992) suit des braqueurs aux noms de couleurs ?

###### Description

Court texte.
"""

COMPLETE = """---
tags:
  - Cinéma
""" + "".join(f"indice_{k} :\n  - indice {k}\n" for k in range(1, 7)) + """culture_g_score: 80
---

###### Questions

Quel film de Tarantino (1992) suit des braqueurs aux noms de couleurs ?

Dans quel film Michael Madsen danse-t-il sur « Stuck in the Middle with You » ?

Quel premier long métrage de Tarantino est présenté hors compétition à Cannes en 1992 ?

###### Description

""" + DESC + "\n"


def ecrire(tmp, rel, texte):
    p = tmp / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(texte, encoding="utf-8")


def test_mesure_et_raisons():
    m = fp.mesure(PAUVRE, "Reservoir Dogs")
    assert m["questions"] == 1 and m["indices"] == 1 and m["score"] == 80 and not m["complete"]
    r = fp.raisons(m)
    assert any("1 question" in x for x in r) and any("description" in x for x in r) and any("1 indice" in x for x in r)
    assert fp.raisons(fp.mesure(COMPLETE, "Reservoir Dogs")) == []
    fuite = COMPLETE.replace("Quel premier long métrage", "Quel film, Reservoir Dogs,")
    assert any("contiennent le nom" in x for x in fp.raisons(fp.mesure(fuite, "Reservoir Dogs")))
    libre = COMPLETE.replace("---\n\n###### Questions", "---\nQuestion : En 1992, quel film…\n\n###### Questions")
    assert any("Question :" in x for x in fp.raisons(fp.mesure(libre, "Reservoir Dogs")))


def test_lister(tmp_path):
    ecrire(tmp_path, "data/Cinéma/Reservoir Dogs.md", PAUVRE)
    ecrire(tmp_path, "data/Cinéma/Pulp Fiction.md", PAUVRE.replace("culture_g_score: 80", "culture_g_score: 95"))
    ecrire(tmp_path, "data/Cinéma/Complète.md", COMPLETE)
    ecrire(tmp_path, "data/Cinéma/Déjà.md", PAUVRE.replace("revue_claude", "fiche_complete: 2026-12-20\nrevue_claude"))
    ecrire(tmp_path, "data/Listes/Liste.md", PAUVRE)
    l = fp.lister(str(tmp_path), 10)
    assert [f["nom"] for f in l] == ["Pulp Fiction", "Reservoir Dogs"]


def test_completer(tmp_path):
    os.chdir(tmp_path)
    ecrire(tmp_path, "data/Cinéma/Reservoir Dogs.md", COMPLETE)
    ecrire(tmp_path, "data/Cinéma/Pauvre.md", PAUVRE)
    assert fp.principal(["completer", "--date", "2026-12-23", "data/Cinéma/Reservoir Dogs.md", "data/Cinéma/Pauvre.md"]) == 1
    t = open("data/Cinéma/Reservoir Dogs.md", encoding="utf-8").read()
    fm = yaml.safe_load(t.split("---")[1])
    assert str(fm["fiche_complete"]) == "2026-12-23" and str(fm["revue_claude"]) == "2026-12-23"
    assert t.split("---", 2)[2] == COMPLETE.split("---", 2)[2]  # corps intact
    assert open("data/Cinéma/Pauvre.md", encoding="utf-8").read() == PAUVRE  # refusée : rien écrit
