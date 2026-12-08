import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import liens as li  # noqa: E402


def coffre(tmp_path):
    d = tmp_path / "data"
    for theme, nom, texte in [
        ("Architecture", "Cathédrale de Chartres", "---\ntags:\n  - Gothique\n---\n###### Questions\n\nQuel sanctuaire de la Beauce, chef-d'œuvre de Jehan de Beauce, est en Eure-et-Loir au XVIe siècle ?\n\nQuelle cathédrale de Chartres… ?\n\n###### Description\nLa Cathédrale de Chartres domine la Beauce. Jehan de Beauce y travailla, comme à Rome.\n"),
        ("Géographie", "Beauce", "---\n---\n###### Questions\n\nQuelle plaine ?\n"),
        ("Géographie", "Eure-et-Loir", "---\n---\n###### Questions\n\nQuel département ?\n"),
        ("Géographie", "Rome", "---\n---\n###### Questions\n\nQuelle ville ?\n"),
        ("Art", "Jehan de Beauce", "---\n---\n###### Questions\n\nQuel architecte passa par Rome ?\n"),
        ("Histoire", "XVIe siècle", "---\n---\n###### Questions\n\nQuel siècle ?\n"),
        ("Cinéma", "Le Prénom", "---\n---\n###### Questions\n\nQuel film ?\n"),
        ("Histoire", "Valentina Terechkova", "---\n---\n###### Questions\n\nQui fut la première femme dans l'espace, et la [[première femme]] cosmonaute ?\n\nLe prénom de la Première femme dans l'espace ?\n"),
        ("Listes", "première femme", ""),
        ("Listes", "quatre heures", "---\nliens: non\n---\n"),
    ]:
        (d / theme).mkdir(parents=True, exist_ok=True)
        (d / theme / f"{nom}.md").write_text(texte, encoding="utf-8")
    fac = {"Géographie/Beauce": {"nom": "Beauce", "nature": "lieu"}, "Géographie/Rome": {"nom": "Rome", "nature": "lieu"},
           "Géographie/Eure-et-Loir": {"nom": "Eure-et-Loir", "nature": "lieu"}, "x": {"nom": "x", "pays": ["France"]}}
    return d, fac


def test_liens_poses_et_dimensions(tmp_path, monkeypatch):
    d, fac = coffre(tmp_path)
    monkeypatch.setattr(li, "SEUIL_DIMENSION", 2)  # Rome, citée par 2 fiches, devient une dimension
    v = li.vocabulaire(str(d), fac)
    assert "Beauce" in v["voc"] and "Jehan de Beauce" in v["voc"] and "Eure-et-Loir" in v["voc"] and "première femme" in v["voc"]
    assert "XVIe siècle" not in v["voc"] and "Rome" not in v["voc"] and "Le Prénom" not in v["voc"] and "quatre heures" not in v["voc"]
    p = d / "Architecture" / "Cathédrale de Chartres.md"
    t, posees = li.lier_fiche(p.read_text(encoding="utf-8"), "Cathédrale de Chartres", v)
    q1 = t.split("###### Questions")[1].split("\n")[2]
    assert q1 == "Quel sanctuaire de la [[Beauce]], chef-d'œuvre de [[Jehan de Beauce]], est en [[Eure-et-Loir]] au XVIe siècle ?"
    desc = t.split("###### Description")[1]
    assert "La Cathédrale de Chartres domine la [[Beauce]]." in desc and "[[Jehan de Beauce]] y travailla, comme à Rome." in desc
    assert desc.count("[[Beauce]]") == 1 and li._texte_seul(t) == p.read_text(encoding="utf-8")


def test_concept_de_liste_et_deja_lie(tmp_path):
    d, fac = coffre(tmp_path)
    v = li.vocabulaire(str(d), fac)
    p = d / "Histoire" / "Valentina Terechkova.md"
    t, posees = li.lier_fiche(p.read_text(encoding="utf-8"), "Valentina Terechkova", v)
    lignes = t.split("###### Questions")[1].split("\n")
    assert lignes[2] == "Qui fut la première femme dans l'espace, et la [[première femme]] cosmonaute ?"  # déjà lié : rien
    assert lignes[4] == "Le prénom de la [[première femme|Première femme]] dans l'espace ?"


def test_mot_seul_en_debut_de_phrase_non_lie(tmp_path):
    d, fac = coffre(tmp_path)
    v = li.vocabulaire(str(d), fac)
    t, posees = li.lier_fiche("---\n---\n###### Description\nBeauce est une plaine. On cultive la Beauce.\n", "Blé", v)
    assert t.endswith("Beauce est une plaine. On cultive la [[Beauce]].\n") and posees == ["Beauce"]
