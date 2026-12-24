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
    # CM-085 : une fiche courte est une fiche sans description, quel que soit son nombre de questions
    sans = PAUVRE.split("###### Description")[0]
    ecrire(tmp_path, "data/Cinéma/Reservoir Dogs.md", sans)
    ecrire(tmp_path, "data/Cinéma/Pulp Fiction.md", sans.replace("culture_g_score: 80", "culture_g_score: 95"))
    ecrire(tmp_path, "data/Cinéma/Une question.md", PAUVRE)  # 1 question mais une description : pas courte
    ecrire(tmp_path, "data/Cinéma/Complète.md", COMPLETE)
    ecrire(tmp_path, "data/Listes/Liste.md", sans)
    l = fp.lister(str(tmp_path), 10)
    assert [f["nom"] for f in l] == ["Pulp Fiction", "Reservoir Dogs"]


def test_a_verifier_et_verifiee(tmp_path):
    # CM-085 : 30 fiches décrites vérifiées par nuit ; jamais relues d'abord, puis score
    ecrire(tmp_path, "data/Cinéma/Jamais relue.md", PAUVRE.replace("revue_claude: 2026-12-08\n", ""))
    ecrire(tmp_path, "data/Cinéma/Relue ⭐.md", PAUVRE.replace("culture_g_score: 80", "culture_g_score: 99"))
    ecrire(tmp_path, "data/Cinéma/Déjà vérifiée.md", PAUVRE.replace("revue_claude", "donnees_verifiees: 2026-12-20\nrevue_claude"))
    ecrire(tmp_path, "data/Cinéma/Sans description.md", PAUVRE.split("###### Description")[0])
    noms = [f["nom"] for f in fp.a_verifier(str(tmp_path), 10)]
    assert noms[0] == "Jamais relue" and "Relue ⭐" in noms
    assert "Déjà vérifiée" not in noms and "Sans description" not in noms
    os.chdir(tmp_path)
    assert fp.principal(["verifiee", "--date", "2026-12-24", "data/Cinéma/Jamais relue.md", "data/Cinéma/Sans description.md"]) == 1
    t = open("data/Cinéma/Jamais relue.md", encoding="utf-8").read()
    assert str(yaml.safe_load(t.split("---")[1])["donnees_verifiees"]) == "2026-12-24"
    assert t.split("---", 2)[2] == PAUVRE.replace("revue_claude: 2026-12-08\n", "").split("---", 2)[2]  # corps intact
    assert "donnees_verifiees" not in open("data/Cinéma/Sans description.md", encoding="utf-8").read()
    assert "Jamais relue" not in [f["nom"] for f in fp.a_verifier(str(tmp_path), 10)]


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


def test_questions_tv_comptent():
    # CM-084 : cas Mannix — 2 questions dans la section, 1 question de jeu TV dans l'en-tête
    desc = "Série policière américaine diffusée sur CBS de 1967 à 1975, avec Mike Connors en détective privé. " * 5
    base = "###### Questions\n\nDans quelle série Mike Connors est-il détective ?\n\nQuelle série de CBS dure de 1967 à 1975 ?\n\n###### Description\n\n" + desc
    sans = fp.mesure("---\nculture_g_score: 47\n---\n" + base, "Mannix")
    assert sans["questions"] == 2 and any("question" in r for r in fp.raisons(sans))
    avec = fp.mesure("---\nquestions:\n - Dans quelle série Gail Fisher joue-t-elle Peggy Fair ?\nculture_g_score: 47\n---\n" + base, "Mannix")
    assert avec["questions"] == 3 and avec["questions_tv"] == 1
    # une question TV qui cite la réponse, ou déjà recopiée dans la section, ne compte pas
    cite = fp.mesure("---\nquestions:\n - Qui joue dans Mannix ?\n---\n" + base, "Mannix")
    dup = fp.mesure("---\nquestions:\n - Quelle série de CBS dure de 1967 à 1975 ?\n---\n" + base, "Mannix")
    assert cite["questions"] == 2 and dup["questions"] == 2
