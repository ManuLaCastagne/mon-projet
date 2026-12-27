#!/usr/bin/env python3
"""Décision du PO du 27/12/2026 : les questions écartées ou remplacées ne sont plus conservées.

Retire de chaque fiche la section « ###### Archives questions » (titre et contenu, jusqu'au titre `######` suivant ou la fin
de la fiche). Les archives contenaient des liens `[[...]]` sans intérêt qui encombraient le graphe Obsidian ; le PO n'en
veut plus, même pour historique (l'historique reste dans Git). Les autres sections (Questions, Description, Archives
description, Archives en-tête) et l'en-tête ne sont pas touchés.

La procédure de nuit (RUNBOOK) lance cet outil après chaque lot : les outils d'application continuent d'écrire la section,
elle est retirée avant le commit.
Usage :
    python3 outils/nettoyage/purger_archives_questions.py <dossier data> [--ecrire]   # rapport, puis écriture
    python3 outils/nettoyage/purger_archives_questions.py <fiche.md> … --ecrire        # fiches données
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SECTION = re.compile(r"(?mi)^######[ \t]+archives[ \t]+questions[ \t]*\n.*?(?=^######[ \t]|\Z)", re.S)


def purger(texte: str) -> tuple[str, int]:
    """→ (texte sans la section, nombre de lignes de questions retirées). Les blancs autour sont resserrés."""
    n = 0
    for m in SECTION.finditer(texte):
        n += sum(1 for l in m.group(0).split("\n")[1:] if l.strip())
    if not n and not SECTION.search(texte):
        return texte, 0
    t = SECTION.sub("", texte)
    t = re.sub(r"\n{3,}", "\n\n", t).rstrip("\n") + "\n"
    return t, n


def fiches(chemins: list[str]):
    for c in map(Path, chemins):
        if c.is_dir():
            yield from (p for p in sorted(c.rglob("*.md")) if "/Listes/" not in str(p) and "/.obsidian/" not in str(p))
        elif c.suffix == ".md":
            yield c


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    ecrire = "--ecrire" in argv
    chemins = [a for a in argv if a != "--ecrire"]
    if not chemins:
        print(__doc__)
        return 2
    nf = nq = 0
    for p in fiches(chemins):
        t = p.read_text(encoding="utf-8")
        nouveau, n = purger(t)
        if nouveau != t:
            nf, nq = nf + 1, nq + n
            if ecrire:
                p.write_text(nouveau, encoding="utf-8")
    print(f"{nf} fiches {'purgées' if ecrire else 'à purger'}, {nq} questions archivées retirées")
    return 0


if __name__ == "__main__":
    sys.exit(main())
