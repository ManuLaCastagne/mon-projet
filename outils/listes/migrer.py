#!/usr/bin/env python3
"""CM-106 — Migration des notes de liste vers le format canonique (décision d'architecture du PO du 27/12/2026).

Chaque note de `data/Listes` sans `type:` et qui n'est pas un tiroir généré (`tiroir: oui`) est réécrite ainsi :
    ---
    (en-tête d'origine conservé)
    tiroir: oui
    type: catalogue | chronologie | concept
    migration: cm106
    ---
    # Titre d'origine (s'il y en avait un)
    ## Section
    - [[Membre]] : annotation
    ###### Notes
    (tout le texte d'origine, intact)
Les membres, sections et annotations sont exactement ceux que le build culture-max lisait déjà (heuristiques CM-055/059/103) :
la migration ne change pas les tiroirs, elle rend leur contenu explicite et vérifiable. Rien n'est supprimé : le texte d'origine
est recopié sous « ###### Notes », où le build ne lit plus de membres.
Les notes « Moyens mnémotechniques » reçoivent `tiroir: non` (elles restent des notes Obsidian). Les notes que le build
n'utilisait pas comme tiroir (moins de 3 membres) ne sont pas touchées.

Usage (outil ponctuel ; il s'appuie sur le lecteur de listes de culture-max) :
    python3 outils/listes/migrer.py --construire ../culture-max/scripts            # rapport seul
    python3 outils/listes/migrer.py --construire ../culture-max/scripts --ecrire   # réécrit les notes
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import shutil
import sys
import tempfile
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent.parent / "data"


def charger_construire(dossier: Path):
    spec = importlib.util.spec_from_file_location("construire", dossier / "construire.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def separer(texte: str) -> tuple[list[str], str]:
    """(lignes de l'en-tête, corps)."""
    if texte.startswith("---\n") and "\n---" in texte[3:]:
        fin = texte.index("\n---", 3)
        return texte[4:fin].split("\n"), texte[fin + 4:].lstrip("\n")
    return [], texte


def type_de(groupes: list) -> str:
    if not any(g[1] for g in groupes):
        return "concept"
    titres = [g[0] for g in groupes]
    if len(titres) >= 2 and all(re.match(r"^\d{3,4}\b", t) for t in titres):
        return "chronologie"
    return "catalogue"


def note_canonique(texte: str, groupes: list, typ: str) -> str:
    entete, corps = separer(texte)
    entete = [l for l in entete if not re.match(r"^(tiroir|type|migration)\s*:", l)] + ["tiroir: oui", f"type: {typ}", "migration: cm106"]
    lignes = corps.split("\n")
    titre = ""
    premier = next((i for i, l in enumerate(lignes) if l.strip()), None)
    if premier is not None and re.match(r"^#\s", lignes[premier].strip()):
        titre = lignes[premier].strip()
        lignes = lignes[:premier] + lignes[premier + 1:]
    out = ["---", *entete, "---", ""]
    if titre:
        out += [titre, ""]
    for nom, membres in groupes:
        if not membres:
            continue
        if nom:
            out += [f"## {nom}", ""]
        out += [f"- [[{m}]]" + (f" : {a}" if a else "") for m, a in membres] + [""]
    reste = "\n".join(lignes).strip("\n")
    if reste.strip():
        out += ["###### Notes", "", reste, ""]
    return "\n".join(out)


def avec_tiroir_non(texte: str) -> str:
    entete, corps = separer(texte)
    if any(re.match(r"^tiroir\s*:", l) for l in entete):
        return texte
    return "\n".join(["---", *entete, "tiroir: non", "---", ""]) + corps


def migrer(data: Path, C) -> tuple[dict[str, str], list[str], list[str]]:
    """→ ({chemin relatif: nouveau texte}, notes non touchées, anomalies)."""
    listes = {l["n"]: l for l in C.lire_listes(str(data))}
    nouveaux, intactes, anomalies = {}, [], []
    for p in sorted((data / "Listes").glob("*.md")):
        texte = p.read_text(encoding="utf-8")
        entete = "\n".join(separer(texte)[0])
        if re.search(r"^tiroir\s*:\s*['\"]?(oui|true|yes|non|false|no)\b", entete, re.M | re.I) or re.search(r"^type\s*:", entete, re.M):
            continue
        if "mnémotechnique" in p.stem.lower():
            nouveaux[p.name] = avec_tiroir_non(texte)
        elif p.stem in listes:
            g = listes[p.stem]["g"]
            nouveaux[p.name] = note_canonique(texte, g, type_de(g))
        else:
            intactes.append(p.stem)
    # Vérification : relire le coffre migré ; chaque note doit donner exactement les mêmes sections, membres et annotations.
    with tempfile.TemporaryDirectory() as tmp:
        copie = Path(tmp) / "data"
        shutil.copytree(data, copie)
        for nom, t in nouveaux.items():
            (copie / "Listes" / nom).write_text(t, encoding="utf-8")
        apres = {l["n"]: l for l in C.lire_listes(str(copie))}
        non_lues = dict(C.NON_LUES)
    for nom in nouveaux:
        n = nom[:-3]
        if "mnémotechnique" in n.lower():
            if n in apres:
                anomalies.append(f"{n} : encore un tiroir")
            continue
        avant = [[t, m] for t, m in listes[n]["g"] if m]
        if n not in apres or apres[n]["g"] != avant or apres[n]["q"] != listes[n]["q"]:
            anomalies.append(f"{n} : contenu différent après migration")
        if n in non_lues:
            anomalies.append(f"{n} : {len(non_lues[n])} lignes hors grammaire")
    return nouveaux, intactes, anomalies


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--construire", type=Path, required=True, help="dossier scripts/ de culture-max")
    a.add_argument("--data", type=Path, default=DATA)
    a.add_argument("--ecrire", action="store_true")
    o = a.parse_args(argv)
    C = charger_construire(o.construire)
    nouveaux, intactes, anomalies = migrer(o.data, C)
    types = {}
    for nom, t in nouveaux.items():
        m = re.search(r"^type: (\w+)|^tiroir: non", t, re.M)
        k = m.group(1) if m and m.group(1) else "tiroir: non"
        types[k] = types.get(k, 0) + 1
    print(f"{len(nouveaux)} notes migrées {types} ; {len(intactes)} non touchées : {', '.join(intactes)}")
    for x in anomalies:
        print("  ANOMALIE", x)
    if anomalies:
        print("Rien n'est écrit tant qu'il reste une anomalie.")
        return 1
    if o.ecrire:
        for nom, t in nouveaux.items():
            (o.data / "Listes" / nom).write_text(t, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
