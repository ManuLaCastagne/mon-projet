#!/usr/bin/env python3
"""CM-044 — Facettes structurées des fiches, tirées de Wikidata (pique sur Littérature et Cinéma).

But : permettre des « tiroirs » fiables (écrivains suisses, films de réalisateurs italiens, nés au XXe siècle,
ayant écrit telle œuvre…). Les tags du coffre ne suffisent pas : « Suisse » y veut dire « en rapport avec la
Suisse », pas « de nationalité suisse », et rien ne dit si une fiche est une personne ou une œuvre.

Méthode, sans IA et sans toucher aux fiches :
  1. Chaque fiche est rattachée à l'élément Wikidata dont l'article Wikipédia FR porte son nom (ou un alias),
     par requêtes SPARQL groupées (une requête pour 80 fiches).
  2. Contrôles : une page d'homonymie, une date de la fiche qui ne colle pas (± 2 ans), ou aucun article →
     « à trancher », sans facettes devinées.
  3. Facettes gardées : nature, métiers (et leur famille), nationalités, naissance, mort, année de l'œuvre,
     auteurs, réalisateurs. Une œuvre est reliée à la fiche de son auteur quand les deux sont dans le coffre.
  4. Sortie : resultats/facettes_<thèmes>.json (source et statut pour chaque fiche) et un rapport chiffré.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

try:
    import yaml
except ImportError:  # construction Cloudflare : pas de PyYAML, lecture simplifiée de l'en-tête
    yaml = None

ICI = Path(__file__).resolve().parent
COFFRE = ICI.parent.parent / "data"
RESULTATS = ICI / "resultats"
SPARQL = "https://query.wikidata.org/sparql"
AGENT = "CultureMax/0.1 (outil personnel de revision ; requetes groupees, peu frequentes)"
PAQUET = 80

HOMONYMIE = "Q4167410"
NATURES = {  # élément Wikidata « nature de l'élément » (P31) → nature lisible, du plus précis au plus large
    "Q5": "personne",
    "Q11424": "film", "Q24862": "film", "Q506240": "film", "Q202866": "film", "Q229390": "film", "Q93204": "film",
    "Q5398426": "série", "Q526877": "série", "Q1259759": "série", "Q21191270": "série",
    "Q7725634": "œuvre écrite", "Q8261": "œuvre écrite", "Q571": "œuvre écrite", "Q47461344": "œuvre écrite",
    "Q49084": "œuvre écrite", "Q5185279": "œuvre écrite", "Q25379": "œuvre écrite", "Q1279564": "œuvre écrite",
    "Q725377": "œuvre écrite", "Q14406742": "œuvre écrite", "Q1667921": "œuvre écrite", "Q482994": "œuvre musicale",
    "Q95074": "personnage", "Q15632617": "personnage", "Q15773347": "personnage", "Q3658341": "personnage",
    "Q4271324": "personnage", "Q15711870": "personnage",
}
FAMILLES = [  # famille de métier : mots qui la signalent dans le libellé français du métier
    ("écrivain", ["écrivain", "romanci", "poète", "poétesse", "dramaturge", "essayiste", "nouvelliste", "librettiste",
                   "fabuliste", "mémorialiste", "auteur", "autrice", "parolier", "parolière"]),
    ("cinéaste", ["réalisat", "cinéaste"]),
    ("acteur", ["acteur", "actrice", "comédien", "comédienne"]),
    ("scénariste", ["scénariste"]),
    ("producteur", ["producteur", "productrice"]),
    ("musicien", ["chanteu", "compositeu", "musicien", "musicienne", "pianiste", "guitariste", "violoniste"]),
    ("philosophe", ["philosophe"]),
    ("journaliste", ["journaliste", "chroniqueu"]),
    ("dessinateur", ["dessinat", "bédéiste", "illustrat", "auteur de bande dessinée"]),
    ("historien", ["historien"]),
    ("critique", ["critique"]),
    ("linguiste", ["linguiste", "grammairien", "lexicographe"]),
    ("sportif", ["athlète", "footballeu", "joueu", "coureu", "nageu", "cycliste", "boxeu", "skieu", "escrimeu", "tennism",
                 "rugbyman", "pilote automobile", "pilote de course", "alpiniste", "gymnaste", "judoka", "sprinteu", "perchiste"]),
    ("scientifique", ["physicien", "chimiste", "mathématicien", "biologiste", "astronome", "médecin", "inventeu", "ingénieu",
                      "naturaliste", "botaniste", "géologue", "astrophysicien", "neurologue", "psychiatre", "zoologiste"]),
    ("artiste", ["peintre", "sculpteu", "architecte", "photographe", "graveu", "plasticien", "dessinatrice de mode", "styliste"]),
    ("souverain", ["monarque", "roi", "reine", "empereu", "impératrice", "pharaon", "souverain", "prince", "princesse", "pape"]),
    ("militaire", ["militaire", "officier", "général", "maréchal", "amiral"]),
    ("religieux", ["prêtre", "religieu", "théologien", "évêque", "moine", "saint", "prophète"]),
    ("homme politique", ["homme politique", "femme politique", "diplomate", "premier ministre", "première ministre",
                         "président de la république", "chef d'état", "ministre", "député", "sénateur",
                         "personnalité politique", "personne d'état", "homme d'état", "femme d'état"]),
]


PAYS_MODERNES = {
    "Empire russe": "Russie", "Union des républiques socialistes soviétiques": "Russie", "Russie": "Russie",
    "royaume d'Italie": "Italie", "Italie": "Italie", "Royaume de Sardaigne": "Italie", "États pontificaux": "Italie",
    "Royaume-Uni de Grande-Bretagne et d'Irlande": "Royaume-Uni", "royaume de Grande-Bretagne": "Royaume-Uni",
    "royaume d'Angleterre": "Royaume-Uni", "Royaume-Uni": "Royaume-Uni",
    "Empire allemand": "Allemagne", "république de Weimar": "Allemagne", "Troisième Reich": "Allemagne",
    "Allemagne de l'Ouest": "Allemagne", "République démocratique allemande": "Allemagne", "royaume de Prusse": "Allemagne",
    "Allemagne": "Allemagne", "Autriche-Hongrie": "Autriche", "empire d'Autriche": "Autriche", "Autriche": "Autriche",
    "royaume de France": "France", "Premier Empire": "France", "Second Empire": "France", "France": "France",
    "Troisième République": "France", "Royaume des Pays-Bas": "Pays-Bas", "Tchécoslovaquie": "Tchéquie",
    "Yougoslavie": "Yougoslavie (ex-)", "Empire ottoman": "Turquie",
}
THEME_FAMILLES = {"Littérature": ["écrivain", "dessinateur", "philosophe", "linguiste"], "Cinéma": ["cinéaste", "acteur"],
                  "Musique": ["musicien"], "Sport": ["sportif"], "Sciences": ["scientifique"], "Art": ["artiste"],
                  "Architecture": ["artiste"], "Histoire": ["souverain", "homme politique", "militaire"],
                  "Religion": ["religieux"], "Télévision": ["acteur", "journaliste"]}
# Dossiers du coffre sans concepts à classer (listes, frises, fiches personnelles, mots de vocabulaire).
THEMES_EXCLUS = {"Accroches personnelles", "Chronologie", "Frises", "Listes", "attachments", "Vocabulaire"}


def pays_modernes(pays: set[str]) -> list[str]:
    return sorted({PAYS_MODERNES.get(p, p) for p in pays})


def familles_principales(toutes: list[str], indices: list[str], theme: str) -> list[str]:
    """Le métier « principal » : celui que nomment les indices ou la justification de la fiche ; à défaut, celui du thème."""
    texte = " | ".join(indices).lower()
    nommees = [f for f, mots in FAMILLES if f in toutes and any(w in texte for w in mots)]
    if nommees:
        return nommees
    du_theme = [f for f in THEME_FAMILLES.get(theme, []) if f in toutes][:1]
    return du_theme or (toutes if len(toutes) == 1 else [])  # un seul métier connu : c'est lui


# --- Lecture du coffre -----------------------------------------------------------------------------------------

def lire_fiches(themes: list[str], coffre: Path = COFFRE) -> list[dict]:
    res = []
    for th in themes:
        for f in sorted((coffre / th).glob("*.md")):
            t = f.read_text(encoding="utf-8")
            m = re.match(r"---\n(.*?)\n---", t, re.S)
            d = lire_entete(m.group(1)) if m else {}
            alias = d.get("aliases") or []
            indices = []
            for k in range(1, 7):
                v = d.get(f"indice_{k}") or d.get(f"indice_{k} ")
                indices += [str(x) for x in (v if isinstance(v, list) else [v]) if x]
            indices += [str(d[k]) for k in ("culture_g_justification", "description") if d.get(k)]
            res.append({"nom": f.stem, "theme": th, "debut": annee(d.get("debut")), "fin": annee(d.get("fin")),
                        "alias": [a for a in (alias if isinstance(alias, list) else [alias]) if isinstance(a, str)],
                        "indices": indices})
    return res


def lire_entete(texte: str) -> dict:
    """En-tête YAML d'une fiche ; sans PyYAML, une lecture simple des clés utiles (valeur ou liste « - »)."""
    if yaml is not None:
        try:
            return yaml.safe_load(texte) or {}
        except yaml.YAMLError:
            return {}
    d, cle = {}, None
    for l in texte.splitlines():
        m = re.match(r"^([\w ]+?)\s*:\s*(.*)$", l)
        if m and not l.startswith((" ", "-")):
            cle, v = m.group(1).strip(), m.group(2).strip().strip('"')
            d[cle] = v if v else []
        elif cle and re.match(r"^\s*-\s+", l) and isinstance(d.get(cle), list):
            d[cle].append(re.sub(r"^\s*-\s+", "", l).strip().strip('"'))
    return d


def annee(v) -> int | None:
    m = re.match(r"^\s*(-?\d{1,4})", str(v)) if v not in (None, "") else None
    return int(m.group(1)) if m else None


# --- Wikidata --------------------------------------------------------------------------------------------------

def echapper(t: str) -> str:
    return t.replace("\\", "\\\\").replace('"', '\\"')


def requete(titres: list[str]) -> str:
    valeurs = " ".join(f'"{echapper(t)}"@fr' for t in titres)
    return f"""SELECT ?titre ?item ?type ?metierLabel ?paysLabel ?naissance ?mort ?publication ?auteur ?realisateur ?debutDiffusion ?finDiffusion ?origineLabel WHERE {{
  VALUES ?titre {{ {valeurs} }}
  ?article schema:about ?item ; schema:isPartOf <https://fr.wikipedia.org/> ; schema:name ?titre .
  OPTIONAL {{ ?item wdt:P31 ?type }}
  OPTIONAL {{ ?item wdt:P106 ?metier }}
  OPTIONAL {{ ?item wdt:P27 ?pays }}
  OPTIONAL {{ ?item wdt:P569 ?naissance }}
  OPTIONAL {{ ?item wdt:P570 ?mort }}
  OPTIONAL {{ ?item wdt:P577 ?publication }}
  OPTIONAL {{ ?item wdt:P50 ?auteur }}
  OPTIONAL {{ ?item wdt:P57 ?realisateur }}
  OPTIONAL {{ ?item wdt:P580 ?debutDiffusion }}
  OPTIONAL {{ ?item wdt:P495|wdt:P17 ?origine . ?origine rdfs:label ?origineLabel . FILTER(LANG(?origineLabel) = "fr") }}
  OPTIONAL {{ ?item wdt:P582 ?finDiffusion }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "fr,en". }}
}}"""


def interroger(titres: list[str], essais: int = 4) -> list[dict]:
    return interroger_brut(requete(titres), essais)


def interroger_brut(texte: str, essais: int = 4) -> list[dict]:
    """Requête SPARQL, bibliothèque standard seulement (la construction Cloudflare n'a pas « requests »)."""
    import urllib.error
    import urllib.parse
    import urllib.request
    corps = urllib.parse.urlencode({"query": texte}).encode()
    for i in range(essais):
        req = urllib.request.Request(SPARQL, data=corps, headers={"User-Agent": AGENT, "Accept": "application/sparql-results+json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))["results"]["bindings"]
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(int(e.headers.get("Retry-After", 0) or 0) or 10 * (i + 1))
    raise RuntimeError(f"Wikidata ne répond pas après {essais} essais")


def regrouper(lignes: list[dict]) -> dict[str, dict]:
    """Lignes SPARQL (une par combinaison de valeurs) → un élément par titre, valeurs dédoublonnées."""
    v = lambda b, k: b[k]["value"] if k in b else None
    qid = lambda u: u.rsplit("/", 1)[-1] if u else None
    res: dict[str, dict] = {}
    for b in lignes:
        t = v(b, "titre")
        e = res.setdefault(t, {"qids": set(), "types": set(), "metiers": set(), "pays": set(), "naissance": set(),
                               "mort": set(), "publication": set(), "auteurs": set(), "realisateurs": set(),
                               "debut_diffusion": set(), "fin_diffusion": set(), "origine": set()})
        e["qids"].add(qid(v(b, "item")))
        for cle, champ, f in (("types", "type", qid), ("metiers", "metierLabel", str), ("pays", "paysLabel", str),
                              ("naissance", "naissance", annee), ("mort", "mort", annee), ("publication", "publication", annee),
                              ("auteurs", "auteur", qid), ("realisateurs", "realisateur", qid),
                              ("debut_diffusion", "debutDiffusion", annee), ("fin_diffusion", "finDiffusion", annee),
                              ("origine", "origineLabel", str)):
            if v(b, champ) is not None:
                x = f(v(b, champ))
                libelle_sans_traduction = f is str and re.match(r"^(Q\d+|https?://|t\d+)", x)
                if x is not None and not libelle_sans_traduction:
                    e[cle].add(x)
    return res


# --- Facettes et contrôles -----------------------------------------------------------------------------------------

RACINES = {  # classes larges : une nature inconnue est cherchée en remontant les « sous-classe de » (P279)
    "Q5": "personne", "Q95074": "personnage", "Q11424": "film", "Q5398426": "série",
    "Q25379": "œuvre écrite", "Q47461344": "œuvre écrite", "Q7725634": "œuvre écrite", "Q1004": "bande dessinée",
    "Q1002697": "presse", "Q11032": "presse", "Q2188189": "œuvre musicale", "Q16334295": "groupe de personnes",
    "Q151885": "notion", "Q17537576": "œuvre", "Q811979": "lieu", "Q2221906": "lieu",
    "Q16521": "espèce", "Q2095": "aliment", "Q746549": "aliment", "Q4936952": "anatomie", "Q11344": "élément chimique",
    "Q1656682": "événement", "Q13406463": "liste", "Q4167836": "liste", "Q11862829": "discipline", "Q7397": "logiciel",
    "Q43229": "organisation", "Q8434": "notion", "Q28640": "métier", "Q349": "sport", "Q1914636": "activité",
    "Q178706": "institution", "Q12737077": "métier", "Q11173": "composé chimique", "Q2424752": "produit",
    "Q34379": "instrument de musique", "Q188451": "genre musical", "Q483394": "genre",
}
ORDRE_RACINES = ["personne", "personnage", "film", "série", "bande dessinée", "presse", "œuvre musicale", "œuvre écrite",
                 "groupe de personnes", "espèce", "anatomie", "élément chimique", "composé chimique", "aliment",
                 "instrument de musique", "genre musical", "sport", "événement", "lieu", "organisation", "institution",
                 "métier", "discipline", "logiciel", "produit", "œuvre", "genre", "activité", "liste", "notion"]


def requete_racines(qids: list[str]) -> str:
    return f"""SELECT ?item ?racine WHERE {{
  VALUES ?item {{ {" ".join("wd:" + q for q in qids)} }}
  VALUES ?racine {{ {" ".join("wd:" + q for q in RACINES)} }}
  ?item wdt:P31/wdt:P279* ?racine .
}}"""


def natures_par_racines(qids: list[str], interroger_brut) -> dict[str, str]:
    """Nature des éléments restés inconnus, par la plus précise de leurs classes parentes."""
    trouve = defaultdict(set)
    for i in range(0, len(qids), 50):
        for b in interroger_brut(requete_racines(qids[i:i + 50])):
            trouve[b["item"]["value"].rsplit("/", 1)[-1]].add(RACINES[b["racine"]["value"].rsplit("/", 1)[-1]])
    return {q: next(n for n in ORDRE_RACINES if n in ns) for q, ns in trouve.items()}


def nature(types: set[str]) -> str | None:
    trouvees = {NATURES[q] for q in types if q in NATURES}
    return next((n for n in ORDRE_RACINES if n in trouvees), None)


def familles(metiers: set[str]) -> list[str]:
    m = " | ".join(x.lower() for x in metiers)
    return [f for f, mots in FAMILLES if any(w in m for w in mots)]


def controler(fiche: dict, e: dict | None) -> tuple[str, str]:
    """(statut, raison) : « rattachée », ou « à trancher » avec la raison."""
    if not e:
        return "à trancher", "aucun article Wikipédia FR de ce nom"
    if len(e["qids"]) > 1:
        return "à trancher", "plusieurs éléments Wikidata"
    if HOMONYMIE in e["types"]:
        return "à trancher", "page d'homonymie"
    d = fiche.get("debut")
    if d is not None:
        reperes = e["naissance"] | e["publication"]
        if reperes and min(abs(d - r) for r in reperes) > 2:
            return "à trancher", f"date de la fiche ({d}) ≠ Wikidata ({min(reperes)})"
    return "rattachée", ""


SUFFIXES = {"Cinéma": ["film", "série télévisée", "acteur", "actrice", "réalisateur", "réalisatrice"],
            "Littérature": ["roman", "livre", "écrivain", "écrivaine", "poète", "poème", "pièce de théâtre", "bande dessinée", "nouvelle"]}


def variantes(fiche: dict) -> list[str]:
    return [f"{fiche['nom']} ({s})" for s in SUFFIXES.get(fiche["theme"], [])]


COHERENTES = {"Cinéma": {"personne", "film", "série", "personnage"},
              "Littérature": {"personne", "œuvre écrite", "bande dessinée", "personnage", "presse"}}


def choisir(fiche: dict, elements: dict[str, dict]) -> tuple[str | None, dict | None]:
    """Titre exact ou alias ; sinon (ou si le titre exact désigne visiblement autre chose, comme « Vice » le défaut
    pour une fiche de Cinéma) la seule variante « Nom (film) », « Nom (roman) »… qui passe les contrôles."""
    coherente = lambda e: nature(e["types"]) in COHERENTES.get(fiche["theme"], set())
    for t in [fiche["nom"], *fiche["alias"]]:
        e = elements.get(t)
        if e and controler(fiche, e)[0] == "rattachée":
            if not coherente(e) and any(v in elements and coherente(elements[v]) and controler(fiche, elements[v])[0] == "rattachée"
                                        for v in variantes(fiche)):
                break
            return t, e
    bonnes = [(t, elements[t]) for t in variantes(fiche) if t in elements and controler(fiche, elements[t])[0] == "rattachée"]
    if fiche.get("debut") is not None:  # avec une date, on peut départager
        bonnes = [(t, e) for t, e in bonnes if e["naissance"] | e["publication"]] or bonnes
    if len({next(iter(e["qids"])) for _, e in bonnes}) == 1:
        return bonnes[0]
    t = next((t for t in [fiche["nom"], *fiche["alias"]] if t in elements), fiche["nom"])
    return t, elements.get(t)


def cle(fiche: dict) -> str:
    return f"{fiche['theme']}/{fiche['nom']}"


def facettes(fiches: list[dict], elements: dict[str, dict], connus: dict[str, str] | None = None) -> dict[str, dict]:
    """Facettes par fiche, sous la clé « thème/nom ». `connus` : qid → nom des fiches déjà rattachées (mode incrémental),
    pour relier une œuvre nouvelle à un auteur déjà connu."""
    res, par_qid = {}, dict(connus or {})
    for f in fiches:
        titre, e = choisir(f, elements)
        statut, raison = controler(f, e)
        if len(variantes(f)) and titre != f["nom"] and titre not in f["alias"] and statut == "rattachée":
            raison = f"via « {titre} »"
        x = {"theme": f["theme"], "nom": f["nom"], "statut": statut}
        if raison:
            x["raison" if statut != "rattachée" else "titre_wikipedia"] = raison
        if statut == "rattachée":
            q = next(iter(e["qids"]))
            par_qid[q] = f["nom"]
            x.update({"wikidata": q, "nature": nature(e["types"]),
                      "metiers": sorted(e["metiers"]), "familles": familles(e["metiers"]),
                      "metier_principal": familles_principales(familles(e["metiers"]), f.get("indices", []), f["theme"]),
                      "nationalites": pays_modernes(e["pays"]), "nationalites_detail": sorted(e["pays"]),
                      "pays": pays_modernes(e.get("origine", set())),
                      "naissance": min(e["naissance"]) if e["naissance"] else None,
                      "mort": min(e["mort"]) if e["mort"] else None,
                      "annee": min(e["publication"] | e["debut_diffusion"]) if e["publication"] | e["debut_diffusion"] else None,
                      "fin_diffusion": max(e["fin_diffusion"]) if e["fin_diffusion"] else None,
                      "_auteurs": sorted(e["auteurs"]), "_realisateurs": sorted(e["realisateurs"])})
        res[cle(f)] = x
    # Liens œuvre → créateur, quand le créateur a lui aussi une fiche rattachée.
    for x in res.values():
        for champ in ("auteurs", "realisateurs"):
            qids = x.pop("_" + champ, [])
            if x["statut"] == "rattachée":
                x[champ] = sorted(par_qid[q] for q in qids if q in par_qid)
                x[champ + "_hors_coffre"] = len([q for q in qids if q not in par_qid])
    return res


def siecle(a: int | None) -> str | None:
    if a is None:
        return None
    s = (a - 1) // 100 + 1 if a > 0 else -((-a - 1) // 100 + 1)
    romains = {15: "XVe", 16: "XVIe", 17: "XVIIe", 18: "XVIIIe", 19: "XIXe", 20: "XXe", 21: "XXIe"}
    return romains.get(s, f"{s}e")


def tiroirs(res: dict[str, dict], minimum: int = 3) -> list[tuple[str, list[str]]]:
    """Quelques tiroirs d'exemple (famille × nationalité × siècle de naissance ; œuvres par créateur)."""
    t = defaultdict(list)
    for x in res.values():
        nom = x.get("nom")
        if x["statut"] != "rattachée":
            continue
        if x["nature"] == "personne":
            for fam in x["metier_principal"]:
                for nat in x["nationalites"]:
                    t[f"{fam} · {nat}"].append(nom)
                    if x["naissance"]:
                        t[f"{fam} · {nat} · né(e) au {siecle(x['naissance'])} s."].append(nom)
        for champ, mot in (("auteurs", "œuvres de"), ("realisateurs", "films de")):
            for c in x.get(champ, []):
                t[f"{mot} {c}"].append(nom)
    return sorted(((k, sorted(v)) for k, v in t.items() if len(v) >= minimum), key=lambda kv: (-len(kv[1]), kv[0]))


def rapport(res: dict[str, dict], themes: list[str], duree: float) -> str:
    c = Counter(x["statut"] for x in res.values())
    r = Counter(x.get("raison", "").split(" (")[0] for x in res.values() if x["statut"] != "rattachée")
    n = Counter(x.get("nature") or "nature inconnue" for x in res.values() if x["statut"] == "rattachée")
    tt = tiroirs(res)
    l = [f"# CM-044 — facettes Wikidata : {', '.join(themes)}", "",
         f"- Fiches : {len(res)} · rattachées : {c['rattachée']} ({c['rattachée'] / len(res):.0%}) · à trancher : {c['à trancher']}",
         f"- Durée : {duree:.0f} s, {-(-len(res) // PAQUET)} requêtes groupées, 0 jeton", "",
         "## Raisons « à trancher »", ""] + [f"- {k} : {v}" for k, v in r.most_common()] + [
         "", "## Natures des fiches rattachées", ""] + [f"- {k} : {v}" for k, v in n.most_common()] + [
         "", f"## Tiroirs d'au moins 3 fiches : {len(tt)} (exemples)", ""]
    vus = set()
    for k, v in tt:
        tete = k.split(" · ")[0]
        if tete in vus and len(vus) < 12:
            continue
        vus.add(tete)
        l.append(f"- **{k}** ({len(v)}) : {', '.join(v[:12])}{' …' if len(v) > 12 else ''}")
        if len(vus) >= 25:
            break
    return "\n".join(l) + "\n"


def tous_les_themes(coffre: Path) -> list[str]:
    return sorted(d.name for d in coffre.iterdir() if d.is_dir() and not d.name.startswith(".") and d.name not in THEMES_EXCLUS)


def calculer(fiches: list[dict], connus: dict[str, str] | None = None, journal=lambda m: None) -> dict[str, dict]:
    titres = sorted({t for f in fiches for t in [f["nom"], *f["alias"], *variantes(f)]})
    lignes = []
    for i in range(0, len(titres), PAQUET):
        lignes += interroger(titres[i:i + PAQUET])
        journal(f"{min(i + PAQUET, len(titres))}/{len(titres)} titres")
        time.sleep(1)
    res = facettes(fiches, regrouper(lignes), connus)
    inconnues = sorted({x["wikidata"] for x in res.values() if x["statut"] == "rattachée" and not x["nature"]})
    trouvees = natures_par_racines(inconnues, interroger_brut)
    for x in res.values():
        if x["statut"] == "rattachée" and not x["nature"] and x["wikidata"] in trouvees:
            x["nature"], x["nature_par"] = trouvees[x["wikidata"]], "classe parente"
    return res


def incrementer(fiches: list[dict], existant: dict[str, dict], maximum: int | None = None, journal=lambda m: None) -> tuple[dict, int, int]:
    """Garde les facettes des fiches toujours présentes ; ne calcule que les fiches nouvelles ou renommées.
    Rend (facettes, nombre calculé, nombre reporté à une prochaine fois faute de temps)."""
    presentes = {cle(f) for f in fiches}
    garde = {k: v for k, v in existant.items() if k in presentes}
    a_faire = [f for f in fiches if cle(f) not in garde]
    reporte = 0
    if maximum is not None and len(a_faire) > maximum:
        reporte, a_faire = len(a_faire) - maximum, a_faire[:maximum]
    if not a_faire:
        return garde, 0, reporte
    connus = {v["wikidata"]: v["nom"] for v in garde.values() if v.get("statut") == "rattachée" and v.get("wikidata")}
    return {**garde, **calculer(a_faire, connus, journal)}, len(a_faire), reporte


# --- CM-078 : lieu de naissance des personnes, région des lieux ------------------------------------------------

def requete_lieux(qids: list[str]) -> str:
    valeurs = " ".join(f"wd:{q}" for q in qids)
    return f"""SELECT ?item ?naissanceLieuLabel ?regionLabel WHERE {{
  VALUES ?item {{ {valeurs} }}
  OPTIONAL {{ ?item wdt:P19 ?naissanceLieu . ?naissanceLieu rdfs:label ?naissanceLieuLabel . FILTER(LANG(?naissanceLieuLabel) = "fr") }}
  OPTIONAL {{ ?item wdt:P131 ?region . ?region rdfs:label ?regionLabel . FILTER(LANG(?regionLabel) = "fr") }}
}}"""


def completer_lieux(res: dict[str, dict], interroger_brut, maximum: int | None = None, journal=lambda m: None) -> int:
    """Ajoute `lieu_naissance` (personnes, P19) et `region` (lieux, P131) aux fiches rattachées qui ne les ont pas encore
    cherchés. Une seule valeur gardée : la seule connue, sinon aucune (deux lieux de naissance = on ne devine pas).
    Rend le nombre de fiches traitées ; `lieux_cherches` évite de les redemander."""
    a_faire = [x for x in res.values() if x.get("statut") == "rattachée" and x.get("nature") in ("personne", "lieu")
               and not x.get("lieux_cherches")]
    if maximum is not None:
        a_faire = a_faire[:maximum]
    par_qid = defaultdict(list)
    for x in a_faire:
        par_qid[x["wikidata"]].append(x)
    qids = sorted(par_qid)
    vus: dict[str, dict[str, set]] = defaultdict(lambda: {"naissance": set(), "region": set()})
    for i in range(0, len(qids), PAQUET):
        for b in interroger_brut(requete_lieux(qids[i:i + PAQUET])):
            q = b["item"]["value"].rsplit("/", 1)[-1]
            for champ, cle in (("naissanceLieuLabel", "naissance"), ("regionLabel", "region")):
                if champ in b and not re.match(r"^(Q\d+|https?://)", b[champ]["value"]):
                    vus[q][cle].add(b[champ]["value"])
        journal(f"lieux : {min(i + PAQUET, len(qids))}/{len(qids)}")
    for q, xs in par_qid.items():
        for x in xs:
            v = vus[q]["naissance" if x["nature"] == "personne" else "region"]
            x["lieu_naissance" if x["nature"] == "personne" else "region"] = next(iter(v)) if len(v) == 1 else None
            x["lieux_cherches"] = True
    return len(a_faire)


def charger(chemin: Path) -> dict[str, dict]:
    """Fichier de facettes ; l'ancien format (clé = nom seul) est converti en « thème/nom »."""
    if not chemin.exists():
        return {}
    brut = json.loads(chemin.read_text(encoding="utf-8"))
    return {(k if "nom" in v else f"{v['theme']}/{k}"): (v if "nom" in v else {**v, "nom": k}) for k, v in brut.items()}


def principal() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--themes", nargs="+", help="thèmes à traiter (par défaut : tout le coffre, hors listes et vocabulaire)")
    p.add_argument("--coffre", default=str(COFFRE))
    p.add_argument("--increment", help="fichier de facettes existant : seules les fiches nouvelles ou renommées sont calculées")
    p.add_argument("--sortie", default=str(RESULTATS / "facettes_coffre.json"))
    p.add_argument("--maximum", type=int, help="au plus N fiches calculées (construction Cloudflare : durée bornée)")
    p.add_argument("--lieux", type=int, metavar="N", help="CM-078 : avec --increment, cherche aussi le lieu de naissance "
                   "(personnes) et la région (lieux) de N fiches au plus qui ne l'ont pas encore")
    a = p.parse_args()
    coffre = Path(a.coffre)
    themes = a.themes or tous_les_themes(coffre)
    fiches = lire_fiches(themes, coffre)
    journal = lambda m: print(m, file=sys.stderr, flush=True)
    t0 = time.perf_counter()
    if a.increment:
        res, n, reporte = incrementer(fiches, charger(Path(a.increment)), a.maximum, journal)
        print(f"Facettes : {n} fiche(s) nouvelle(s) ou renommée(s) calculée(s), {reporte} reportée(s), "
              f"{sum(1 for x in res.values() if x['statut'] == 'rattachée')} rattachées au total", file=sys.stderr)
        if a.lieux:
            print(f"Lieux : {completer_lieux(res, interroger_brut, a.lieux, journal)} fiche(s) complétée(s)", file=sys.stderr)
    else:
        res = calculer(fiches, journal=journal)
    sortie = Path(a.sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    if not a.increment:
        texte = rapport(res, themes, time.perf_counter() - t0)
        (sortie.parent / sortie.name.replace("facettes_", "rapport_").replace(".json", ".md")).write_text(texte, encoding="utf-8")
        print(texte)


if __name__ == "__main__":
    principal()
