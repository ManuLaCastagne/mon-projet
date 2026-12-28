import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import migrer as M  # noqa: E402


def test_type_de():
    assert M.type_de([["", []]]) == "concept"
    assert M.type_de([["1957 · 6 États", [["France", ""]]], ["1973 · 9 États", [["Irlande", ""]]]]) == "chronologie"
    assert M.type_de([["Crâne", [["Frontal", ""]]], ["Thorax", [["Sternum", ""]]]]) == "catalogue"


def test_note_canonique_conserve_tout_le_texte():
    orig = "---\nculture_g_score: 80\n---\n# Les arts\n\n1. [[Architecture]]\n2. [[Sculpture]] (ronde-bosse)\nTexte libre.\n"
    t = M.note_canonique(orig, [["", [["Architecture", ""], ["Sculpture", "(ronde-bosse)"]]]], "catalogue")
    assert t.startswith("---\nculture_g_score: 80\ntiroir: oui\ntype: catalogue\nmigration: cm106\n---\n\n# Les arts\n")
    assert "- [[Architecture]]\n- [[Sculpture]] : (ronde-bosse)\n" in t
    assert t.index("###### Notes") > t.index("- [[Sculpture]]")
    assert "1. [[Architecture]]\n2. [[Sculpture]] (ronde-bosse)\nTexte libre." in t  # texte d'origine intact sous Notes


def test_aide_memoire_tiroir_non():
    assert M.avec_tiroir_non("Phrase [[A]] et [[B]].\n") == "---\ntiroir: non\n---\nPhrase [[A]] et [[B]].\n"
    assert M.avec_tiroir_non("---\ntags:\n  - x\n---\ncorps\n") == "---\ntags:\n  - x\ntiroir: non\n---\ncorps\n"
    deja = "---\ntiroir: non\n---\nx\n"
    assert M.avec_tiroir_non(deja) == deja
