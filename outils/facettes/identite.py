#!/usr/bin/env python3
"""CM-078 — Fiche d'identité : propriétés d'en-tête tirées des facettes Wikidata (décision du PO du 23/12/2026).

Le PO veut, dans l'en-tête des fiches (visible dans Obsidian), de quoi situer chaque concept : pour une personne,
sa nationalité, son métier et son lieu de naissance ; pour une œuvre, son auteur ou son réalisateur et son pays ;
pour un lieu, son pays et sa région. Les dates restent dans `debut` / `fin`, qui marchent déjà.

Usage (depuis la racine de mon-projet) :
  python3 -I outils/facettes/identite.py ecrire [--maximum N] [--essai] [--date AAAA-MM-JJ]

Règles :
- source : outils/facettes/resultats/facettes_coffre.json (CM-044), fiches « rattachées » seulement ;
- une clé déjà présente dans l'en-tête n'est jamais réécrite (le PO ou la nuit l'a peut-être corrigée) ;
- métier : seulement un métier Wikidata que la fiche elle-même nomme (questions, description, indices), au plus 2,
  dans la forme employée par la fiche (« actrice » plutôt que « acteur ») ; sinon aucun, plutôt qu'une liste bruitée ;
- auteur / réalisateur : seulement ceux qui ont une fiche, en lien `[[Nom]]` ;
- `identite: a_verifier` est posé sur chaque fiche écrite ; la nuit vérifie et pose `identite: verifiee` ;
- les clés sont insérées avant `culture_g_score` (sinon en fin d'en-tête) ; le reste de la fiche est conservé à
  l'octet près. Une fiche sans en-tête n'est pas touchée.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent.parent
FACETTES = ICI / "resultats" / "facettes_coffre.json"

OEUVRES = {"film", "série", "œuvre écrite", "œuvre musicale", "œuvre", "bande dessinée"}
CLES = ("nationalite", "metier", "lieu_naissance", "auteur", "realisateur", "pays", "region")


def sans_accents(t: str) -> str:
    return unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()


def formes(libelle: str) -> list[str]:
    """« réalisateur ou réalisatrice de cinéma » → ["réalisateur de cinéma", "réalisatrice de cinéma"]."""
    m = re.match(r"^(\S+) ou (\S+)(.*)$", libelle)
    if not m:
        return [libelle]
    return [m.group(1) + m.group(3), m.group(2) + m.group(3)]


GENERIQUES = {"artiste", "personnalite", "auteur", "autrice", "personne", "membre"}


def metiers(libelles: list[str], texte: str, maximum: int = 2) -> list[str]:
    """Métiers que la fiche nomme, dans la forme qu'elle emploie, par ordre d'apparition, un seul par mot.
    Pour chaque libellé Wikidata, on cherche la forme complète (« réalisateur de cinéma »), puis son premier et son
    dernier mot (« réalisateur », « peintre » pour « artiste peintre »), hors mots trop vagues."""
    t = sans_accents(texte)
    trouves = {}
    for lib in libelles:
        for f in formes(lib):
            mots = [w for w in re.findall(r"[\w'-]+", f) if len(w) > 3]
            # le dernier mot seulement pour un nom composé sans préposition (« artiste peintre ») : dans
            # « acteur de cinéma » ou « musicien de jazz », c'est le domaine, pas le métier
            compose = len(f.split()) > 1 and not re.search(r"\b(de|d'|du|des|en|à|au|aux|et)\b", f)
            cands = [f] + [w for w in (mots[:1] + (mots[-1:] if compose else [])) if sans_accents(w) not in GENERIQUES]
            for cand in cands:
                m = re.search(r"(?<!\w)" + re.escape(sans_accents(cand)) + r"(?!\w)", t)
                if m:
                    tete = sans_accents(cand.split(" ")[0])[:7]
                    if tete not in trouves or m.start() < trouves[tete][0]:
                        trouves[tete] = (m.start(), texte_original(texte, m.start(), len(cand)))
                    break
            else:
                continue
            break
    return [c for _, c in sorted(trouves.values())][:maximum]


def texte_original(texte: str, debut: int, n: int) -> str:
    """Le mot tel que la fiche l'écrit (accents compris) ; la normalisation garde les positions du texte en minuscules."""
    return texte.lower()[debut:debut + n] if len(sans_accents(texte)) == len(texte) else _retrouver(texte, debut, n)


def _retrouver(texte: str, debut: int, n: int) -> str:
    # sans_accents peut changer la longueur (œ, æ) : on reconstruit la position caractère par caractère.
    pos, k = 0, 0
    for i, ch in enumerate(texte):
        if k == debut:
            pos = i
            break
        k += len(sans_accents(ch))
    fin, k2 = pos, 0
    while fin < len(texte) and k2 < n:
        k2 += len(sans_accents(texte[fin]))
        fin += 1
    return texte[pos:fin].lower()


def entete_et_corps(texte: str) -> tuple[str, str] | None:
    m = re.match(r"---\n(.*?\n)---\n", texte, re.S)
    return (m.group(1), texte[m.end():]) if m else None


def cles_presentes(entete: str) -> set[str]:
    return {m.group(1).strip() for m in re.finditer(r"^([^\s#][^:\n]*?)\s*:", entete, re.M)}


def bloc(cle: str, valeurs) -> str:
    vs = valeurs if isinstance(valeurs, list) else [valeurs]
    return f"{cle}:\n" + "".join(f"  - {json.dumps(v, ensure_ascii=False)}\n" for v in vs)


def proprietes(f: dict, texte: str, avec_fiche: set[str]) -> dict:
    """Propriétés d'identité d'une fiche rattachée, selon sa nature."""
    nature, p = f.get("nature"), {}
    if nature == "personne":
        if f.get("nationalites"):
            p["nationalite"] = f["nationalites"][:3]
        m = metiers(f.get("metiers", []), texte)
        if m:
            p["metier"] = m
        if f.get("lieu_naissance"):
            p["lieu_naissance"] = f["lieu_naissance"]
    elif nature in OEUVRES:
        for champ, cle in (("auteurs", "auteur"), ("realisateurs", "realisateur")):
            noms = [n for n in f.get(champ, []) if n in avec_fiche]
            if noms:
                p[cle] = [f"[[{n}]]" for n in noms[:3]]
        if f.get("pays"):
            p["pays"] = f["pays"][:3]
    elif nature == "lieu":
        pays = [x for x in f.get("pays", []) if x != f.get("nom")]  # un pays n'est pas « en » lui-même
        if pays:
            p["pays"] = pays[:2]
        if f.get("region"):
            p["region"] = f["region"]
    return p


def ecrire_fiche(texte: str, props: dict) -> tuple[str, list[str]]:
    """Insère les propriétés absentes ; rend (texte, clés ajoutées)."""
    ec = entete_et_corps(texte)
    if not ec:
        return texte, []
    entete, corps = ec
    deja = cles_presentes(entete)
    nouvelles = [k for k in CLES if k in props and k not in deja]
    if not nouvelles:
        return texte, []
    ajout = "".join(bloc(k, props[k]) for k in nouvelles)
    if "identite" not in deja:
        ajout += "identite: a_verifier\n"
    m = re.search(r"^culture_g_score\s*:", entete, re.M)
    entete = entete[:m.start()] + ajout + entete[m.start():] if m else entete + ajout
    return f"---\n{entete}---\n{corps}", nouvelles


def ecrire(racine: Path, maximum: int | None = None, essai: bool = False) -> dict:
    fac = json.loads((racine / "outils" / "facettes" / "resultats" / "facettes_coffre.json").read_text(encoding="utf-8"))
    avec_fiche = {v["nom"] for v in fac.values()}
    bilan = {"fiches": 0, "cles": {}, "sans_entete": 0, "absentes": 0}
    for cle in sorted(fac):
        f = fac[cle]
        if f.get("statut") != "rattachée":
            continue
        chemin = racine / "data" / f"{cle}.md"
        if not chemin.exists():
            bilan["absentes"] += 1
            continue
        texte = chemin.read_text(encoding="utf-8")
        if not entete_et_corps(texte):
            bilan["sans_entete"] += 1
            continue
        nouveau, ajoutees = ecrire_fiche(texte, proprietes(f, texte, avec_fiche))
        if not ajoutees:
            continue
        bilan["fiches"] += 1
        for k in ajoutees:
            bilan["cles"][k] = bilan["cles"].get(k, 0) + 1
        if not essai:
            chemin.write_text(nouveau, encoding="utf-8")
        if maximum and bilan["fiches"] >= maximum:
            break
    return bilan


def principal() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    s = p.add_subparsers(dest="cmd", required=True)
    e = s.add_parser("ecrire")
    e.add_argument("--maximum", type=int)
    e.add_argument("--essai", action="store_true", help="compte sans écrire")
    e.add_argument("--racine", default=str(RACINE))
    a = p.parse_args()
    print(json.dumps(ecrire(Path(a.racine), a.maximum, a.essai), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    principal()
