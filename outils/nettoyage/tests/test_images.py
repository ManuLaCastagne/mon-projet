import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import images  # noqa: E402

AVEC = "---\ntags:\n  - Cinéma\n---\n![Image de Le Mépris](https://upload.wikimedia.org/wikipedia/commons/a/ad/Le_M%C3%A9pris.png)\n\n###### Questions\n\nQ ?\n"
SANS = "---\ntags:\n  - Cinéma\n---\n\n###### Questions\n\nQ ?\n"


def test_url_identique_aux_fiches_existantes():
    # Forme relevée dans le coffre : Le_Mépris.png → a/ad, accents et apostrophes encodés.
    assert images.url_originale("Le_Mépris.png") == "https://upload.wikimedia.org/wikipedia/commons/a/ad/Le_M%C3%A9pris.png"
    assert images.url_originale("Le Mépris.png") == images.url_originale("Le_M%C3%A9pris.png")


def test_nom_choisi():
    assert images.nom_choisi("choix : File:Victor_Hugo_1876.jpg") == "Victor_Hugo_1876.jpg"
    assert images.nom_choisi("précision : x — choix : Fichier:Paris vue.png") == "Paris_vue.png"
    assert images.nom_choisi("précision : René Haby") is None


def test_remplacement_archive_l_ancienne():
    t = images.poser_image_choisie(AVEC, "Le Mépris", "Autre.jpg")
    assert f"![Image de Le Mépris]({images.url_originale('Autre.jpg')})\n<!-- image remplacée (cm037, choix du PO) : https://upload.wikimedia.org/wikipedia/commons/a/ad/Le_M%C3%A9pris.png -->" in t
    assert t.count("###### Questions") == 1 and "Q ?" in t


def test_ajout_si_aucune_image():
    t = images.poser_image_choisie(SANS, "Suits", "Suits_logo.png")
    assert t.startswith("---\ntags:\n  - Cinéma\n---\n![Image de Suits](https://upload.wikimedia.org/wikipedia/commons/")
    assert t.endswith("\n\n###### Questions\n\nQ ?\n")


def test_image_collee_remplacee_par_le_choix_du_po():
    """CM-058 : l'image collée dans Obsidian est mise en commentaire, la choisie posée ; rien n'est supprimé."""
    t = "---\ntags:\n  - Cinéma\n---\n![[Pasted image 20261206173312.png]]\n###### Questions\n\nQuel film ?\n"
    n = images.poser_image_choisie(t, "Scream", "Scream_poster.jpg")
    assert "<!-- image remplacée (cm058, choix du PO) : ![[Pasted image 20261206173312.png]] -->" in n
    assert "![Image de Scream](https://upload.wikimedia.org/wikipedia/commons/" in n and "Scream_poster.jpg)" in n
    assert n.count("![[Pasted image") == 1 and n.endswith("###### Questions\n\nQuel film ?\n")
    # une image collée après les questions n'est pas touchée
    t2 = "---\n---\n###### Questions\n\nQ ?\n![[Pasted image 1.png]]\n"
    assert "![[Pasted image 1.png]]\n" in images.poser_image_choisie(t2, "X", "X.jpg").split("-->")[-1]
