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
        ("Géographie", "Trente", "---\n---\n###### Questions\n\nQuelle ville ?\n"),
        ("Géographie", "Indre", "---\n---\n###### Questions\n\nQuel département ?\n"),
        ("Géographie", "République Tchèque", "---\n---\n###### Questions\n\nQuel pays ?\n"),
        ("Géographie", "Tour Eiffel", "---\n---\n###### Questions\n\nQuel monument ?\n"),
        ("Architecture", "Tour Eiffel", "---\n---\n###### Questions\n\nQuel monument ?\n"),
        ("Listes", "quatre heures", "---\nliens: non\n---\n"),
    ]:
        (d / theme).mkdir(parents=True, exist_ok=True)
        (d / theme / f"{nom}.md").write_text(texte, encoding="utf-8")
    fac = {"Géographie/Beauce": {"nom": "Beauce", "nature": "lieu", "statut": "rattachée"},
           "Géographie/Rome": {"nom": "Rome", "nature": "lieu", "statut": "rattachée"},
           "Géographie/Eure-et-Loir": {"nom": "Eure-et-Loir", "nature": "lieu", "statut": "rattachée"},
           "Géographie/Trente": {"nom": "Trente", "nature": "lieu", "statut": "rattachée"},
           "Géographie/Indre": {"nom": "Indre", "nature": "lieu", "statut": "rattachée"},
           "x": {"nom": "x", "pays": ["République tchèque"]}}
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


def test_corrections_qa(tmp_path):
    """QA du 08/12/2026 : pas de morceau de nom composé, pas d'homonymes de dossiers, pays quelle que soit la casse."""
    d, fac = coffre(tmp_path)
    v = li.vocabulaire(str(d), fac)
    assert "Tour Eiffel" not in v["voc"] and "République Tchèque" not in v["voc"]
    t, posees = li.lier_fiche("---\n---\n###### Description\nLes Trente-six vues ; un château d'Indre-et-Loire ; la ville de Trente.\n", "Hokusai", v)
    assert posees == ["Trente"] and "[[Trente]]-six" not in t and "[[Indre]]" not in t


def test_corrections_qa_2(tmp_path):
    """QA n° 2 : titre entre guillemets, mot seul précédé d'un prénom, souverains homonymes."""
    d, fac = coffre(tmp_path)
    (d / "Histoire" / "Charles VI.md").write_text("---\n---\n###### Questions\n\nQuel roi ?\n", encoding="utf-8")
    (d / "Musique" ).mkdir()
    (d / "Musique" / "Beauce en fête.md").write_text("---\n---\n###### Questions\n\nQuelle chanson ?\n", encoding="utf-8")
    v = li.vocabulaire(str(d), fac)
    assert "Charles VI" not in v["voc"]
    t, posees = li.lier_fiche("---\n---\n###### Description\nIl chanta « Beauce en fête ce soir » avec Jean Beauce, puis « Beauce en fête » dans la Beauce.\n", "X", v)
    assert posees == ["Beauce en fête", "Beauce"]
    assert "« [[Beauce en fête]] »" in t and "Jean Beauce" in t and "dans la [[Beauce]]" in t


def test_lieu_qualifie_et_titre_homonyme(tmp_path):
    """PO du 10/12/2026 : « Sahara occidental » n'est pas le Sahara ; « Atlantic City » (film de Louis Malle) n'est pas la ville."""
    d, fac = coffre(tmp_path)
    (d / "Géographie" / "Atlantic City.md").write_text("---\n---\n###### Questions\n\nQuelle station balnéaire ?\n", encoding="utf-8")
    v = li.vocabulaire(str(d), fac)
    t, posees = li.lier_fiche("---\n---\n###### Description\nAu large de la Beauce occidentale ; Lion d'or pour « Atlantic City » ; un casino d'Atlantic City.\n", "X", v)
    assert "[[Beauce]] occidentale" not in t and "« Atlantic City »" in t and "d'[[Atlantic City]]" in t
    assert posees == ["Atlantic City"]


def test_expressions_figees(tmp_path):
    """QA du 10/12/2026 : « opéra de Pékin » est un genre théâtral, pas la ville."""
    d, fac = coffre(tmp_path)
    (d / "Géographie" / "Pékin.md").write_text("---\n---\n###### Questions\n\nQuelle capitale ?\n", encoding="utf-8")
    fac["Géographie/Pékin"] = {"nom": "Pékin", "nature": "lieu", "statut": "rattachée"}
    v = li.vocabulaire(str(d), fac)
    t, posees = li.lier_fiche("---\n---\n###### Description\nDeux acteurs d'opéra de Pékin, puis un voyage à Pékin.\n", "X", v)
    assert "opéra de Pékin" in t and "voyage à [[Pékin]]" in t and posees == ["Pékin"]
