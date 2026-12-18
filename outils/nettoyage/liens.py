"""CM-060 : assainissement des liens Obsidian `[[…]]` dans les questions et les descriptions des fiches.

Principe validé par le PO le 08/12/2026 : « un lien relie deux concepts ; une dimension (où, quand) se range dans une
propriété ». L'outil pose un lien sur la première mention non liée d'un concept du coffre :
  - une fiche existante (nom ou alias), ou une liste du dossier Listes (« première femme »), même sans fiche ;
  - jamais une dimension : siècles, décennies, années, pays, continents, grandes périodes, et les lieux cités par
    SEUIL_DIMENSION fiches ou plus (Londres, Rome…) ; `dimension: non` / `dimension: oui` dans l'en-tête de la fiche du
    lieu force le choix ;
  - jamais un nom ambigu : titre commençant par un article (« Le Prénom »), homonymes, mot seul qui n'est ni un lieu ni
    une personne, mot seul en début de phrase, liste ou fiche marquée `liens: non`.
Une fiche n'est jamais liée à elle-même. Rien n'est supprimé ni reformulé : seuls des crochets sont ajoutés, et la
fiche se relit identique une fois les crochets retirés.

Usage :
  python3 -I liens.py analyser <data> [--facettes F]                 # compte rendu, sans écrire
  python3 -I liens.py appliquer <data> [--facettes F] [fiche.md …]   # écrit (toutes les fiches, ou celles données)
"""
import json
import os
import re
import sys
import unicodedata
from collections import Counter

SEUIL_DIMENSION = 50  # décision du PO du 10/12/2026 : les lieux cités par 25 à 49 fiches (Côte d'Azur…) sont des concepts
CONTINENTS = {"Afrique", "Amérique", "Asie", "Europe", "Océanie", "Antarctique", "Amérique du Nord", "Amérique du Sud",
              "Amérique centrale", "Amérique latine", "Afrique du Nord", "Afrique subsaharienne", "Europe de l'Est",
              "Moyen-Orient", "Proche-Orient", "Extrême-Orient", "Asie centrale", "Asie du Sud-Est", "Occident", "Orient"}
PERIODES = {"Préhistoire", "Antiquité", "Moyen Âge", "Moyen-Âge", "Haut Moyen Âge", "Bas Moyen Âge", "Renaissance",
            "Temps modernes", "Époque moderne", "Époque contemporaine", "Ancien Régime", "Belle Époque", "Années folles",
            "Antiquité tardive", "Âge du bronze", "Âge du fer", "Néolithique", "Paléolithique"}
# Expressions figées : le nom de lieu qu'elles contiennent ne reçoit jamais de lien (relectures QA du 10/12/2026).
EXPRESSIONS_FIGEES = re.compile(r"(?i)\b(?:opéra de Pékin|canard laqué de Pékin|communauté de Madrid|Victoria d['’]Amazonie)\b")
EXCLUS = {"Grand Prix", "Seconde", "César", "quatre heures", "Révolution Française",
          # relecture QA n° 2 : fiche d'une œuvre ou d'un lieu dont le nom sert aussi à autre chose
          "Sixième sens", "Seul au monde", "Petit Prince", "Ancien combattant", "Queen Mary", "Ruban bleu", "Tout va",
          "Love is All", "En Inde", "Montana", "Wellington", "Babylone", "Barbe-de-capucin", "Charles IV"}
# souverains homonymes d'un pays à l'autre (Charles VI de France / l'empereur) : jamais liés automatiquement
SOUVERAIN = re.compile(r"^(?:Charles|Henri|Philippe|Jean|Frédéric|Guillaume|Édouard|Jacques|Ferdinand|Pierre|Alexandre|"
                       r"Nicolas|Paul|Léopold|François|Robert|Richard|Othon|Conrad|Rodolphe|Ludovic|Lothaire|Pépin|"
                       r"Sanche|Alphonse|Manuel|Michel|Constantin|Basile|Marie|Élisabeth|Catherine|Anne)\s+(?:Ier|Ire|[IVXL]+)$")  # ambigus (PO, QA du 08/12/2026)
NATIONS = {"Angleterre", "Écosse", "Pays de Galles", "Irlande du Nord", "Grande-Bretagne", "URSS", "Union soviétique",
           "Empire ottoman", "Empire romain", "Saint-Empire romain germanique", "Indochine", "Prusse", "Yougoslavie",
           "Tchécoslovaquie", "Allemagne de l'Est", "RDA", "RFA", "République tchèque", "Tchéquie",
           "République dominicaine", "Corée du Nord", "Corée du Sud", "Empire perse", "Empire byzantin",
           "Empire carolingien", "Empire mongol", "Empire austro-hongrois", "Autriche-Hongrie", "Gaule"}  # nations constitutives et États historiques : dimensions
PERIODES |= {"Premier Empire", "Second Empire", "Troisième République", "Quatrième République", "Cinquième République",
             "Restauration", "Monarchie de Juillet", "Révolution industrielle", "Trente Glorieuses"}  # trop ambigus, signalés par le PO ou l'analyse du 08/12/2026
SIECLE = re.compile(r"^(?:[IVXLC]+(?:e|er|ème)|\d+(?:e|er|ème))\s+(?:siècle|millénaire)|^Années[ _]?\d|^\d{1,4}$|"
                    r"^\d{1,4}\s*(?:av|ap)\.?", re.I)
ARTICLE = re.compile(r"^(?:le|la|les|l['’]|un|une|des|du|de|au|aux)\s|^l['’]", re.I)
LIEN = re.compile(r"\[\[[^\]]*\]\]")
MASQUES = re.compile(r"\[\[[^\]]*\]\]|!?\[[^\]]*\]\([^)]*\)|<!--.*?-->|`[^`]*`|https?://\S+", re.S)


def _entete(texte: str) -> tuple[str, str]:
    if texte.startswith("---"):
        p = texte.split("---", 2)
        if len(p) == 3:
            return p[1], p[2]
    return "", texte


def _prop(entete: str, cle: str) -> str | None:
    m = re.search(rf"^{cle}[ \t]*:[ \t]*['\"]?([^'\"\n]*?)['\"]?[ \t]*$", entete, re.M)
    return m.group(1).strip().lower() if m else None


def _liste_prop(entete: str, cle: str) -> list[str]:
    m = re.search(rf"^{cle}[ \t]*:[ \t]*\n((?:[ \t]+-.*\n?)+)", entete, re.M)
    if m:
        return [x.strip().strip("'\"") for x in re.findall(r"-\s*(.+)", m.group(1))]
    m = re.search(rf"^{cle}[ \t]*:[ \t]*\[(.*)\]", entete, re.M)
    return [x.strip().strip("'\"") for x in m.group(1).split(",")] if m else []


def _norm(t: str) -> str:
    return unicodedata.normalize("NFC", t).replace("’", "'").lower()


def fiches_du_coffre(data: str):
    for theme in sorted(os.listdir(data)):
        d = os.path.join(data, theme)
        if theme.startswith(".") or not os.path.isdir(d) or theme == "attachments":
            continue
        for racine, _, fichiers in os.walk(d):
            for f in sorted(fichiers):
                if f.endswith(".md"):
                    yield theme, os.path.relpath(os.path.join(racine, f), data)


def vocabulaire(data: str, facettes: dict | None = None) -> dict:
    """Concepts liables → {forme écrite: {"cible": nom de la fiche ou de la liste, "seul": mot seul ?}} + rapport."""
    facettes = facettes or {}
    natures = {x.get("nom"): x.get("nature") for x in facettes.values() if isinstance(x, dict)}
    pays = {_norm(p) for x in facettes.values() if isinstance(x, dict) for p in (x.get("pays") or []) + (x.get("nationalites") or [])}
    pays |= {_norm(p) for p in NATIONS}
    rattache = {x.get("nom") for x in facettes.values() if isinstance(x, dict) and x.get("statut") == "rattachée"}
    formes: dict[str, set[str]] = {}
    chemins: dict[str, set[str]] = {}
    props: dict[str, dict] = {}
    for theme, rel in fiches_du_coffre(data):
        nom = os.path.basename(rel)[:-3]
        entete, _ = _entete(open(os.path.join(data, rel), encoding="utf-8").read())
        props.setdefault(nom, {"liste": theme == "Listes", "theme": theme, "liens": _prop(entete, "liens"), "dimension": _prop(entete, "dimension")})
        for forme in [nom] + _liste_prop(entete, "aliases") + _liste_prop(entete, "alias"):
            if forme:
                formes.setdefault(forme, set()).add(nom)
                chemins.setdefault(_norm(forme), set()).add(rel)  # homonymes : même nom (casse comprise) dans deux dossiers
    # fréquence d'un lieu = nombre de fiches qui le citent (lien ou texte), pour la règle « dimension »
    est_lieu = lambda n: natures.get(n) == "lieu" or props[n]["theme"] == "Géographie"
    lieux = [n for n in props if not props[n]["liste"] and est_lieu(n) and len(n) >= 3]
    df: Counter = Counter()
    if lieux:
        rx = re.compile(r"(?<![\w])(" + "|".join(sorted(map(re.escape, lieux), key=len, reverse=True)) + r")(?![\w])")
        for _, rel in fiches_du_coffre(data):
            soi = os.path.basename(rel)[:-3]
            texte = open(os.path.join(data, rel), encoding="utf-8").read().replace("’", "'")
            df.update({m for m in rx.findall(texte) if m != soi})
    voc, dims, ecartes = {}, set(), Counter()
    for forme, cibles in formes.items():
        cible = next(iter(cibles))
        p = props[cible]
        if len(cibles) > 1 or len(chemins.get(_norm(forme), ())) > 1:
            ecartes["homonymes"] += 1
            continue
        if p["liens"] == "non" or forme in EXCLUS or cible in EXCLUS or SOUVERAIN.match(forme):
            ecartes["exclus"] += 1
            continue
        dimension = (SIECLE.search(forme) or forme in CONTINENTS or forme in PERIODES or _norm(forme) in pays
                     or (est_lieu(cible) and df[cible] >= SEUIL_DIMENSION))
        if p["dimension"] == "oui":
            dimension = True
        elif p["dimension"] == "non":
            dimension = False
        if dimension and not p["liste"]:
            dims.add(cible)
            continue
        # « mot seul » : un mot, ou deux mots joints par un trait d'union (Saint-Louis, Champs-Élysées) ; seulement un lieu
        # confirmé par Wikidata ET rangé en Géographie (pas de coquille, pas de personne : « prix Molière », « Indochine »)
        seul = " " not in forme and forme.count("-") <= 1
        if p["liste"]:
            ok = len(forme) >= 2
        elif seul:
            ok = (len(forme) >= 5 and forme[0].isupper() and natures.get(cible) == "lieu" and cible in rattache
                  and props[cible]["theme"] == "Géographie")
        else:
            ok = len(forme) >= 6 and not ARTICLE.match(forme) and any(c.isupper() for c in forme)
        if not ok:
            ecartes["ambigus"] += 1
            continue
        voc[forme] = {"cible": cible, "seul": seul and not p["liste"], "liste": p["liste"], "lieu": bool(est_lieu(cible))}
    par_type = lambda n: SIECLE.search(n) or n in CONTINENTS or n in PERIODES or _norm(n) in pays
    limites = sorted((n, df[n]) for n in lieux if SEUIL_DIMENSION - 10 <= df[n] < SEUIL_DIMENSION and props[n]["dimension"] is None and not par_type(n))
    return {"voc": voc, "dimensions": dims, "ecartes": ecartes, "limites": limites, "df": df}


def _motif(voc: dict) -> re.Pattern:
    formes = sorted(voc, key=len, reverse=True)
    return re.compile(r"(?<![\w\[-])(" + "|".join(re.escape(f) for f in formes) + r")(?![\w\]-])", re.I)


def _poser(zone: str, rx: re.Pattern, voc: dict, cles: dict, soi: set[str], deja: set[str]) -> tuple[str, list[str]]:
    """Lie la première mention de chaque concept dans `zone` (déjà liés exclus) ; renvoie la zone et les cibles posées."""
    masque = MASQUES.sub(lambda m: "\0" * len(m.group(0)), zone)
    morceaux, pos, posees = [], 0, []
    for m in rx.finditer(masque):
        texte = zone[m.start():m.end()]
        forme = cles.get(_norm(texte))
        if not forme:
            continue
        info = voc[forme]
        cible = info["cible"]
        if _norm(cible) in soi or _norm(cible) in deja:
            continue
        # expression figée où le lieu ne désigne pas le lieu : « opéra de Pékin » est un genre théâtral (QA du 10/12/2026,
        # lien remis par le nettoyage du 14/12)
        if any(e.start() <= m.start() and m.end() <= e.end() for e in EXPRESSIONS_FIGEES.finditer(masque)):
            continue
        # un lieu suivi d'un qualificatif désigne une autre entité : « Sahara occidental », « Pacifique Sud » (10/12/2026)
        if info.get("lieu") and re.match(r"\s+(?:occidental|oriental|septentrional|méridional|central|du Nord|du Sud|Nord|Sud)e?s?\b", masque[m.end():]):
            continue
        if info["seul"] or (not info["liste"] and texte != forme and texte[0].isupper() != forme[0].isupper()):
            # mot seul : casse exacte, et pas en début de phrase (« Beauce » oui, « Orange » en tête de phrase non)
            if texte != forme:
                continue
            avant = masque[:m.start()].rstrip(" «\"'(")
            if not avant or avant[-1] in ".!?:\n":
                continue
            # partie d'un nom plus long : « Osborne House », « Sentier des Douaniers », « prix Molière », « Somme théologique »
            if re.match(r"\s+(?:(?:de|des|du|d'|la|le)\s+)?[A-ZÀ-Ý]|\s+théologique", masque[m.end():]) or \
                    re.search(r"(?:prix|Prix|saint|Saint|sainte|Sainte|quartier|[A-ZÀ-Ý][a-zà-ÿ]+(?: des| de| d')?)\s*$", avant):
                # … ou précédé d'un mot à majuscule (« Tony Montana », « Prince des Asturies », « Muscat d'Alexandrie »)
                continue
        # dans un titre entre guillemets (« Tout va très bien Madame la Marquise »), seul le titre entier peut être lié
        ligne_avant = masque[:m.start()].rsplit("\n", 1)[-1]
        if (ligne_avant.count("«") > ligne_avant.count("»") or ligne_avant.count('"') % 2 == 1
                or ligne_avant.count("“") > ligne_avant.count("”")):
            ouvrant = max(ligne_avant.rfind("«"), ligne_avant.rfind('"'), ligne_avant.rfind("“"))
            fin = masque[m.end():]
            if ligne_avant[ouvrant + 1:].strip() or not re.match(r"\s*[»\"”]", fin):
                continue
            # un titre entier qui porte le nom d'un lieu est une œuvre (« Atlantic City » de Louis Malle), pas le lieu
            if info.get("lieu"):
                continue
        lien = f"[[{texte}]]" if texte == cible else f"[[{cible}|{texte}]]"
        morceaux += [zone[pos:m.start()], lien]
        pos = m.end()
        deja.add(_norm(cible))
        posees.append(cible)
    return "".join(morceaux) + zone[pos:], posees


def lier_fiche(texte: str, nom: str, vocab: dict, rx: re.Pattern | None = None) -> tuple[str, list[str]]:
    """Pose les liens dans les sections Questions (par question) et Description (une fois) d'une fiche."""
    voc = vocab["voc"]
    rx = rx or _motif(voc)
    cles = vocab.setdefault("_cles", {_norm(f): f for f in voc})
    entete, corps = _entete(texte)
    soi = {_norm(nom)} | {_norm(a) for a in _liste_prop(entete, "aliases")}
    sections = re.split(r"(?m)^(######[^\n]*\n)", corps)
    posees, courante = [], ""
    for i, s in enumerate(sections):
        if s.startswith("######"):
            courante = s.strip().lower()
            continue
        if courante.startswith("###### questions"):
            lignes = s.split("\n")
            for k, l in enumerate(lignes):
                if l.strip() and not l.lstrip().startswith(("#", "<!--", "![")):
                    deja = {_norm(c.split("|")[0].split("#")[0]) for c in re.findall(r"\[\[([^\]]+)\]\]", l)}
                    lignes[k], p = _poser(l, rx, voc, cles, soi, deja)
                    posees += p
            sections[i] = "\n".join(lignes)
        elif courante.startswith("###### description"):
            deja = {_norm(c.split("|")[0].split("#")[0]) for c in re.findall(r"\[\[([^\]]+)\]\]", s)}
            sections[i], p = _poser(s, rx, voc, cles, soi, deja)
            posees += p
    nouveau = texte[:len(texte) - len(corps)] + "".join(sections)
    # garde-fou : retirer les crochets ajoutés redonne exactement le texte d'origine
    assert _texte_seul(nouveau) == _texte_seul(texte) and len(LIEN.findall(nouveau)) == len(LIEN.findall(texte)) + len(posees), \
        f"modification inattendue dans {nom}"
    return nouveau, posees


def _texte_seul(t: str) -> str:
    """Le texte sans les crochets des liens ([[a|b]] → b, [[a]] → a)."""
    return LIEN.sub(lambda m: m.group(0)[2:-2].split("|", 1)[-1], t)


def charger_facettes(data: str, chemin: str | None) -> dict:
    chemin = chemin or os.path.join(data, "..", "outils", "facettes", "resultats", "facettes_coffre.json")
    try:
        return json.load(open(chemin, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def principal(argv: list[str]) -> int:
    if len(argv) < 3 or argv[1] not in ("analyser", "appliquer"):
        print(__doc__, file=sys.stderr)
        return 2
    data, reste = argv[2], argv[3:]
    fac = None
    if "--facettes" in reste:
        i = reste.index("--facettes")
        fac, reste = reste[i + 1], reste[:i] + reste[i + 2:]
    vocab = vocabulaire(data, charger_facettes(data, fac))
    rx = _motif(vocab["voc"])
    cibles = reste or [rel for theme, rel in fiches_du_coffre(data) if theme != "Listes"]
    modifiees, total, compte = 0, 0, Counter()
    for rel in cibles:
        chemin = os.path.join(data, rel)
        if not os.path.exists(chemin):
            continue
        texte = open(chemin, encoding="utf-8", newline="").read()
        nouveau, posees = lier_fiche(texte, os.path.basename(rel)[:-3], vocab, rx)
        if posees:
            modifiees += 1
            total += len(posees)
            compte.update(posees)
            if argv[1] == "appliquer":
                open(chemin, "w", encoding="utf-8", newline="").write(nouveau)
    print(f"{len(vocab['voc'])} formes liables ; dimensions écartées : {len(vocab['dimensions'])} ; "
          f"autres écartées : {dict(vocab['ecartes'])}")
    print(f"{total} liens {'posés' if argv[1] == 'appliquer' else 'à poser'} dans {modifiees} fiches")
    print("Les plus fréquents :", ", ".join(f"{c} ({n})" for c, n in compte.most_common(25)))
    if vocab["limites"]:
        print(f"Lieux proches du seuil ({SEUIL_DIMENSION - 10} à {SEUIL_DIMENSION - 1} citations, concepts ; `dimension: oui` pour en faire une dimension) :",
              ", ".join(f"{n} ({d})" for n, d in vocab["limites"]))
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv))
