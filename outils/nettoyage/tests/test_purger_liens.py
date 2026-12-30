import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import purger_liens as P  # noqa: E402

CONNUS = {"première femme", "france", "os", "paris"}


def p(t):
    return P.purger_texte(t, CONNUS, Counter())


def test_gardes():
    for lien in ["[[1993]]", "[[79 après J.-C.]]", "[[1939-1945]]", "[[XIXe siècle]]", "[[19ᵉ siècle]]", "[[années 1960]]",
                 "[[12 Years a Slave]]", "[[7 d'Or]]", "[[37°2 le matin]]", "[[Fahrenheit 9/11]]", "[[Supports/Surfaces]]",
                 "[[première femme]]", "[[os]]", "[[océan Atlantique]]", "[[prix Nobel de la paix]]", "[[Teddy Daniels]]",
                 "[[Oscar de la meilleure actrice]]", "[[Jérémy Kapone]]", "[[années folles]]",
                 "[[l'entre-deux-guerres]]", "[[l'an 150]]", "[[époque préhistorique]]", "[[antiquité carthaginoise]]"]:
        assert p(f"Texte {lien}.") == f"Texte {lien}.", lien


def test_retires_ou_corriges():
    assert p("Né [[pape]] et [[cinéma|Cinéma]].") == "Né pape et Cinéma."
    assert p("Recette de [[570 millions de dollars]].") == "Recette de 570 millions de dollars."
    assert p("Vit en [[Géographie/Californie]] et [[Sport/Californie|en Californie]].") == "Vit en [[Californie]] et [[Californie|en Californie]]."
    assert p("Né en [[la France]], l'[[l'Italie]].") == "Né en la [[France]], l'l'[[Italie]]."
    assert p("Le [[18 juin 1940]] et en [[mai 1968]].") == "Le 18 juin [[1940]] et en mai [[1968]]."
    assert p("De [[la Renaissance]].") == "De la [[Renaissance]]."
    assert p("En [[été 2004]], la [[guerre de 1812]].") == "En été [[2004]], la guerre de [[1812]]."


def test_entete_intact():
    t = "---\nindice_1:\n  - \"[[pape]]\"\n---\n###### Questions\n\n[[pape]] ?\n"
    assert p(t) == "---\nindice_1:\n  - \"[[pape]]\"\n---\n###### Questions\n\npape ?\n"
