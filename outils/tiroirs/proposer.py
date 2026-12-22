"""CM-076 — Tiroirs autour des questions (décisions du PO du 22/12/2026).

Un tiroir est une note propre du dossier `data/Listes` : un en-tête `tiroir: oui` et des liens `[[fiche]]`, rien d'autre.
Dans le jeu, chaque manche reprend une vraie question d'une fiche du tiroir et propose 4 réponses : la bonne et trois
autres membres du tiroir (intrus plausibles). Les réponses ne comptent ni pour la révision espacée ni pour la réussite.

Ce script propose des tiroirs ; il ne publie rien tout seul.
  python3 -I proposer.py proposer [--min 8] [--sortie propositions.json]   → candidats + rapport Markdown
  python3 -I proposer.py ecrire propositions.json <id> [<id> …] [--date AAAA-MM-JJ]
                                                     → crée data/Listes/<Nom>.md (statut: a_verifier)

Sources (choix du PO) :
  - Wikidata (outils/facettes/resultats/facettes_coffre.json), fiches « rattachées » seulement : métier principal ×
    nationalité (« Écrivains russes »), nature × décennie (« Films des années 1980 »), œuvres d'un même auteur ou
    réalisateur ;
  - tags du coffre : thème × décennie (Années_XXXX), limité aux fiches de même nature Wikidata, pour ne pas mêler
    personnes et œuvres.
Seules comptent les fiches qui ont au moins une question dans leur section Questions. Les rattachements Wikidata ont
des erreurs (Frank Sinatra « musicien italien ») : chaque membre est revérifié par la tâche de nuit avant que le tiroir
passe au statut `verifie` ; un membre faux est déplacé dans une section « ###### Écartés », jamais supprimé.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import sys

GENTILES = {
    "France": ("français", "françaises"), "États-Unis": ("américains", "américaines"), "Royaume-Uni": ("britanniques", "britanniques"),
    "Italie": ("italiens", "italiennes"), "Allemagne": ("allemands", "allemandes"), "Espagne": ("espagnols", "espagnoles"),
    "Russie": ("russes", "russes"), "Belgique": ("belges", "belges"), "Canada": ("canadiens", "canadiennes"), "Suisse": ("suisses", "suisses"),
    "Japon": ("japonais", "japonaises"), "Irlande": ("irlandais", "irlandaises"), "Autriche": ("autrichiens", "autrichiennes"),
    "Pays-Bas": ("néerlandais", "néerlandaises"), "Pologne": ("polonais", "polonaises"), "Grèce": ("grecs", "grecques"),
    "Suède": ("suédois", "suédoises"), "Brésil": ("brésiliens", "brésiliennes"), "Argentine": ("argentins", "argentines"),
    "Mexique": ("mexicains", "mexicaines"), "Chine": ("chinois", "chinoises"), "Inde": ("indiens", "indiennes"),
    "Portugal": ("portugais", "portugaises"), "Australie": ("australiens", "australiennes"), "Norvège": ("norvégiens", "norvégiennes"),
}
METIERS = {"écrivain": "Écrivains", "acteur": "Acteurs et actrices", "musicien": "Musiciens et chanteurs", "cinéaste": "Cinéastes",
           "sportif": "Sportifs", "artiste": "Artistes", "homme politique": "Personnalités politiques", "scientifique": "Scientifiques",
           "philosophe": "Philosophes", "journaliste": "Journalistes", "militaire": "Militaires", "dessinateur": "Dessinateurs",
           "compositeur": "Compositeurs", "peintre": "Peintres", "architecte": "Architectes", "explorateur": "Explorateurs"}
THEME_NATURE = {"film": ("Cinéma",), "série": ("Télévision",), "œuvre écrite": ("Littérature",), "œuvre musicale": ("Musique",)}
NATURES = {"film": "Films", "série": "Séries et émissions", "œuvre écrite": "Livres et bandes dessinées", "œuvre musicale": "Chansons et œuvres musicales"}


def questions_par_fiche(data: str) -> dict:
    nq = {}
    for p in glob.glob(os.path.join(data, "**", "*.md"), recursive=True):
        rel = os.path.relpath(p, data)[:-3].replace(os.sep, "/")
        if rel.split("/")[0] in ("Listes", "Frises", "Chronologie", "Accroches personnelles"):
            continue
        s = open(p, encoding="utf-8").read()
        m = re.search(r"(?mi)^###### \**questions?\**\s*$", s)
        q = s[m.end():].split("\n###### ")[0] if m else ""
        nq[rel] = {"n": len([l for l in q.split("\n") if l.strip() and not l.strip().startswith("!")]),
                   "tags": re.findall(r"(?m)^\s*-\s*(Années_\d{4})\s*$", s.split("\n---", 1)[0])}
    return nq


GROS = 40  # au-delà, un tiroir de personnes est découpé par siècle de naissance (décision du PO du 22/12/2026)


def siecle(annee) -> str | None:
    try:
        a = int(str(annee)[:4].lstrip("-") or "x") * (-1 if str(annee).startswith("-") else 1)
    except ValueError:
        return None
    if a <= 0:
        return None
    n = (a - 1) // 100 + 1
    romains = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI"]
    return romains[n] + "e" if n < len(romains) else None


def proposer(racine: str, minimum: int = 8) -> list[dict]:
    data = os.path.join(racine, "data")
    nq = questions_par_fiche(data)
    fac = json.load(open(os.path.join(racine, "outils", "facettes", "resultats", "facettes_coffre.json"), encoding="utf-8"))
    G: dict[tuple, set] = collections.defaultdict(set)
    for k, v in fac.items():
        if v.get("statut") != "rattachée" or k not in nq or nq[k]["n"] < 1:
            continue
        for m in v.get("metier_principal") or []:
            for pays in v.get("nationalites") or []:
                if m in METIERS and pays in GENTILES:
                    G[("wikidata", "metier", m, pays)].add(k)
                    sc = siecle(v.get("naissance"))
                    if sc:
                        G[("wikidata", "metier_siecle", m, pays + "|" + sc)].add(k)
        nat = v.get("nature")
        if nat in NATURES and k.split("/")[0] not in THEME_NATURE[nat]:
            nat = None  # nature Wikidata incohérente avec le thème de la fiche (rattachement par le nom) : pas d'œuvre
        if nat in NATURES and v.get("annee"):
            G[("wikidata", "decennie", nat, str(v["annee"])[:3] + "0")].add(k)
        for a in (v.get("auteurs") or []) + (v.get("realisateurs") or []):
            G[("wikidata", "auteur", nat or "œuvre", a)].add(k)
        if nat in NATURES and not v.get("annee"):  # une seule décennie par œuvre : Wikidata d'abord, sinon les tags
            for t in nq[k]["tags"][:1]:
                G[("tags", "decennie", nat, t[7:10] + "0")].add(k)
    out, vus = [], set()
    for cle, membres in G.items():
        if len(membres) < (6 if cle[1] == "auteur" else minimum):
            continue
        src, genre, a, b = cle
        if genre == "metier" and len(membres) > GROS:
            continue  # trop gros : remplacé par ses tiroirs par siècle
        if genre == "metier_siecle":
            pays, sc = b.split("|")
            if len(G[(src, "metier", a, pays)]) <= GROS:
                continue  # le tiroir entier suffit
            nom = f"{METIERS[a]} {GENTILES[pays][1] if METIERS[a].startswith('Personnalités') else GENTILES[pays][0]} {'nées' if METIERS[a].startswith('Personnalités') else 'nés'} au {sc} siècle"
        elif genre == "metier":
            nom = f"{METIERS[a]} {GENTILES[b][1] if METIERS[a].startswith('Personnalités') else GENTILES[b][0]}"
        elif genre == "decennie":
            nom = f"{NATURES[a]} des années {b}"
        else:
            nom = f"Œuvres de {b}"
        cle_nom = nom.lower()
        if cle_nom in vus:  # même tiroir par Wikidata et par les tags : on réunit
            o = next(x for x in out if x["nom"].lower() == cle_nom)
            o["membres"] = sorted(set(o["membres"]) | membres)
            o["sources"] = sorted(set(o["sources"]) | {src})
            continue
        vus.add(cle_nom)
        out.append({"nom": nom, "sources": [src], "genre": genre, "membres": sorted(membres)})
    out.sort(key=lambda o: (-len(o["membres"]), o["nom"]))
    for i, o in enumerate(out, 1):
        o["id"] = i
        o["questions"] = sum(nq[m]["n"] for m in o["membres"])
    return out


def rapport(props: list[dict]) -> str:
    l = ["# Tiroirs proposés (CM-076)", "", f"{len(props)} candidats. Membres = fiches avec au moins une question.", "",
         "| id | Tiroir | membres | questions | source | exemples |", "| --- | --- | --- | --- | --- | --- |"]
    for o in props:
        ex = ", ".join(m.split("/")[-1] for m in o["membres"][:6])
        l.append(f"| {o['id']} | {o['nom']} | {len(o['membres'])} | {o['questions']} | {' + '.join(o['sources'])} | {ex}… |")
    return "\n".join(l) + "\n"


def ecrire(racine: str, props: list[dict], ids: list[int], date: str) -> list[str]:
    faits = []
    for o in props:
        if o["id"] not in ids:
            continue
        chemin = os.path.join(racine, "data", "Listes", o["nom"] + ".md")
        if os.path.exists(chemin):
            raise SystemExit(f"existe déjà : {chemin}")
        homonymes = collections.Counter(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(racine, "data", "**", "*.md"), recursive=True))
        corps = "".join(f"- [[{m if homonymes[m.split('/')[-1]] > 1 else m.split('/')[-1]}]]\n" for m in o["membres"])  # [[Thème/Nom]] si le nom est ambigu
        open(chemin, "w", encoding="utf-8").write(
            f"---\ntiroir: oui\nstatut: a_verifier\nsource: {' + '.join(o['sources'])}\ncreation: cm076\ndate: {date}\n---\n\n{corps}")
        faits.append(chemin)
    return faits


def principal(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = p.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("proposer")
    a.add_argument("--min", type=int, default=8)
    a.add_argument("--sortie", default="propositions.json")
    e = sp.add_parser("ecrire")
    e.add_argument("propositions")
    e.add_argument("ids", nargs="+", type=int)
    e.add_argument("--date", default=dt.date.today().isoformat())
    x = p.parse_args(argv)
    if x.cmd == "proposer":
        props = proposer(".", x.min)
        json.dump(props, open(x.sortie, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(rapport(props))
        return 0
    for c in ecrire(".", json.load(open(x.propositions, encoding="utf-8")), x.ids, x.date):
        print(c)
    return 0


if __name__ == "__main__":
    sys.exit(principal())
