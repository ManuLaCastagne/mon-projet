"""CM-048 : propriété `revue_claude` d'une fiche (date de la dernière revue par Claude), visible dans Obsidian.

Repères par fiche (décision du PO du 05/12/2026) :
  - tag `Certifié` (posé par le PO)          → ✋ certifiée par le PO
  - propriété `revue_claude: AAAA-MM-JJ`      → ⭐ revue par Claude
  - les deux                                  → 🤝 travail conjoint

Ce module ne fait qu'un geste : ajouter ou mettre à jour la ligne `revue_claude:` de l'en-tête, sans toucher au reste
de la fiche. Il ne supprime rien.

Usage :
  python3 -I revue.py marquer <dossier_data> <lot_final.json | fiche.md ...>   # après un lot de nuit
  python3 -I revue.py reconstruire <depot> <dossier_data> [--ecrire]           # une fois : fiches déjà revues
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import unicodedata

LIGNE = re.compile(r"^revue_claude[ \t]*:[ \t]*(\S*)[ \t]*$", re.M)
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def lire(texte: str) -> str | None:
    """Date `revue_claude` de la fiche, ou None."""
    if not texte.startswith("---"):
        return None
    fin = texte.find("\n---", 3)
    m = LIGNE.search(texte, 0, fin)
    return m.group(1) if m and DATE.match(m.group(1)) else None


def poser(texte: str, date: str) -> str:
    """Pose `revue_claude: date` dans l'en-tête (garde la date la plus récente). Le reste de la fiche est intact."""
    if not DATE.match(date):
        raise ValueError(f"date invalide : {date}")
    if not texte.startswith("---"):
        raise ValueError("fiche sans en-tête")
    fin = texte.find("\n---", 3)
    if fin < 0:
        raise ValueError("en-tête non fermé")
    m = LIGNE.search(texte, 0, fin)
    if m:
        if m.group(1) and DATE.match(m.group(1)) and m.group(1) >= date:
            return texte
        return texte[:m.start(1)] + date + texte[m.end(1):] if m.group(1) else texte[:m.end()].rstrip(" \t") + " " + date + texte[m.end():]
    return texte[:fin] + f"\nrevue_claude: {date}" + texte[fin:]


def marquer(data: str, fiches: list[str], date: str | None = None) -> int:
    """Pose la date du jour (ou `date`) sur chaque fiche ; renvoie le nombre de fiches modifiées."""
    date = date or dt.date.today().isoformat()
    n = 0
    for rel in sorted(set(fiches)):
        chemin = os.path.join(data, rel)
        if not os.path.exists(chemin):
            continue
        with open(chemin, encoding="utf-8", newline="") as f:
            texte = f.read()
        nouveau = poser(texte, date)
        if nouveau != texte:
            with open(chemin, "w", encoding="utf-8", newline="") as f:
                f.write(nouveau)
            n += 1
    return n


def _git(depot: str, *args: str) -> str:
    # core.quotepath=false : sans lui, git cite les chemins accentués (« "data/Cin\303\251ma/…" ») et ils sont perdus.
    return subprocess.run(["git", "-C", depot, "-c", "core.quotepath=false", *args], capture_output=True, text=True, check=True).stdout


def dates_connues(depot: str, ref_journal: str, ref_main: str = "origin/main") -> dict[str, str]:
    """Fiche (chemin relatif à data) → date de sa dernière revue connue.

    Deux sources : le journal des lots (date du commit qui a ajouté chaque question traitée, y compris les questions
    gardées, qui ne laissent aucune trace dans la fiche) et les commits de Claude sur les fiches (hors hygiène YAML).
    """
    dates: dict[str, str] = {}
    def garder(rel: str, d: str) -> None:  # chemins comparés en NFC : git et le journal n'écrivent pas toujours les accents pareil
        rel = unicodedata.normalize("NFC", rel)
        dates[rel] = max(d, dates.get(rel, d))
    vus: set[str] = set()
    chemin_j = "outils/nettoyage/journal.json"
    for ligne in reversed(_git(depot, "log", "--format=%H %as", ref_journal, "--", chemin_j).split("\n")):
        if not ligne.strip():
            continue
        h, d = ligne.split()
        try:
            j = json.loads(_git(depot, "show", f"{h}:{chemin_j}"))
        except (subprocess.CalledProcessError, json.JSONDecodeError):
            continue
        for e in j.get("traitees", []):
            if e not in vus:
                vus.add(e)
                garder(e.split("::", 1)[0], d)
    sortie = _git(depot, "log", "--format=@@%as %s", "--name-only", "--grep=Co-Authored-By: Claude", ref_main, "--", "data")
    d, ignorer = None, False
    for ligne in sortie.split("\n"):
        if ligne.startswith("@@"):
            d, sujet = ligne[2:12], ligne[13:]
            ignorer = sujet.startswith("Hygiène")
        elif ligne.startswith("data/") and ligne.endswith(".md") and d and not ignorer:
            garder(ligne[5:], d)
    return dates


MARQUE = re.compile(r"<!-- *(?:cm0\d\d|source: tv)|_archive_cm0|cm043 enrichissement|image (?:remplacée|archivée)")
DATE_MARQUE = re.compile(r"<!-- *cm0\d\d[^>]*?(\d{4}-\d{2}-\d{2})")


def dates_par_marques(depot: str, data: str, deja: dict[str, str], ref_main: str = "origin/main") -> dict[str, str]:
    """Fiches portant une marque de travail de Claude (archives cm0xx, question TV revue, image changée…) absentes des
    autres sources (pilote CM-003 notamment) : date de la marque, sinon date du dernier commit de la fiche."""
    out = {}
    for racine, _, fichiers in os.walk(data):
        for nom in fichiers:
            if not nom.endswith(".md"):
                continue
            chemin = os.path.join(racine, nom)
            rel = os.path.relpath(chemin, data)
            if unicodedata.normalize("NFC", rel) in deja:
                continue
            with open(chemin, encoding="utf-8") as f:
                texte = f.read()
            if not MARQUE.search(texte):
                continue
            ds = DATE_MARQUE.findall(texte)
            out[unicodedata.normalize("NFC", rel)] = max(ds) if ds else (_git(depot, "log", "-1", "--format=%as", ref_main, "--", "data/" + rel).strip() or None)
    return {r: d for r, d in out.items() if d}


def principal(argv: list[str]) -> int:
    if len(argv) < 3 or argv[1] not in ("marquer", "reconstruire"):
        print(__doc__, file=sys.stderr)
        return 2
    if argv[1] == "marquer":
        data, cibles = argv[2], argv[3:]
        fiches = []
        for c in cibles:
            if c.endswith(".json"):
                fiches += [p["fichier"] for p in json.load(open(c, encoding="utf-8")) if p.get("fichier")]
            else:
                fiches.append(c)
        print(f"{marquer(data, fiches)} fiches marquées revue_claude")
        return 0
    depot, data = argv[2], argv[3]
    dates = dates_connues(depot, "origin/cm003/outillage")
    dates.update(dates_par_marques(depot, data, dates))
    reels = {}
    for racine, _, fichiers in os.walk(data):
        for nom in fichiers:
            rel = os.path.relpath(os.path.join(racine, nom), data)
            reels[unicodedata.normalize("NFC", rel)] = rel
    presentes = {reels[r]: d for r, d in dates.items() if r in reels}
    print(f"{len(dates)} fiches revues d'après le journal et les commits ; {len(presentes)} existent encore "
          f"({len(dates) - len(presentes)} renommées ou disparues, ignorées)")
    if "--ecrire" in argv:
        n = 0
        for d in sorted(set(presentes.values())):
            n += marquer(data, [r for r, x in presentes.items() if x == d], d)
        print(f"{n} fiches modifiées")
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv))
