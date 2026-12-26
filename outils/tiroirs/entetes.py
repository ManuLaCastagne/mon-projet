#!/usr/bin/env python3
"""CM-100 — Tiroirs tirés des en-têtes des fiches (Mythologie, Animaux, Géographie), sans réseau et sans IA.

Les tiroirs CM-076 viennent de Wikidata (nationalité, naissance) : ils couvrent les personnes et les œuvres. Pour les
thèmes sans tiroir, l'en-tête des fiches suffit souvent :
  - Mythologie : les étiquettes (« Grèce », « Égypte », « Scandinavie », « Rome ») et les indices (« mythe grec »,
    « Asgard ») disent de quelle mythologie relève la fiche ;
  - Animaux : le premier indice donne en général le groupe (« Oiseau », « Chien », « Poisson », « Insecte ») ;
  - Géographie : les étiquettes de région française (« Occitanie ») et de pays (« Italie »).
Règles explicites, tiroirs d'au moins 5 fiches, statut « a_verifier » (affichés « en cours de vérification »).

Les fiches ne sont jamais modifiées. Un tiroir dont la note existe déjà n'est pas réécrit (on ne supprime rien) :
il est signalé dans le rapport. Usage :
    python3 outils/tiroirs/entetes.py            # rapport seul
    python3 outils/tiroirs/entetes.py --ecrire   # écrit les notes manquantes dans data/Listes
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

COFFRE = Path(__file__).resolve().parent.parent.parent / "data"
MIN = 5


def norm(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[_\s]+", " ", s).strip()


def entete(texte: str) -> dict:
    """En-tête YAML simple des fiches : listes « - valeur » sous une clé ; tolère « cle : » (espace avant les deux-points)."""
    m = re.match(r"---\n(.*?)\n---", texte, re.S)
    out, cle = {}, None
    if not m:
        return out
    for ligne in m.group(1).splitlines():
        k = re.match(r"^([\w-]+)\s*:\s*(.*)$", ligne)
        if k:
            cle, val = k.group(1), k.group(2).strip()
            out[cle] = [val.strip("\"'")] if val else []
        elif cle and re.match(r"^\s*-\s*", ligne):
            v = re.sub(r"^\s*-\s*", "", ligne).strip().strip("\"'")
            if v:
                out[cle].append(v)
    return out


def indices(e: dict) -> list[str]:
    return [v for k in sorted(e) if k.startswith("indice_") for v in e[k]]


# --- Règles -----------------------------------------------------------------------------------------------------------
MYTHO = [  # (tiroir, étiquettes, motifs dans les indices)
    ("Mythologie grecque", {"grece", "grece antique", "mythologie grecque", "troie", "ithaque", "crete", "colchide",
                            "phrygie", "thebes", "mycenes", "olympe", "argos", "sparte", "athenes"},
     r"\bmythe grec|\bmythologie grecque|\bdieu grec|\bdeesse grecque|\bheros grec|\bolympe\b"),
    ("Mythologie romaine", {"rome", "rome antique", "mythologie romaine"}, r"\brome antique|\bmythologie romaine|\bdieu romain|\bdeesse romaine"),
    ("Mythologie nordique", {"scandinavie", "nordique", "mythologie nordique", "asgard"}, r"\basgard\b|\bnordique|\bodin\b|\bthor\b|\bvalhalla"),
    ("Mythologie égyptienne", {"egypte", "egypte ancienne", "mythologie egyptienne"}, r"\begypte ancienne|\bmythologie egyptienne|\bdieu egyptien|\bdeesse egyptienne"),
]
ANIMAUX = [  # (tiroir, motif sur le premier indice)
    ("Oiseaux", r"^(oiseau|perroquet|rapace|psittacide|passereau|echassier|palmipede)"),
    ("Chiens", r"^chien"),
    ("Chevaux", r"^(cheval|poney)"),
    ("Poissons", r"^poisson"),
    ("Insectes", r"^(insecte|papillon|coleoptere)"),
    ("Reptiles", r"^(reptile|serpent|lezard|tortue|crocodil)"),
    ("Rongeurs", r"^rongeur"),
    ("Félins", r"^felin"),
    ("Singes et primates", r"^(singe|primate)"),
    ("Antilopes et cervidés", r"^(antilope|cervide|cerf)"),
    ("Crustacés", r"^crustace"),
]
REGIONS = ["Auvergne-Rhône-Alpes", "Bourgogne-Franche-Comté", "Bretagne", "Centre-Val de Loire", "Corse", "Grand Est",
           "Hauts-de-France", "Île-de-France", "Normandie", "Nouvelle-Aquitaine", "Occitanie", "Pays de la Loire",
           "Provence-Alpes-Côte d'Azur"]
PAYS = ["États-Unis", "Italie", "Espagne", "Royaume-Uni", "Allemagne", "Suisse", "Belgique", "Grèce", "Japon", "Chine",
        "Russie", "Canada", "Égypte", "Inde", "Portugal", "Maroc", "Mexique", "Brésil", "Australie", "Turquie"]


def classer(theme: str, nom: str, e: dict) -> list[str]:
    tags = {norm(t) for t in e.get("tags", [])}
    ind = [norm(v) for v in indices(e)]
    if theme == "Mythologie":
        return [t for t, et, mo in MYTHO if tags & et or any(re.search(mo, v) for v in ind)]
    if theme == "Animaux":
        prem = norm((e.get("indice_1") or [""])[0])
        return next(([t] for t, mo in ANIMAUX if re.search(mo, prem)), [])
    if theme == "Géographie":
        out = [f"France · {r}" for r in REGIONS if norm(r) in tags]
        out += [f"Géographie · {p}" for p in PAYS if norm(p) in tags]
        return out
    return []


def tiroirs(coffre: Path = COFFRE) -> dict[str, list[str]]:
    par = defaultdict(set)
    for theme in ("Mythologie", "Animaux", "Géographie"):
        for f in sorted((coffre / theme).glob("*.md")):
            for t in classer(theme, f.stem, entete(f.read_text(encoding="utf-8"))):
                par[t].add(f.stem)
    return {t: sorted(m, key=lambda s: norm(s)) for t, m in sorted(par.items()) if len(m) >= MIN}


def note(membres: list[str], jour: str) -> str:
    return ("---\ntiroir: oui\nstatut: a_verifier\nsource: entetes\ncreation: cm100\n"
            f"date: {jour}\n---\n\n" + "".join(f"- [[{m}]]\n" for m in membres))


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--ecrire", action="store_true", help="écrire les notes manquantes dans data/Listes")
    a.add_argument("--coffre", type=Path, default=COFFRE)
    o = a.parse_args(argv)
    t, listes, jour = tiroirs(o.coffre), o.coffre / "Listes", datetime.date.today().isoformat()
    total = len({m for v in t.values() for m in v})
    print(f"{len(t)} tiroirs, {total} fiches rangées")
    for nom, ms in t.items():
        p = listes / f"{nom}.md"
        etat = "existe déjà, non réécrit" if p.exists() else ("écrit" if o.ecrire else "à écrire")
        print(f"  {nom} : {len(ms)} fiches ({etat})")
        if o.ecrire and not p.exists():
            p.write_text(note(ms, jour), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
