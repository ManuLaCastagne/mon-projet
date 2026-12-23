"""CM-072 — Questions écrites « Question : … » hors de la section `###### Questions` (décision du PO du 22/12/2026).

Environ 980 fiches portent leurs questions sous cette forme, en tête du corps : le jeu ne lit que la section
`###### Questions`, elles sont donc invisibles. Plus d'un tiers sont tronquées (« … ») ou écrites comme un indice à la
première personne (« Je donne les rôles… ») : chaque ligne demande une décision, prise par la tâche de nuit.

Usage (depuis la racine de mon-projet) :
  python3 -I questions_libres.py lister <n> [--exclure fichier.txt]   → JSON des n fiches prioritaires et de leurs lignes
  python3 -I questions_libres.py appliquer <decisions.json> [--date AAAA-MM-JJ] [--dry-run]

Priorité : fiches sans section Questions, puis culture_g_score décroissant.
Décisions (une par ligne, retrouvée par son texte exact) :
  {"fiche": "data/Thème/Nom.md", "ligne": "<texte après « Question : »>", "verdict": "deplacer" | "corriger" | "ecarter",
   "proposition": "<question réécrite, pour corriger>"}
- deplacer : la question, complète et juste, passe telle quelle dans la section Questions ;
- corriger : la proposition (complétée, vérifiée, sans le nom de la fiche) entre dans la section Questions ;
- ecarter  : rien n'entre dans le jeu.
Dans tous les cas, la ligne d'origine quitte le haut de la fiche et est recopiée dans « ###### Archives questions »
avec un commentaire `cm072 <verdict> <date>` : rien n'est supprimé. Une ligne introuvable est signalée, la fiche n'est
pas écrite. Le reste du fichier est conservé tel quel.
"""
from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import re
import sys

LIBRE = re.compile(r"^\s*Question\s*:\s*(.+?)\s*$")


def lignes_libres(texte: str) -> list[str]:
    """Lignes « Question : … » placées avant la première section ######."""
    corps = texte.split("\n---", 1)[1] if texte.startswith("---") and "\n---" in texte[3:] else texte
    avant = corps.split("\n###### ", 1)[0]
    return [m.group(1) for l in avant.split("\n") for m in [LIBRE.match(l)] if m]


def score(texte: str) -> int:
    m = re.search(r"(?m)^culture_g_score:\s*(\d+)", texte)
    return int(m.group(1)) if m else 0


def lister(racine: str, n: int, exclure=()) -> list[dict]:
    out = []
    for p in glob.glob(os.path.join(racine, "data", "**", "*.md"), recursive=True):
        rel = os.path.relpath(p, racine).replace(os.sep, "/")
        if rel in exclure:
            continue
        t = open(p, encoding="utf-8").read()
        l = lignes_libres(t)
        if l:
            sans = not re.search(r"(?mi)^###### \**questions?\**\s*$", t)
            out.append({"fiche": rel, "nom": os.path.basename(p)[:-3], "sans_section": sans, "score": score(t), "lignes": l,
                        "tronquees": [x for x in l if x.endswith(("…", "..."))]})
    out.sort(key=lambda f: (not f["sans_section"], -f["score"], f["fiche"]))
    return out[:n]


def appliquer_fiche(texte: str, decisions: list[dict], date: str) -> tuple[str, list[str]]:
    """→ (nouveau texte, erreurs). Aucune modification si une décision ne retrouve pas sa ligne."""
    erreurs = []
    lignes = texte.split("\n")
    fin_entete = -1  # fiche sans en-tête : on cherche dès la première ligne
    if lignes and lignes[0] == "---":
        fin_entete = next((i for i in range(1, len(lignes)) if lignes[i] == "---"), -1)
    premiere_section = next((i for i in range(fin_entete + 1, len(lignes)) if lignes[i].startswith("###### ")), len(lignes))
    a_retirer, nouvelles, archives = set(), [], []
    for d in decisions:
        idx = [i for i in range(fin_entete + 1, premiere_section) if (m := LIBRE.match(lignes[i])) and m.group(1) == d["ligne"]]
        if not idx or d.get("verdict") not in ("deplacer", "corriger", "ecarter") or (d["verdict"] == "corriger" and not d.get("proposition", "").strip()):
            erreurs.append(f"décision inapplicable : {d.get('verdict')} « {d['ligne'][:60]} »")
            continue
        i = next(j for j in idx if j not in a_retirer)
        a_retirer.add(i)
        if d["verdict"] == "deplacer":
            nouvelles.append(d["ligne"])
        elif d["verdict"] == "corriger":
            nouvelles.append(d["proposition"].strip())
        archives.append(f"{lignes[i].strip()} <!-- cm072 {d['verdict']} {date} -->")
    if erreurs:
        return texte, erreurs
    garde = [l for i, l in enumerate(lignes) if i not in a_retirer]
    # lignes vides en double laissées par le retrait, juste sous l'en-tête
    t = "\n".join(garde)
    t = re.sub(r"(\n---\n)\n{2,}", r"\1\n", t, count=1)
    # section Questions : créée après le début du corps (image comprise) si absente
    if nouvelles:
        m = re.search(r"(?mi)^###### \**questions?\**[ \t]*$", t)
        if m:
            fin = re.search(r"(?m)^###### ", t[m.end():])
            pos = m.end() + (fin.start() if fin else len(t) - m.end())
            bloc = t[m.end():pos].rstrip("\n")
            t = t[:m.end()] + bloc + "".join("\n\n" + q for q in nouvelles) + "\n\n" + t[pos:].lstrip("\n")
        else:
            m2 = re.search(r"(?m)^###### ", t[(t.find("\n---\n", 3) + 5) if t.startswith("---") else 0:])
            base = (t.find("\n---\n", 3) + 5) if t.startswith("---") else 0
            pos = base + m2.start() if m2 else len(t)
            t = t[:pos].rstrip("\n") + "\n\n###### Questions\n" + "".join("\n" + q + "\n" for q in nouvelles) + ("\n" + t[pos:] if t[pos:] else "")
    if "\n###### Archives questions" in t:
        t = t.rstrip("\n") + "".join("\n\n" + a for a in archives) + "\n"
    else:
        t = t.rstrip("\n") + "\n\n###### Archives questions\n" + "".join("\n" + a + "\n" for a in archives)
    return t, []


def principal(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = p.add_subparsers(dest="cmd", required=True)
    l = sp.add_parser("lister")
    l.add_argument("n", type=int)
    l.add_argument("--exclure", default="")
    a = sp.add_parser("appliquer")
    a.add_argument("decisions")
    a.add_argument("--date", default=datetime.date.today().isoformat())
    a.add_argument("--dry-run", action="store_true")
    x = p.parse_args(argv)
    if x.cmd == "lister":
        excl = set(open(x.exclure, encoding="utf-8").read().split("\n")) if x.exclure else set()
        print(json.dumps(lister(".", x.n, excl), ensure_ascii=False, indent=1))
        return 0
    par_fiche: dict[str, list] = {}
    for d in json.load(open(x.decisions, encoding="utf-8")):
        par_fiche.setdefault(d["fiche"], []).append(d)
    bilan, code = {"fiches": 0, "deplacer": 0, "corriger": 0, "ecarter": 0, "erreurs": []}, 0
    for f, ds in par_fiche.items():
        t = open(f, encoding="utf-8").read()
        nouveau, err = appliquer_fiche(t, ds, x.date)
        if err:
            bilan["erreurs"] += [f"{f} : {e}" for e in err]
            code = 1
            continue
        if not x.dry_run:
            open(f, "w", encoding="utf-8").write(nouveau)
        bilan["fiches"] += 1
        for d in ds:
            bilan[d["verdict"]] += 1
    print(json.dumps(bilan, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(principal())
