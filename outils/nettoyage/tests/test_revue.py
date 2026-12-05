import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import revue as rv  # noqa: E402

FICHE = """---
tags:
  - Histoire
  - Certifié
culture_g_score: 72
---
![Image](https://upload.wikimedia.org/x.jpg)

###### Questions

Qui ? <!-- score: 3 -->
"""


def test_poser_ajoute_a_la_fin_de_l_entete_sans_rien_toucher():
    t = rv.poser(FICHE, "2026-12-05")
    assert rv.lire(t) == "2026-12-05"
    assert t.replace("\nrevue_claude: 2026-12-05", "") == FICHE
    assert t.split("---", 2)[2] == FICHE.split("---", 2)[2]


def test_poser_garde_la_date_la_plus_recente():
    t = rv.poser(FICHE, "2026-12-05")
    assert rv.poser(t, "2026-11-30") == t
    t2 = rv.poser(t, "2026-12-07")
    assert rv.lire(t2) == "2026-12-07" and t2.count("revue_claude") == 1


def test_valeur_vide_et_refus():
    t = FICHE.replace("culture_g_score: 72\n", "culture_g_score: 72\nrevue_claude:\n")
    assert rv.lire(rv.poser(t, "2026-12-05")) == "2026-12-05"
    with pytest.raises(ValueError):
        rv.poser(FICHE, "5/12/2026")
    with pytest.raises(ValueError):
        rv.poser("pas d'en-tête", "2026-12-05")
    assert rv.lire("pas d'en-tête") is None


def test_marquer(tmp_path):
    (tmp_path / "Histoire").mkdir()
    f = tmp_path / "Histoire" / "X.md"
    f.write_text(FICHE, encoding="utf-8")
    assert rv.marquer(str(tmp_path), ["Histoire/X.md", "Histoire/Absente.md"], "2026-12-05") == 1
    assert rv.marquer(str(tmp_path), ["Histoire/X.md"], "2026-12-05") == 0
    assert rv.lire(f.read_text(encoding="utf-8")) == "2026-12-05"
