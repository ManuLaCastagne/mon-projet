"""CM-075 — Fiches pauvres et repère « fiche complète » (décisions du PO du 22/12/2026).

Le repère ⭐ (`revue_claude`) dit seulement qu'au moins une question a été vérifiée : 480 fiches ⭐ n'avaient qu'une
question ou aucune (cas de Reservoir Dogs). Le repère 🌟 (`fiche_complete: AAAA-MM-JJ`) est posé après une revue de la
fiche entière, et seulement si elle remplit les critères ci-dessous.

Usage (depuis la racine de mon-projet) :
  python3 -I fiches_pauvres.py lister <n> [--exclure fichier.txt]   → JSON des n fiches pauvres prioritaires
  python3 -I fiches_pauvres.py completer [--date AAAA-MM-JJ] <data/Thème/Fiche.md> ...

Fiche pauvre : pas de `fiche_complete`, et moins de 3 questions (section Questions et questions de jeux TV de l'en-tête, CM-084), ou une description de moins
de 400 caractères, ou des questions « Question : … » encore en tête. Priorité : culture_g_score décroissant, puis le
moins de questions.

Critères de `completer` (refus motivé sinon, la fiche n'est pas écrite) :
  - au moins 3 questions (questions de jeux TV de l'en-tête comprises, CM-084), aucune ligne « Question : … » en tête de fiche ;
  - aucune question qui contient le nom de la fiche ;
  - description d'au moins 400 caractères ;
  - 6 indices remplis (indice_1 à indice_6).
`completer` pose `fiche_complete` et `revue_claude` à la date du jour ; il ne touche à rien d'autre.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import revue  # noqa: E402

HORS = ("Listes", "Frises", "Chronologie", "Accroches personnelles", "attachments")
COMPLETE = re.compile(r"^fiche_complete[ \t]*:[ \t]*(\S*)[ \t]*$", re.M)
LIEN = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")


def norm(t: str) -> str:
    t = LIEN.sub(lambda m: m.group(2) or m.group(1), re.sub(r"<!--.*?-->", "", t))
    t = unicodedata.normalize("NFD", t.lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip()


def entete(texte: str) -> str:
    return texte[4:texte.find("\n---", 3)] if texte.startswith("---\n") and texte.find("\n---", 3) > 0 else ""


def section(texte: str, titre: str) -> str:
    m = re.search(r"(?mi)^###### \**" + titre + r"\**[ \t]*$", texte)
    if not m:
        return ""
    fin = re.search(r"(?m)^###### ", texte[m.end():])
    return texte[m.end():m.end() + fin.start()] if fin else texte[m.end():]


def questions_tv(e: str) -> list[str]:
    """Questions de jeux TV de l'en-tête (`questions:`), lues comme le fait construire.py de culture-max."""
    res, dedans = [], False
    for ligne in e.split("\n"):
        if re.match(r"^questions:\s*$", ligne):
            dedans = True
            continue
        if dedans:
            m = re.match(r"^\s*-\s+(.*)$", ligne)
            if m:
                res.append(m.group(1).strip().strip("'\""))
            elif ligne.startswith((" ", "\t")) and res:
                res[-1] += " " + ligne.strip()
            elif ligne.strip():
                break
    return [q for q in res if q]


def mesure(texte: str, nom: str) -> dict:
    e = entete(texte)
    qs = [l.strip() for l in section(texte, "questions?").split("\n") if l.strip() and not l.strip().startswith("!")]
    corps = texte[texte.find("\n---", 3) + 4:] if e else texte
    libres = re.findall(r"(?m)^\s*Question\s*:", corps.split("\n###### ", 1)[0])
    desc = re.sub(r"\s+", " ", re.sub(r"<!--.*?-->", "", section(texte, "description"))).strip()
    indices = sum(1 for k in range(1, 7) if re.search(rf"(?m)^indice_{k}\s*:\s*\n\s*-\s*\S", e) or re.search(rf"(?m)^indice_{k}\s*:\s*[^\s\n]", e))
    sc = re.search(r"(?m)^culture_g_score:\s*(\d+)", e)
    n = norm(nom.split(" (")[0])
    fuites = [q for q in qs if n and re.search(r"\b" + re.escape(n) + r"\b", norm(q))]
    # CM-084 (décision du PO du 23/12/2026) : les questions de jeux TV de l'en-tête (`questions:`) comptent dans les 3,
    # sauf celles qui citent la réponse (le jeu ne les pose pas) et celles déjà recopiées dans la section Questions.
    vues = {norm(re.sub(r"<!--.*?-->", "", q)) for q in qs}
    tv = {norm(q) for q in questions_tv(e)} - vues
    tv = {q for q in tv if not (n and re.search(r"\b" + re.escape(n) + r"\b", q))}
    return {"questions": len(qs) + len(tv), "questions_tv": len(tv), "libres": len(libres), "description": len(desc), "indices": indices,
            "score": int(sc.group(1)) if sc else 0, "fuites": fuites, "complete": bool(COMPLETE.search(e))}


def raisons(m: dict) -> list[str]:
    r = []
    if m["questions"] < 3:
        r.append(f"{m['questions']} question(s), jeux TV compris (3 au moins)")
    if m["libres"]:
        r.append(f"{m['libres']} ligne(s) « Question : … » encore en tête de fiche")
    if m["fuites"]:
        r.append(f"{len(m['fuites'])} question(s) contiennent le nom de la fiche")
    if m["description"] < 400:
        r.append(f"description de {m['description']} caractères (400 au moins)")
    if m["indices"] < 6:
        r.append(f"{m['indices']} indice(s) sur 6")
    return r


def lister(racine: str, n: int, exclure=()) -> list[dict]:
    out = []
    for p in glob.glob(os.path.join(racine, "data", "**", "*.md"), recursive=True):
        rel = os.path.relpath(p, racine).replace(os.sep, "/")
        if rel.split("/")[1] in HORS or rel in exclure:
            continue
        nom = os.path.basename(p)[:-3]
        m = mesure(open(p, encoding="utf-8").read(), nom)
        if m["complete"] or not (m["questions"] < 3 or m["description"] < 400 or m["libres"]):
            continue
        out.append({"fiche": rel, "nom": nom, **{k: v for k, v in m.items() if k != "complete"}})
    out.sort(key=lambda f: (-f["score"], f["questions"], f["fiche"]))
    return out[:n]


def poser_complete(texte: str, date: str) -> str:
    e_fin = texte.find("\n---", 3)
    m = COMPLETE.search(texte, 0, e_fin)
    if m:
        texte = texte[:m.start(1)] + date + texte[m.end(1):] if m.group(1) else texte[:m.end()].rstrip() + " " + date + texte[m.end():]
    else:
        texte = texte[:e_fin] + f"\nfiche_complete: {date}" + texte[e_fin:]
    return revue.poser(texte, date)


def principal(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = p.add_subparsers(dest="cmd", required=True)
    l = sp.add_parser("lister")
    l.add_argument("n", type=int)
    l.add_argument("--exclure", default="")
    c = sp.add_parser("completer")
    c.add_argument("fiches", nargs="+")
    c.add_argument("--date", default=dt.date.today().isoformat())
    a = p.parse_args(argv)
    if a.cmd == "lister":
        excl = set(open(a.exclure, encoding="utf-8").read().split("\n")) if a.exclure else set()
        print(json.dumps(lister(".", a.n, excl), ensure_ascii=False, indent=1))
        return 0
    bilan, code = {"completes": [], "refus": {}}, 0
    for f in a.fiches:
        t = open(f, encoding="utf-8").read()
        r = raisons(mesure(t, os.path.basename(f)[:-3]))
        if r:
            bilan["refus"][f] = r
            code = 1
            continue
        open(f, "w", encoding="utf-8").write(poser_complete(t, a.date))
        bilan["completes"].append(f)
    print(json.dumps(bilan, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(principal())
