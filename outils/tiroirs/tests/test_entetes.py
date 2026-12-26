import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import entetes as E  # noqa: E402


def fiche(d, theme, nom, texte):
    (d / theme).mkdir(parents=True, exist_ok=True)
    (d / theme / f"{nom}.md").write_text(texte, encoding="utf-8")


def test_entete_tolere_espace_avant_deux_points_et_listes():
    e = E.entete("---\ntags: \n  - Animaux\nindice_1 : \n  - Poisson\nindice_2:\n  - Alevinus\nculture_g_score: 53\n---\ncorps")
    assert e["tags"] == ["Animaux"] and e["indice_1"] == ["Poisson"] and E.indices(e) == ["Poisson", "Alevinus"]


def test_regles_mythologie_animaux_geographie():
    assert E.classer("Mythologie", "Amalthée", {"tags": ["Mythologie", "Grèce"]}) == ["Mythologie grecque"]
    assert E.classer("Mythologie", "Frigg", {"tags": ["Mythologie"], "indice_1": ["Asgard"]}) == ["Mythologie nordique"]
    assert E.classer("Mythologie", "X", {"tags": ["Mythologie", "Grèce_antique", "Rome"]}) == ["Mythologie grecque", "Mythologie romaine"]
    assert E.classer("Animaux", "Alevin", {"indice_1": ["Poisson"]}) == ["Poissons"]
    assert E.classer("Animaux", "Beagle", {"indice_1": ["Chien de chasse"]}) == ["Chiens"]
    assert E.classer("Animaux", "Ours", {"indice_1": ["Mammifère"]}) == []  # trop vague : pas de tiroir
    assert E.classer("Géographie", "Carcassonne", {"tags": ["Géographie", "France", "Occitanie"]}) == ["France · Occitanie"]
    assert E.classer("Géographie", "Turin", {"tags": ["Italie"]}) == ["Géographie · Italie"]
    assert E.classer("Géographie", "Lyon", {"tags": ["Auvergne-Rhône-Alpes"]}) == ["France · Auvergne-Rhône-Alpes"]


def test_minimum_et_note_sans_reecriture(tmp_path):
    for i in range(5):
        fiche(tmp_path, "Animaux", f"Poisson {i}", "---\nindice_1:\n  - Poisson\n---\n")
    for i in range(4):
        fiche(tmp_path, "Animaux", f"Félin {i}", "---\nindice_1:\n  - Félin\n---\n")
    t = E.tiroirs(tmp_path)
    assert list(t) == ["Poissons"] and len(t["Poissons"]) == 5  # les félins (4) n'atteignent pas le minimum
    (tmp_path / "Listes").mkdir()
    (tmp_path / "Listes" / "Poissons.md").write_text("ma note", encoding="utf-8")
    E.main(["--ecrire", "--coffre", str(tmp_path)])
    assert (tmp_path / "Listes" / "Poissons.md").read_text(encoding="utf-8") == "ma note"  # jamais réécrite
    n = E.note(["A", "B"], "2026-12-26")
    assert n.startswith("---\ntiroir: oui\nstatut: a_verifier\n") and "- [[A]]\n- [[B]]\n" in n
