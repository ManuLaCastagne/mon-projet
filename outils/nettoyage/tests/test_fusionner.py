import json
import os
import subprocess
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fusionner as fu  # noqa: E402

GARDEE = """---
tags: 
  - Cinéma
  - Années_1980
debut: 1955
fin: 
indice_1 : 
  - Spider-Man
indice_2 : 
indice_3 : 
  - The Lighthouse
culture_g_score: 64
revue_claude: 2026-11-24
---
![Image de Willem Dafoe](https://upload.wikimedia.org/a.jpg)

###### Questions

Quel acteur incarne Jésus dans [[La Dernière Tentation du Christ]] de [[Martin Scorsese]] (1988) ? <!-- score: 8 -->

Quel acteur joue le sergent Elias dans [[Platoon]] d'[[Oliver Stone]] (1986) ?

###### Description

[[Willem Dafoe]], acteur américain né en 1955, éàü.

###### Archives questions

Ancienne question gardée ? <!-- cm003 remplacée 2026-11-23 -->
"""

ABSORBEE = """---
tags: 
  - Cinéma
aliases:
  - W. Dafoe
debut: 1955
date:
  - 1955/07/22
indice_2 : 
  - acteur américain
indice_3 : 
  - Platoon
indice_4 : 
  - joue aussi Willem Dafoe jeune
culture_g_score: 60
revue_claude: 2026-12-16
creation: cm033
---
![Image de William Dafoe](https://upload.wikimedia.org/b.jpg)

###### Questions

Quel acteur incarne Jésus dans ''[[La Dernière Tentation du Christ (film)|La Dernière Tentation du Christ]]'' de [[Martin Scorsese]] (1988) ?

Quel acteur a cofondé la troupe [[The Wooster Group]] à New York en 1977 ?

Quel acteur, Willem Dafoe, joue dans Antichrist ?

###### Description

[[William Dafoe]] est né à [[Appleton]].

###### Archives questions

Vieille question de l'absorbée ? <!-- cm003 remplacée 2026-11-23 -->
"""


def test_fusion_contenu():
    t, r = fu.fusionner_textes(GARDEE, ABSORBEE, "Willem Dafoe", "William Dafoe", "2026-12-22", entete=True)
    fm = yaml.safe_load(t.split("---")[1])
    assert fm["aliases"] == ["William Dafoe", "W. Dafoe"]
    assert fm["indice_2"] == ["acteur américain"]  # vide : complété
    assert fm["indice_3"] == ["The Lighthouse"]  # rempli : jamais écrasé
    assert "indice_4" not in fm  # contient le nom gardé : pas repris
    assert fm["date"] == ["1955/07/22"] and fm["culture_g_score"] == 64 and str(fm["revue_claude"]) == "2026-11-24"
    assert "creation" not in fm  # marqueurs de l'absorbée non repris
    assert t.count("https://upload.wikimedia.org/a.jpg") == 1 and "b.jpg" not in t
    q = t.split("###### Questions")[1].split("######")[0]
    assert "<!-- score: 8 -->" in q and "Wooster Group" in q and q.count("Jésus") == 1
    arch = t.split("###### Archives questions")[1]
    assert "Ancienne question gardée" in arch and "Vieille question de l'absorbée" in arch
    assert "reprise de « William Dafoe », doublon -->" in arch and "contient le nom de la fiche -->" in arch
    assert r["description"] == "archivée" and "###### Archives description" in t and "[[William Dafoe]] est né" in t
    assert "éàü" in t and t.startswith("---\ntags: \n")
    assert [x[0] for x in r["questions_ajoutees"]] == [2]


def test_garder_ecarter_et_description_reprise():
    g = GARDEE.replace("[[Willem Dafoe]], acteur américain né en 1955, éàü.\n", "")
    t, r = fu.fusionner_textes(g, ABSORBEE, "Willem Dafoe", "William Dafoe", "2026-12-22", garder={1}, ecarter={2})
    q = t.split("###### Questions")[1].split("######")[0]
    assert q.count("Jésus") == 2 and "Wooster" not in q
    assert r["description"] == "reprise" and "[[William Dafoe]] est né" in t.split("###### Description")[1].split("######")[0]


def test_lien_vers_garde_le_texte_des_questions():
    assert fu.lien_vers("Q sur [[Ghostbusters]] ?", "Ghostbusters", "SOS Fantômes", "Cinéma", True) == "Q sur [[SOS Fantômes|Ghostbusters]] ?"
    assert fu.lien_vers("[[Ghostbusters|le film]] [[Cinéma/Ghostbusters]] [[Ghostbusters II]]", "Ghostbusters", "SOS Fantômes", "Cinéma", True) == \
        "[[SOS Fantômes|le film]] [[SOS Fantômes|Ghostbusters]] [[Ghostbusters II]]"
    assert fu.lien_vers("[[William Dafoe]]", "William Dafoe", "Willem Dafoe", "Cinéma", False) == "[[Willem Dafoe]]"
    assert fu.lien_vers("[[Tour Eiffel]] [[Histoire/Tour Eiffel]]", "Tour Eiffel", "Tour Eiffel", "Histoire", True) == "[[Tour Eiffel]] [[Tour Eiffel]]"


def test_bout_en_bout(tmp_path):
    os.chdir(tmp_path)
    subprocess.check_call(["git", "init", "-q"])
    os.makedirs("data/Cinéma")
    os.makedirs("data/Histoire")
    open("data/Cinéma/Willem Dafoe.md", "w", encoding="utf-8").write(GARDEE)
    open("data/Cinéma/William Dafoe.md", "w", encoding="utf-8").write(ABSORBEE)
    open("data/Histoire/Autre.md", "w", encoding="utf-8").write(
        "---\ntags:\n  - Histoire\n---\n\n###### Questions\n\nQui joue avec [[William Dafoe]] ?\n\n###### Description\n\nVoir [[William Dafoe]].\n\n###### Archives questions\n\nAvant [[William Dafoe]] ?\n")
    os.makedirs("outils/nettoyage")
    json.dump({"fiches": [{"de": "Cinéma/Willem Defoe", "vers": "Cinéma/William Dafoe", "motif": "renommage", "date": "2026-12-01"}], "questions": []},
              open(fu.RENOMMAGES, "w", encoding="utf-8"))
    subprocess.check_call(["git", "add", "-A"])
    assert fu.principal(["data/Cinéma/Willem Dafoe.md", "data/Cinéma/William Dafoe.md", "--orthographe", "--date", "2026-12-22"]) == 0
    assert not os.path.exists("data/Cinéma/William Dafoe.md") and os.path.exists("archives/fusions/Cinéma/William Dafoe.md")
    autre = open("data/Histoire/Autre.md", encoding="utf-8").read()
    assert "Qui joue avec [[Willem Dafoe|William Dafoe]] ?" in autre  # question : texte affiché inchangé
    assert "Voir [[Willem Dafoe]]." in autre  # description : orthographe corrigée
    assert "Avant [[William Dafoe]] ?" in autre  # archives : historique exact
    table = json.load(open(fu.RENOMMAGES, encoding="utf-8"))
    assert {(e["de"], e["vers"]) for e in table["fiches"]} == {("Cinéma/William Dafoe", "Cinéma/Willem Dafoe"), ("Cinéma/Willem Defoe", "Cinéma/Willem Dafoe")}
    yaml.safe_load(open("data/Cinéma/Willem Dafoe.md", encoding="utf-8").read().split("---")[1])


def test_nom_final(tmp_path):
    os.chdir(tmp_path)
    subprocess.check_call(["git", "init", "-q"])
    os.makedirs("data/Sport")
    os.makedirs("data/Cinéma")
    open("data/Sport/Shaquille O'Neil.md", "w", encoding="utf-8").write("---\ntags:\n  - Sport\n---\n![Image de Shaquille O'Neil](https://x/a.jpg)\n\n###### Questions\n\nQuel pivot des Lakers ?\n\n###### Description\n\nPivot.\n")
    open("data/Cinéma/Shaquille O'Neal.md", "w", encoding="utf-8").write("---\ntags:\n  - Cinéma\n---\n\n###### Questions\n\nQuel joueur joue dans Kazaam ?\n")
    open("data/Sport/Lakers.md", "w", encoding="utf-8").write("---\ntags:\n  - Sport\n---\n\n###### Questions\n\nQuelle équipe de [[Shaquille O'Neil]] ?\n\n###### Description\n\nAvec [[Shaquille O'Neal]] et [[Shaquille O'Neil]].\n")
    subprocess.check_call(["git", "add", "-A"])
    assert fu.principal(["data/Sport/Shaquille O'Neil.md", "data/Cinéma/Shaquille O'Neal.md", "--nom", "Shaquille O'Neal", "--orthographe", "--date", "2026-12-22"]) == 0
    t = open("data/Sport/Shaquille O'Neal.md", encoding="utf-8").read()
    fm = yaml.safe_load(t.split("---")[1])
    assert fm["aliases"] == ["Shaquille O'Neil"] and "![Image de Shaquille O'Neal]" in t and "Kazaam" in t
    l = open("data/Sport/Lakers.md", encoding="utf-8").read()
    assert "Quelle équipe de [[Shaquille O'Neal|Shaquille O'Neil]] ?" in l and "Avec [[Shaquille O'Neal]] et [[Shaquille O'Neal]]." in l
    table = json.load(open(fu.RENOMMAGES, encoding="utf-8"))
    assert {(e["de"], e["vers"]) for e in table["fiches"]} == {("Cinéma/Shaquille O'Neal", "Sport/Shaquille O'Neal"), ("Sport/Shaquille O'Neil", "Sport/Shaquille O'Neal")}


def test_fiche_sans_entete():
    t, r = fu.fusionner_textes("Texte libre sans en-tête.\n", ABSORBEE, "Willem Dafoe", "William Dafoe", "2026-12-22")
    fm = yaml.safe_load(t.split("---")[1])
    assert fm["aliases"] == ["William Dafoe", "W. Dafoe"] and "Texte libre sans en-tête." in t
    t2, _ = fu.fusionner_textes(GARDEE, "Coquille sans en-tête\n", "Willem Dafoe", "Coquille", "2026-12-22")
    assert yaml.safe_load(t2.split("---")[1])["aliases"] == ["Coquille"]


def test_par_defaut_ni_entete_ni_image_et_questions_libres():
    g = GARDEE.replace("![Image de Willem Dafoe](https://upload.wikimedia.org/a.jpg)\n", "").replace("[[Willem Dafoe]], acteur américain né en 1955, éàü.\n", "")
    a = ABSORBEE.replace("###### Questions", "Question : Quel acteur joue dans [[Antichrist]] de Lars von Trier ?\n\n###### Questions")
    t, r = fu.fusionner_textes(g, a, "Willem Dafoe", "William Dafoe", "2026-12-22", archiver_description=True)
    fm = yaml.safe_load(t.split("---")[1])
    assert fm["indice_2"] is None and "date" not in fm and "b.jpg" not in t  # en-tête et image non repris par défaut
    assert "Quel acteur joue dans [[Antichrist]] de Lars von Trier ?" in t.split("###### Questions")[1].split("######")[0]
    assert r["description"] == "archivée" and not t.split("###### Description")[1].split("######")[0].strip()


def test_pas_d_alias_pour_une_copie_numerotee():
    t, r = fu.fusionner_textes(GARDEE, ABSORBEE.replace("aliases:\n  - W. Dafoe\n", ""), "Willem Dafoe", "Willem Dafoe 1", "2026-12-22")
    assert r["alias"] == [] and "aliases" not in yaml.safe_load(t.split("---")[1])
