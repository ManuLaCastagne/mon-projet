import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import proposer as pr  # noqa: E402


def fiche(tmp, rel, questions=1, tags=()):
    p = tmp / "data" / (rel + ".md")
    p.parent.mkdir(parents=True, exist_ok=True)
    t = "".join(f"  - {x}\n" for x in tags)
    q = "".join(f"\nQuestion {i} ?\n" for i in range(questions))
    p.write_text(f"---\ntags:\n{t}---\n\n###### Questions\n{q}\n###### Description\n\nTexte.\n", encoding="utf-8")


def test_proposer_et_ecrire(tmp_path):
    fac = {}
    for i in range(9):
        fiche(tmp_path, f"Littérature/Auteur {i}")
        fac[f"Littérature/Auteur {i}"] = {"statut": "rattachée", "metier_principal": ["écrivain"], "nationalites": ["Russie"]}
    fiche(tmp_path, "Littérature/Sans question", questions=0)
    fac["Littérature/Sans question"] = {"statut": "rattachée", "metier_principal": ["écrivain"], "nationalites": ["Russie"]}
    fiche(tmp_path, "Littérature/À trancher")
    fac["Littérature/À trancher"] = {"statut": "à trancher", "metier_principal": ["écrivain"], "nationalites": ["Russie"]}
    for i in range(8):
        fiche(tmp_path, f"Cinéma/Film {i}", tags=["Années_1980"])
        fac[f"Cinéma/Film {i}"] = {"statut": "rattachée", "nature": "film", "annee": 1984}
    os.makedirs(tmp_path / "outils" / "facettes" / "resultats")
    json.dump(fac, open(tmp_path / "outils" / "facettes" / "resultats" / "facettes_coffre.json", "w", encoding="utf-8"), ensure_ascii=False)
    os.makedirs(tmp_path / "data" / "Listes")
    props = pr.proposer(str(tmp_path))
    noms = {o["nom"]: o for o in props}
    assert set(noms) == {"Écrivains russes", "Films des années 1980"}
    assert len(noms["Écrivains russes"]["membres"]) == 9  # ni la fiche sans question, ni celle « à trancher »
    assert noms["Films des années 1980"]["sources"] == ["tags", "wikidata"]  # même tiroir par les deux sources : réuni
    assert "Écrivains russes" in pr.rapport(props)
    faits = pr.ecrire(str(tmp_path), props, [noms["Écrivains russes"]["id"]], "2026-12-22")
    t = open(faits[0], encoding="utf-8").read()
    assert t.startswith("---\ntiroir: oui\nstatut: a_verifier\n") and "- [[Auteur 0]]\n" in t and t.count("[[") == 9


def test_siecle():
    assert pr.siecle(1899) == "XIXe" and pr.siecle("1900-05-01") == "XIXe" and pr.siecle(1901) == "XXe" and pr.siecle(None) is None


def test_nature_incoherente_et_homonyme(tmp_path):
    fac = {}
    for i in range(8):
        fiche(tmp_path, f"Cinéma/Film {i}", tags=["Années_1980"])
        fac[f"Cinéma/Film {i}"] = {"statut": "rattachée", "nature": "film", "annee": 1984}
    fiche(tmp_path, "Sport/Footballeur", tags=["Années_1980"])
    fac["Sport/Footballeur"] = {"statut": "rattachée", "nature": "film", "annee": 1984}  # rattachement par le nom, faux
    fiche(tmp_path, "Littérature/Film 0")  # homonyme d'un membre
    os.makedirs(tmp_path / "outils" / "facettes" / "resultats")
    json.dump(fac, open(tmp_path / "outils" / "facettes" / "resultats" / "facettes_coffre.json", "w", encoding="utf-8"), ensure_ascii=False)
    os.makedirs(tmp_path / "data" / "Listes")
    props = pr.proposer(str(tmp_path))
    films = next(o for o in props if o["nom"] == "Films des années 1980")
    assert "Sport/Footballeur" not in films["membres"] and len(films["membres"]) == 8
    t = open(pr.ecrire(str(tmp_path), props, [films["id"]], "2026-12-22")[0], encoding="utf-8").read()
    assert "- [[Cinéma/Film 0]]\n" in t and "- [[Film 1]]\n" in t
