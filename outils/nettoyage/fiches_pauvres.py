"""CM-075 — Fiches pauvres et repère « fiche complète » (décisions du PO du 22/12/2026).

Le repère ⭐ (`revue_claude`) dit seulement qu'au moins une question a été vérifiée : 480 fiches ⭐ n'avaient qu'une
question ou aucune (cas de Reservoir Dogs). Le repère 🌟 (`fiche_complete: AAAA-MM-JJ`) est posé après une revue de la
fiche entière, et seulement si elle remplit les critères ci-dessous.

Usage (depuis la racine de mon-projet) :
  python3 -I fiches_pauvres.py lister <n> [--exclure fichier.txt]      → JSON des n fiches courtes (mesure seulement)
  python3 -I fiches_pauvres.py a_verifier <n> [--exclure fichier.txt]  → JSON des n fiches à vérifier cette nuit
  python3 -I fiches_pauvres.py verifiee [--date AAAA-MM-JJ] <data/Thème/Fiche.md> ...   → pose `donnees_verifiees`
  python3 -I fiches_pauvres.py completer [--date AAAA-MM-JJ] <data/Thème/Fiche.md> ...  → pose 🌟 `fiche_complete`

Fiche courte (CM-085, décision du PO du 23/12/2026) : pas de `fiche_complete`, et **pas de description** (en pratique,
pas d'attributs non plus). Le nombre de questions ne compte plus : une fiche peuplée autrefois (ChatGPT) dont des questions
ont été retirées existe bel et bien. Une fiche courte n'est garnie que sur demande du PO (`[garnir]`, CM-082) ; même règle
que `pauvre()` dans construire.py de culture-max. Priorité de `lister` : culture_g_score décroissant.

Fiche à vérifier (CM-085) : une fiche **avec** description, sans `fiche_complete` ni `donnees_verifiees`. La nuit en
vérifie 30 : description, indices et fiche d'identité, chaque fait contre une source ; une erreur est corrigée avec
`corriger_faits.py` (l'original est archivé), puis `verifiee` pose `donnees_verifiees: AAAA-MM-JJ`. Ordre : les fiches
jamais relues (sans ⭐ `revue_claude`) d'abord, puis culture_g_score décroissant.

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
VERIFIEE = re.compile(r"^donnees_verifiees[ \t]*:[ \t]*(\S*)[ \t]*$", re.M)  # CM-085
REVUE = re.compile(r"^revue_claude[ \t]*:[ \t]*\S", re.M)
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
            "score": int(sc.group(1)) if sc else 0, "fuites": fuites, "complete": bool(COMPLETE.search(e)),
            "verifiee": bool(VERIFIEE.search(e) and VERIFIEE.search(e).group(1)), "revue": bool(REVUE.search(e))}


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


def _parcourir(racine: str, exclure=()):
    for p in glob.glob(os.path.join(racine, "data", "**", "*.md"), recursive=True):
        rel = os.path.relpath(p, racine).replace(os.sep, "/")
        if rel.split("/")[1] in HORS or rel in exclure:
            continue
        nom = os.path.basename(p)[:-3]
        yield rel, nom, mesure(open(p, encoding="utf-8").read(), nom)


def courte(m: dict) -> bool:
    """CM-085 : fiche sans description (ni 🌟)."""
    return not m["complete"] and m["description"] == 0


def _sortie(rel, nom, m):
    return {"fiche": rel, "nom": nom, **{k: v for k, v in m.items() if k not in ("complete", "verifiee", "revue")}}


def lister(racine: str, n: int, exclure=()) -> list[dict]:
    out = [_sortie(rel, nom, m) for rel, nom, m in _parcourir(racine, exclure) if courte(m)]
    out.sort(key=lambda f: (-f["score"], f["fiche"]))
    return out[:n]


def a_verifier(racine: str, n: int, exclure=()) -> list[dict]:
    """CM-085 : fiches décrites dont les données n'ont pas été vérifiées ; jamais relues d'abord, puis score décroissant."""
    l = [(m["revue"], rel, nom, m) for rel, nom, m in _parcourir(racine, exclure)
         if m["description"] > 0 and not m["complete"] and not m["verifiee"]]
    l.sort(key=lambda x: (x[0], -x[3]["score"], x[1]))
    return [_sortie(rel, nom, m) for _, rel, nom, m in l[:n]]


def poser_verifiee(texte: str, date: str) -> str:
    """Pose `donnees_verifiees: date` dans l'en-tête (le crée s'il n'existe pas) ; le reste de la fiche est intact."""
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
        raise ValueError(f"date invalide : {date}")
    if not texte.startswith("---\n") or texte.find("\n---", 3) < 0:
        return f"---\ndonnees_verifiees: {date}\n---\n" + texte
    e_fin = texte.find("\n---", 3)
    m = VERIFIEE.search(texte, 0, e_fin)
    if m:
        return texte[:m.start(1)] + date + texte[m.end(1):] if m.group(1) else texte[:m.end()].rstrip(" \t") + " " + date + texte[m.end():]
    return texte[:e_fin] + f"\ndonnees_verifiees: {date}" + texte[e_fin:]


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
    for nom_cmd in ("a_verifier",):
        v = sp.add_parser(nom_cmd)
        v.add_argument("n", type=int)
        v.add_argument("--exclure", default="")
    s = sp.add_parser("verifiee")
    s.add_argument("fiches", nargs="+")
    s.add_argument("--date", default=dt.date.today().isoformat())
    c = sp.add_parser("completer")
    c.add_argument("fiches", nargs="+")
    c.add_argument("--date", default=dt.date.today().isoformat())
    a = p.parse_args(argv)
    if a.cmd == "lister":
        excl = set(open(a.exclure, encoding="utf-8").read().split("\n")) if a.exclure else set()
        print(json.dumps(lister(".", a.n, excl), ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "a_verifier":
        excl = set(open(a.exclure, encoding="utf-8").read().split("\n")) if a.exclure else set()
        print(json.dumps(a_verifier(".", a.n, excl), ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "verifiee":
        bilan, code = {"verifiees": [], "refus": {}}, 0
        for f in a.fiches:
            t = open(f, encoding="utf-8").read()
            if mesure(t, os.path.basename(f)[:-3])["description"] == 0:
                bilan["refus"][f] = ["fiche sans description : rien à vérifier (fiche courte, garnie sur demande)"]
                code = 1
                continue
            open(f, "w", encoding="utf-8").write(poser_verifiee(t, a.date))
            bilan["verifiees"].append(f)
        print(json.dumps(bilan, ensure_ascii=False, indent=1))
        return code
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
