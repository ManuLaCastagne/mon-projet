"""CM-063 — Actualité : repère les fiches candidates à la propriété `actualite: AAAA`.

Une fiche est « d'actualité » pendant 2 ans : l'année de l'événement et la suivante (décision du PO du 15/12/2026).
L'application lit `actualite` ; ce script ne modifie rien, il liste seulement les candidates pour la nuit :
fiches dont une question cite l'année en cours ou la précédente, et qui n'ont pas encore la propriété.

    python3 outils/nettoyage/actualite.py candidats data [--annee 2026]
"""
import argparse
import datetime
import os
import re

ACTU = re.compile(r"^actualite[ \t]*:[ \t]*['\"]?(\d{4})", re.M)
QUESTIONS = re.compile(r"###### Questions\s*\n(.*?)(?=\n######|\Z)", re.S)


def annees_citees(questions: str) -> list:
    """Années à 4 chiffres citées dans les questions, hors dates (2026-12-10, 10/12/2026) et commentaires HTML."""
    texte = re.sub(r"<!--.*?-->", "", questions, flags=re.S)
    return [int(a) for a in re.findall(r"(?<![\d/-])((?:19|20)\d\d)(?![\d/-])", texte)]


def candidates(data: str, annee: int) -> list:
    """[(année la plus récente citée, chemin relatif)] des fiches sans `actualite` qui citent annee-1 ou annee."""
    out = []
    for rac, _, fichiers in os.walk(data):
        if os.path.relpath(rac, data).split(os.sep)[0] == "Listes":
            continue
        for nom in fichiers:
            if not nom.endswith(".md"):
                continue
            chemin = os.path.join(rac, nom)
            texte = open(chemin, encoding="utf-8").read()
            parts = texte.split("---", 2)
            entete, corps = (parts[1], parts[2]) if texte.startswith("---") and len(parts) > 2 else ("", texte)
            if ACTU.search(entete):
                continue
            q = QUESTIONS.search(corps)
            recentes = [a for a in annees_citees(q.group(1) if q else "") if annee - 1 <= a <= annee]
            if recentes:
                out.append((max(recentes), os.path.relpath(chemin, data)))
    return sorted(out, key=lambda x: (-x[0], x[1]))


def principal(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("commande", choices=["candidats"])
    p.add_argument("data")
    p.add_argument("--annee", type=int, default=datetime.date.today().year)
    a = p.parse_args(argv)
    liste = candidates(a.data, a.annee)
    for an, chemin in liste:
        print(f"{an}\t{chemin}")
    print(f"{len(liste)} fiches candidates à `actualite` ({a.annee - 1}-{a.annee})")
    return liste


if __name__ == "__main__":
    principal()
