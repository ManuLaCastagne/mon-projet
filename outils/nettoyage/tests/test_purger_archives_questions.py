import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import purger_archives_questions as P  # noqa: E402


def test_retire_seulement_la_section_archives_questions():
    t = ("---\nindice_1:\n  - X\n---\n###### Questions\n\nQuelle question ? <!-- score: 3 -->\n\n###### Description\n\nTexte [[Lien]].\n\n"
         "###### Archives questions\n\nVieille question [[Inutile]] ? <!-- cm003 archivée 2026-11-23 -->\n\nAutre ? <!-- cm003 remplacée -->\n\n"
         "###### Archives description\n\nAncienne description.\n")
    n, k = P.purger(t)
    assert k == 2
    assert "Archives questions" not in n and "Inutile" not in n
    assert "###### Questions\n\nQuelle question ? <!-- score: 3 -->" in n and "###### Description\n\nTexte [[Lien]]." in n
    assert "###### Archives description\n\nAncienne description.\n" in n and n.startswith("---\nindice_1:\n  - X\n---\n")


def test_section_en_fin_de_fiche_et_fiche_sans_archive():
    n, k = P.purger("###### Questions\n\nQ ?\n\n###### Archives questions\n\nA ?\n")
    assert (n, k) == ("###### Questions\n\nQ ?\n", 1)
    t = "###### Questions\n\nQ ?\n"
    assert P.purger(t) == (t, 0)


def test_ecriture(tmp_path):
    d = tmp_path / "data" / "Art"; d.mkdir(parents=True)
    (d / "A.md").write_text("###### Questions\n\nQ ?\n\n###### Archives questions\n\nA ?\n", encoding="utf-8")
    (d / "B.md").write_text("###### Questions\n\nQ ?\n", encoding="utf-8")
    assert P.main([str(tmp_path / "data")]) == 0 and "Archives" in (d / "A.md").read_text(encoding="utf-8")  # rapport seul
    P.main([str(tmp_path / "data"), "--ecrire"])
    assert (d / "A.md").read_text(encoding="utf-8") == "###### Questions\n\nQ ?\n"
