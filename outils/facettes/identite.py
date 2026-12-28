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


# Premiers mots qui ne disent pas le métier à eux seuls : il faut alors le libellé entier (« joueur de rugby »).
VAGUES = {"artiste", "personnalite", "auteur", "autrice", "personne", "membre", "joueur", "joueuse", "chef", "cheffe",
          "sportif", "sportive", "createur", "creatrice", "directeur", "directrice", "metteur", "metteuse", "coureur",
          "coureuse", "grand", "grande", "dame", "maitresse", "homme", "femme", "agent", "professeur", "professeure",
          # adjectifs ou domaines que Wikidata met parfois en tête d'un libellé (« street artist », « lyrique »…)
          "street", "lyrique", "jazz", "western", "francais", "catholique", "litteraire", "classique", "musical", "musicale",
          "cinetique", "conceptuel", "textile", "nobel", "socialiste", "anti-communiste", "consort", "champion",
          "championne", "heros", "participant", "participante", "employe", "employee", "defenseur", "defenseuse"}


def simple(t: str) -> str:
    """Sans accents, casse et longueur conservées (é → e, œ reste œ) : les positions restent celles du texte."""
    return "".join(c for c in unicodedata.normalize("NFD", unicodedata.normalize("NFC", t)) if not unicodedata.combining(c))


def occurrences(cand: str, texte: str) -> list[int]:
    """Positions où la fiche désigne son sujet par ce mot : mot entier (ni trait d'union ni apostrophe collés),
    pas suivi d'un lien ou d'un nom propre (« l'acteur [[Alain Delon]] », « le réalisateur John Ford »), pas précédé
    d'un article défini qui désigne quelqu'un d'autre (« l'écrivain », « du peintre »)."""
    plain = simple(texte)
    low = plain.lower()
    res = []
    for m in re.finditer(r"(?<![\w'-])" + re.escape(simple(cand).lower()) + r"(?![\w'-])", low):
        suite = plain[m.end():m.end() + 4]
        if re.match(r"\s*\[\[", suite) or re.match(r" [A-Z]", suite):
            continue
        avant = low[max(0, m.start() - 6):m.start()]
        if re.search(r"(\bl'|\ble |\bla |\bdu |\bau |\bdes |\bles )$", avant):
            continue
        if re.search(r"(meilleure?|prix|oscar|cesar|trophee|award)[\w' ]{0,12}$", low[max(0, m.start() - 25):m.start()]):
            continue  # nom d'un prix (« Oscar de la meilleure actrice »)
        res.append(m.start())
    return res


def metiers(libelles: list[str], texte: str, maximum: int = 2) -> list[str]:
    """Métiers que la fiche nomme, au plus 2, par ordre d'apparition, un seul par premier mot. Pour chaque libellé
    Wikidata, toutes les formes (« acteur » / « actrice ») sont cherchées et la plus précoce l'emporte ; on garde le
    libellé entier, à défaut son premier mot s'il est assez précis. La valeur écrite reprend la graphie de Wikidata."""
    trouves = {}
    for lib in libelles:
        meilleur = None
        for f in formes(lib.strip()):
            premier = f.split(" ")[0]
            if " " not in f and sans_accents(f) in VAGUES:  # « sportif », « artiste » seuls : trop vague
                continue
            cands = [f, premier] if " " in f and sans_accents(premier) not in VAGUES else [f]
            if f.startswith("artiste ") and len(f.split()) == 2 and sans_accents(f.split()[1]) not in VAGUES:
                cands.append(f.split()[1])  # « artiste peintre » → « peintre », mais pas « artiste cinétique »
            for cand in cands:
                pos = occurrences(cand, texte)
                if pos and (meilleur is None or pos[0] < meilleur[0]):
                    meilleur = (pos[0], cand)
                if pos:
                    break
        if meilleur:
            tete = sans_accents(meilleur[1].split(" ")[0])[:7]
            if tete not in trouves or meilleur[0] < trouves[tete][0]:
                trouves[tete] = meilleur
    return [c.strip() for _, c in sorted(trouves.values())][:maximum]


# Nationalités : un quiz retient la nation moderne ; les États historiques fréquents y sont ramenés, et une valeur qui
# n'est ni un pays moderne ni dans cette table (une ville, une principauté) n'est pas écrite.
HISTORIQUES = {
    "royaume d'Angleterre": "Angleterre", "royaume d'Écosse": "Écosse", "royaume de Grande-Bretagne": "Royaume-Uni",
    "Royaume-Uni de Grande-Bretagne et d'Irlande": "Royaume-Uni", "royaume d'Irlande": "Irlande",
    "royaume de France": "France", "Premier Empire": "France", "Second Empire": "France", "Troisième République": "France",
    "monarchie constitutionnelle française": "France", "royaume des Francs": "France", "Francie occidentale": "France",
    "Empire allemand": "Allemagne", "république de Weimar": "Allemagne", "Troisième Reich": "Allemagne",
    "Allemagne de l'Ouest": "Allemagne", "République démocratique allemande": "Allemagne", "royaume de Prusse": "Allemagne",
    "royaume de Saxe": "Allemagne", "royaume de Bavière": "Allemagne", "duché de Bavière": "Allemagne",
    "électorat de Cologne": "Allemagne", "Saint-Empire romain germanique": "Allemagne", "Confédération germanique": "Allemagne",
    "Autriche-Hongrie": "Autriche", "empire d'Autriche": "Autriche", "Cisleithanie": "Autriche",
    "principauté archiépiscopale de Salzbourg": "Autriche", "archiduché d'Autriche": "Autriche",
    "royaume d'Italie": "Italie", "Royaume de Sardaigne": "Italie", "royaume de Sardaigne": "Italie", "États pontificaux": "Italie",
    "république de Venise": "Italie", "république de Gênes": "Italie", "royaume de Naples": "Italie", "duché de Milan": "Italie",
    "grand-duché de Toscane": "Italie", "royaume des Deux-Siciles": "Italie", "république de Florence": "Italie", "République florentine": "Italie",
    "Empire russe": "Russie", "Union des républiques socialistes soviétiques": "Russie", "tsarat de Moscou": "Russie",
    "grande-principauté de Moscou": "Russie", "république socialiste fédérative soviétique de Russie": "Russie",
    "duché de Varsovie": "Pologne", "royaume du Congrès": "Pologne", "Royaume du Congrès": "Pologne",
    "république des Deux Nations": "Pologne", "royaume de Pologne": "Pologne", "Deuxième République de Pologne": "Pologne",
    "royaume de Portugal": "Portugal", "Provinces-Unies": "Pays-Bas", "Royaume des Pays-Bas": "Pays-Bas",
    "Pays-Bas septentrionaux": "Pays-Bas", "Pays-Bas espagnols": "Belgique", "Pays-Bas des Habsbourg": "Belgique",
    "royaume de Bohême": "Tchéquie", "Tchécoslovaquie": "Tchéquie", "Première République tchécoslovaque": "Tchéquie",
    "Deuxième République tchécoslovaque": "Tchéquie", "royaume de Hongrie": "Hongrie", "royaume de Roumanie": "Roumanie",
    "Empire ottoman": "Turquie", "royaume d'Égypte": "Égypte", "République arabe unie": "Égypte", "sultanat d'Égypte": "Égypte",
    "République d'Égypte": "Égypte", "empire du Japon": "Japon", "dynastie Qing": "Chine", "république de Chine": "Chine",
    "République populaire de Chine": "Chine", "royaume de Navarre": "Espagne", "couronne de Castille": "Espagne",
    "royaume d'Espagne": "Espagne", "Raj britannique": "Inde", "Yougoslavie": "Serbie",
    "république fédérative socialiste de Yougoslavie": "Serbie", "royaume de Danemark": "Danemark",
    "royaume de Suède": "Suède", "royaume de Norvège": "Norvège",
}
# Empires multinationaux : la nation moderne qu'on en tire n'est écrite que si la fiche la nomme (Marie Curie, née
# dans l'Empire russe, est polonaise et française, pas russe).
EMPIRES = {"Empire russe", "Autriche-Hongrie", "empire d'Autriche", "Cisleithanie", "Empire ottoman",
           "Saint-Empire romain germanique", "Union des républiques socialistes soviétiques"}
ADJECTIFS = {
    "France": "francais", "Allemagne": "allemand", "Autriche": "autrichien", "Italie": "italien", "Espagne": "espagnol",
    "Royaume-Uni": "britannique", "Angleterre": "anglais", "Écosse": "ecossais", "Irlande": "irlandais",
    "États-Unis": "americain", "Canada": "canadien", "Russie": "russe", "Pologne": "polonais", "Belgique": "belge",
    "Suisse": "suisse", "Pays-Bas": "neerlandais", "Grèce": "grec", "Japon": "japonais", "Chine": "chinois",
    "Brésil": "bresilien", "Argentine": "argentin", "Mexique": "mexicain", "Suède": "suedois", "Norvège": "norvegien",
    "Danemark": "danois", "Portugal": "portugais", "Tchéquie": "tcheque", "Hongrie": "hongrois", "Roumanie": "roumain",
    "Australie": "australien", "Inde": "indien", "Égypte": "egyptien", "Turquie": "turc", "Colombie": "colombien",
    "Cuba": "cubain", "Chili": "chilien", "Israël": "israelien", "Algérie": "algerien", "Maroc": "marocain",
    "Tunisie": "tunisien", "Sénégal": "senegalais", "Finlande": "finlandais", "Islande": "islandais",
    "Ukraine": "ukrainien", "Serbie": "serbe", "Croatie": "croate", "Liban": "libanais", "Iran": "iranien",
    "Nouvelle-Zélande": "neo-zelandais", "Jamaïque": "jamaicain", "Pérou": "peruvien", "Venezuela": "venezuelien",
    "Corée du Sud": "coreen", "Vietnam": "vietnamien", "Côte d'Ivoire": "ivoirien", "Cameroun": "camerounais",
}


def ordonner(pays: list[str], texte: str) -> list[str]:
    """Les pays que la fiche nomme (nom ou adjectif), dans l'ordre où elle les nomme, puis les autres."""
    t = sans_accents(texte)
    def pos(p):
        ps = [m.start() for w in (sans_accents(p), ADJECTIFS.get(p, "§")) for m in re.finditer(r"(?<![\w-])" + re.escape(w), t)]
        return min(ps) if ps else None
    nommes = sorted((x for x in pays if pos(x) is not None), key=pos)
    return nommes + [x for x in pays if x not in nommes]


def pays_nommes(pays: list[str], texte: str) -> list[str]:
    """Pays que la fiche nomme (nom ou adjectif) dans son corps, dans son ordre, sauf comme lieu de tournage ou de
    l'action, ni comme financeur. L'en-tête n'est pas lu : ses `tags` disent « en rapport avec », pas « de »."""
    ec = entete_et_corps(texte)
    t = sans_accents(ec[1] if ec else texte)
    res = []
    for x in pays:
        for w in (sans_accents(x), ADJECTIFS.get(x, "§")):
            for m in re.finditer(r"(?<![\w-])" + re.escape(w), t):
                if not re.search(r"(tourne|tournage|se deroule|se passe|situe|action|intrigue|finance|entreprise|societe)[\w' \[]{0,30}$", t[max(0, m.start() - 45):m.start()]):
                    res.append((m.start(), x))
                    break
    vus = []
    for _, x in sorted(res):
        if x not in vus:
            vus.append(x)
    return vus


def nationalites(f: dict, texte: str, modernes: set[str]) -> list[str]:
    vues = []
    t = sans_accents(texte)
    nomme = lambda n: any(re.search(r"(?<![\w-])" + re.escape(w), t) for w in (sans_accents(n), ADJECTIFS.get(n, "§")))
    for v in f.get("nationalites_detail") or f.get("nationalites") or []:
        n = HISTORIQUES.get(v, v)
        if v in EMPIRES and not nomme(n):
            continue
        if n in modernes or n in ADJECTIFS:
            if n not in vues:
                vues.append(n)
    return ordonner(vues, texte)[:2]


def entete_et_corps(texte: str) -> tuple[str, str] | None:
    m = re.match(r"---\n(.*?\n)---\n", texte, re.S)
    return (m.group(1), texte[m.end():]) if m else None


def cles_presentes(entete: str) -> set[str]:
    return {m.group(1).strip() for m in re.finditer(r"^([^\s#][^:\n]*?)\s*:", entete, re.M)}


def bloc(cle: str, valeurs) -> str:
    vs = valeurs if isinstance(valeurs, list) else [valeurs]
    return f"{cle}:\n" + "".join(f"  - {json.dumps(v, ensure_ascii=False)}\n" for v in vs)


# Rattachements Wikidata faux repérés par la QA de la PR #101 : rien n'est écrit tant que CM-044 ne les a pas corrigés.
EXCLUES = {"Anatomie/Zygomatiques", "Cinéma/Titanic", "Musique/Indochine", "Géographie/Tristan da Cunha",
           "Littérature/Rémi sans famille", "Culture générale/Cœurs", "Musique/Waterloo", "Botanique/Nervures",
           "Sciences/Echap", "Religion/Le Jugement de Salomon", "Sport/Paris 1900",
           "Histoire/Qui m'aime me suive", "Musique/Duel au soleil", "Télévision/Toutes folles de lui", "Gastronomie/Colombo",
           "Culture générale/Daronne", "Gastronomie/Téton de Vénus"}
THEMES_NON_OEUVRE = {"Anatomie", "Animaux", "Botanique", "Sciences", "Vocabulaire", "Gastronomie", "Géographie", "Architecture"}
# Ce que demandent les questions de la fiche (« Quel film… ») : si cela contredit la nature Wikidata, le rattachement
# est sans doute faux et rien n'est écrit.
TETES = {"film": "film", "serie": "série", "chanson": "œuvre musicale", "album": "œuvre musicale", "roman": "œuvre écrite",
         "livre": "œuvre écrite", "pays": "lieu", "ville": "lieu", "region": "lieu", "ile": "lieu", "monument": "lieu",
         "mot": None, "expression": None, "muscle": None, "groupe": None, "plante": None, "animal": None, "jeu": None}


def coherent(cle: str, f: dict, texte: str) -> bool:
    nature, theme = f.get("nature"), cle.split("/")[0]
    if cle in EXCLUES:
        return False
    if nature in OEUVRES and theme in THEMES_NON_OEUVRE:
        return False
    if nature == "personne" and theme in {"Géographie", "Anatomie", "Botanique", "Animaux", "Gastronomie"}:
        return False
    if nature == "personne":  # « Dans quel film… » désigne les œuvres d'un acteur, pas sa nature
        return True
    tetes = re.findall(r"\b(?:quel|quelle|quels|quelles)\s+(\w+)", sans_accents(texte))
    attendues = [TETES[x] for x in tetes if x in TETES]
    if attendues:
        dominante = max(set(attendues), key=attendues.count)
        if attendues.count(dominante) * 2 > len(attendues) and dominante != nature and not (dominante == "œuvre écrite" and nature in OEUVRES):
            return False
    return True


def proprietes(f: dict, texte: str, avec_fiche: set[str], modernes: set[str] | None = None, cle: str = "") -> dict:
    """Propriétés d'identité d'une fiche rattachée, selon sa nature."""
    nature, p = f.get("nature"), {}
    modernes = modernes if modernes is not None else set(ADJECTIFS)
    if cle and not coherent(cle, f, texte):
        return p
    if nature == "personne":
        n = nationalites(f, texte, modernes)
        if n:
            p["nationalite"] = n
        m = metiers(f.get("metiers", []), texte)
        if m:
            p["metier"] = m
        if f.get("lieu_naissance"):
            p["lieu_naissance"] = f["lieu_naissance"]
    elif nature in OEUVRES:
        for champ, k in (("auteurs", "auteur"), ("realisateurs", "realisateur")):
            noms = [n for n in f.get(champ, []) if n in avec_fiche]
            if noms:
                p[k] = [f"[[{n}]]" for n in noms[:3]]
        pays = list(f.get("pays", []))
        nommes = [x for x in pays_nommes(pays, texte)]
        if nommes:
            p["pays"] = nommes[:2]  # seuls les pays que la fiche nomme pour l'œuvre (hors lieu de tournage)
        elif 0 < len(pays) <= 2:
            p["pays"] = pays
    elif nature == "lieu":
        pays = [x for x in f.get("pays", []) if x != f.get("nom")]  # un pays n'est pas « en » lui-même
        if pays:
            p["pays"] = ordonner(pays, texte)[:3]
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
    modernes = {x for v in fac.values() if v.get("nature") == "lieu" for x in v.get("pays", [])} | set(ADJECTIFS)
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
        nouveau, ajoutees = ecrire_fiche(texte, proprietes(f, texte, avec_fiche, modernes, cle))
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
