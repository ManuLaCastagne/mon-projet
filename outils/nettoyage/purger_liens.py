#!/usr/bin/env python3
"""Purge des liens [[...]] sans intérêt pour le graphe Obsidian (décisions du PO du 30/12/2026).

Règles, appliquées au corps des fiches (jamais à l'en-tête, aux listes ni aux archives) ; le texte n'est jamais supprimé,
seuls les crochets le sont :
  1. Chemin « Thème/Nom » (préfixe = dossier de thème) : [[Géographie/Californie]] → [[Californie]] (le texte affiché est conservé : [[Sport/X|y]] → [[X|y]]).
  2. Article dans le lien : [[la France]] → la [[France]] ; [[l'Italie]] → l'[[Italie]] (seulement devant une majuscule).
  3. Nombre avec une unité, qui n'est ni une année, ni une période, ni un siècle, ni une décennie :
     [[570 millions de dollars]] → 570 millions de dollars. Gardés : [[1993]], [[79 après J.-C.]], [[1939-1945]],
     [[XIXe siècle]], [[années 1960]], et les titres qui commencent par un chiffre ([[12 Years a Slave]], [[7 d'Or]]).
  3 bis. Date complète : [[18 juin 1940]] → 18 juin [[1940]] (l'année reste liée, pour les futures fiches d'années).
  4 bis. Période en toutes lettres gardée ([[années folles]], [[l'entre-deux-guerres]], [[l'an 150]]) ; expression en minuscules
     contenant une année : seule l'année reste liée ([[été 2004]] → été [[2004]], [[guerre de 1812]] → guerre de [[1812]]).
  4. Nom commun ou adjectif : cible entièrement en minuscules qui n'est ni une fiche ni un alias du coffre → texte simple.
     Gardés : toute cible qui contient une majuscule (noms propres, « océan Atlantique », « prix Nobel de la paix »), les
     personnages, les intitulés de prix, et les noms propres même cités une seule fois.
Usage :
    python3 outils/nettoyage/purger_liens.py <dossier data> [--ecrire] [--rapport fichier.tsv]
"""
from __future__ import annotations

import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

LIEN = re.compile(r"\[\[([^\]|#]+?)((?:#[^\]|]*)?)(?:\|([^\]]+))?\]\]")
JC = r"(?:\s*(?:av(?:ant|\.)?|ap(?:rès|\.)?)\s*J\.?-?C\.?)?"
ANNEE = re.compile(r"^(?:-?\d{1,4}|\d{3,4}\s*[–-]\s*\d{2,4})" + JC + "$", re.I)
SIECLE = re.compile(r"^(?:[IVXL]+|\d{1,2})\s*(?:e|er|ème|ᵉ|ᵉʳ)\s+siècle" + JC + "$", re.I)
DATE = re.compile(r"^((?:1er|\d{1,2})?\s*(?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)\s+)(\d{3,4})$", re.I)
UNITES = r"(?:%|millions?|milliards?|mille|d'années|d’années|ans|années|mètres?|m|km|kg|tonnes?|newtons?|dollars?|euros?|francs?|livres?|habitants|espèces|exemplaires|spectateurs|entrées|places|kilomètres?|centimètres?|°C|degrés?)"
THEMES = {"Animaux", "Architecture", "Art", "Botanique", "Cinéma", "Culture générale", "Géographie", "Gastronomie", "Histoire",
          "Littérature", "Musique", "Mythologie", "Religion", "Sciences", "Sport", "Télévision", "Vocabulaire", "Anatomie", "Langues"}
DECENNIE = re.compile(r"^années\s+(?:\d{2}|\d{4})$", re.I)
NOMBRE = re.compile(r"^[\d\s.,  ]+(?:" + UNITES + r"(?:\s+(?:de|d')\s*\w+)?)?$", re.I)
PERIODE = re.compile(r"^(?:l'|l’|la |le |les )?(?:années?\s+\w+|an\s+\d+|entre-deux-guerres|après-guerre|avant-guerre|"
                     r"époque\b.*|antiquité\b.*|moyen[ -]âge\b.*|haut moyen âge|préhistoire\b.*|renaissance\b.*|"
                     r"belle époque|trente glorieuses|âge (?:du|de) \w+.*|ère \w+.*|siècle des lumières|révolution industrielle)$", re.I)
AVEC_ANNEE = re.compile(r"\b(1\d{3}|20\d{2})\b")
ARTICLE = re.compile(r"^(le |la |les |l'|l’)(?=[A-ZÀ-Ý])")
IGNORES = ("Listes",)


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s).strip()


def index_coffre(data: Path) -> set[str]:
    """Noms de fiches, de notes de liste (tiroirs-concepts : « première femme ») et alias, en minuscules."""
    noms = set()
    for p in data.rglob("*.md"):
        if "/." in str(p.relative_to(data)):
            continue
        noms.add(nfc(p.stem).lower())
        t = p.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"^aliases:\s*\n((?:[ \t]*-.*\n)+)", t, re.M)
        if m:
            noms.update(nfc(a).strip("\"'").lower() for a in re.findall(r"-\s*(.+)", m.group(1)))
    return noms


def decision(cible: str, connus: set[str]) -> tuple[str, str] | None:
    """→ (règle, cible corrigée ou '' pour texte simple), ou None si le lien est gardé tel quel."""
    c = nfc(cible)
    if "/" in c and c.split("/")[0].strip() in THEMES:
        return "chemin", c.split("/", 1)[1].strip()
    if c.lower() in connus:
        return None
    if ANNEE.match(c) or SIECLE.match(c) or DECENNIE.match(c):
        return None
    if DATE.match(c):
        return "date", c
    if c == c.lower() and PERIODE.match(c):  # période en toutes lettres (« années folles », « l'entre-deux-guerres ») : gardée
        return None
    if re.match(r"^\d", c) and NOMBRE.match(c):
        return "nombre", ""
    if ARTICLE.match(c):
        return "article", c
    if c == c.lower() and re.match(r"[a-zà-ÿœæ]", c):  # commence par une lettre minuscule (pas « 37°2 le matin »)
        return ("expression datée", c) if AVEC_ANNEE.search(c) else ("nom commun", "")
    return None


def purger_texte(texte: str, connus: set[str], stats: Counter, exemples: list | None = None, nom: str = "") -> str:
    if texte.startswith("---") and "\n---" in texte[3:]:
        fin = texte.index("\n---", 3) + 4
        entete, corps = texte[:fin], texte[fin:]
    else:
        entete, corps = "", texte

    def rempl(m: re.Match) -> str:
        cible, ancre, affiche = m.group(1), m.group(2) or "", m.group(3)
        d = decision(cible, connus)
        if not d:
            return m.group(0)
        regle, nouvelle = d
        stats[regle] += 1
        if exemples is not None and len(exemples) < 100000:
            exemples.append((nom, regle, m.group(0)))
        if regle == "chemin":
            return f"[[{nouvelle}{ancre}|{affiche}]]" if affiche else f"[[{nouvelle}{ancre}]]"
        if regle == "expression datée":  # « [[été 2004]] » → « été [[2004]] » : seule l'année reste liée
            texte = affiche if affiche else cible
            return AVEC_ANNEE.sub(r"[[\1]]", texte, count=1) if AVEC_ANNEE.search(texte) else texte
        if regle == "date":  # « [[18 juin 1940]] » → « 18 juin [[1940]] » : l'année reste liée
            jour, an = DATE.match(nfc(cible)).groups()
            return f"{jour}[[{an}]]" if not affiche or nfc(affiche) == nfc(cible) else (affiche)
        if regle == "article":
            art = ARTICLE.match(nfc(cible)).group(1)
            reste = nfc(cible)[len(art):]
            if affiche and nfc(affiche) != nfc(cible):
                return f"[[{reste}{ancre}|{affiche}]]"
            return f"{art}[[{reste}{ancre}]]"
        return affiche if affiche else cible  # nombre, nom commun : texte simple

    return entete + LIEN.sub(rempl, corps)


def fiches(data: Path):
    for p in sorted(data.rglob("*.md")):
        if not any(part in IGNORES for part in p.relative_to(data).parts) and "/." not in str(p.relative_to(data)):
            yield p


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    ecrire = "--ecrire" in argv
    rapport = argv[argv.index("--rapport") + 1] if "--rapport" in argv else None
    chemins = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--rapport")]
    if not chemins:
        print(__doc__)
        return 2
    data = Path(chemins[0])
    connus = index_coffre(data)
    stats, exemples, nf = Counter(), [], 0
    for p in fiches(data):
        t = p.read_text(encoding="utf-8")
        n = purger_texte(t, connus, stats, exemples, str(p.relative_to(data)))
        if n != t:
            nf += 1
            if ecrire:
                p.write_text(n, encoding="utf-8")
    print(f"{nf} fiches {'modifiées' if ecrire else 'à modifier'} ; liens : " + ", ".join(f"{k} {v}" for k, v in stats.most_common()))
    if rapport:
        with open(rapport, "w", encoding="utf-8") as f:
            f.write("fiche\trègle\tlien\n" + "".join(f"{a}\t{b}\t{c}\n" for a, b, c in exemples))
    return 0


if __name__ == "__main__":
    sys.exit(main())
