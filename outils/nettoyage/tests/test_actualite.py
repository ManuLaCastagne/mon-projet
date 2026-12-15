import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import actualite as ac  # noqa: E402


def ecrire(d, chemin, texte):
    p = d / chemin; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(texte, encoding="utf-8")


def test_candidates(tmp_path):
    d = tmp_path / "data"
    ecrire(d, "Sport/Milan-Cortina 2026.md", "---\ntags:\n  - Sport\n---\n###### Questions\n\nQuelle ville accueille les Jeux en 2026 ?\n")
    ecrire(d, "Sport/Déjà.md", "---\nactualite: 2026\n---\n###### Questions\n\nQui gagne en 2026 ?\n")
    ecrire(d, "Histoire/Ancien.md", "---\n---\n###### Questions\n\nQue se passe-t-il en 2019 ?\n<!-- revu le 2026-12-10 -->\n")
    ecrire(d, "Musique/Date.md", "---\n---\n###### Questions\n\nRevue le 10/12/2026 ?\n###### Description\nEn 2025, rien.\n")
    ecrire(d, "Cinéma/Récent.md", "---\n---\n###### Questions\n\nQuel film de 2025, sorti avant 2024 en Corée ?\n")
    ecrire(d, "Listes/Prix 2026.md", "---\n---\n###### Questions\n\nEn 2026 ?\n")
    assert ac.candidates(str(d), 2026) == [(2026, os.path.join("Sport", "Milan-Cortina 2026.md")), (2025, os.path.join("Cinéma", "Récent.md"))]
    assert ac.annees_citees("en 2026-12-10, le 10/12/2026, en 1998 et en 2025 <!-- 2024 -->") == [1998, 2025]
