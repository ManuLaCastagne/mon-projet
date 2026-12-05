"""CM-050 : ordre des indices 1 à 6 d'une fiche, pour le jeu « Qui suis-je ? » de l'application.

Le jeu révèle les indices dans l'ordre : ils doivent aller du plus vague au plus précis, et aucun ne doit donner
la réponse trop tôt. Ce module ne fait qu'un geste sûr : **permuter** les valeurs des clés `indice_1` … `indice_6`
de l'en-tête. Les clés restent à leur place, aucune valeur n'est réécrite, ajoutée ni supprimée, et le reste de la
fiche est conservé à l'octet près.

Ligne de ticket (signalement depuis le jeu) :
    - [indice] Thème/Fiche · « indice 2 trop révélateur : Pierre Curie »
"""
import re
import unicodedata

LIGNE = re.compile(r"^- \[indice\] (?P<theme>[^/\n]+)/(?P<fiche>[^·\n]+?) · « indice (?P<rang>\d) trop révélateur : (?P<indice>.*) »\s*$")
BLOC = re.compile(r"^indice_(\d)[ \t]*:[^\n]*\n(?:[ \t]+-[^\n]*\n?)*", re.M)


def lire(ligne: str) -> dict | None:
    """Champs d'une ligne [indice] du ticket, ou None si ce n'en est pas une."""
    m = LIGNE.match(ligne.strip())
    if not m:
        return None
    d = m.groupdict()
    d["fiche"], d["rang"] = d["fiche"].strip(), int(d["rang"])
    return d


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t).lower())
    return re.sub(r"\W+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip()


def _blocs(texte: str) -> tuple[int, int, list[re.Match]]:
    if not texte.startswith("---"):
        raise ValueError("fiche sans en-tête")
    fin = texte.index("\n---", 3)
    blocs = [m for m in BLOC.finditer(texte, 0, fin + 1)]
    return 0, fin, blocs


def valeurs(texte: str) -> list[str]:
    """Indices de la fiche dans l'ordre de leurs numéros (plusieurs valeurs d'un indice réunies par « · »)."""
    _, _, blocs = _blocs(texte)
    out = []
    for m in sorted(blocs, key=lambda m: int(m.group(1))):
        vals = [l.strip()[1:].strip().strip("'\"") for l in m.group(0).splitlines()[1:] if l.strip().startswith("-")]
        out.append(" · ".join(v for v in vals if v))
    return out


def reordonner(texte: str, ordre: list[int]) -> str:
    """Nouvel ordre des indices : `ordre[k]` = numéro actuel de l'indice qui devient le numéro k+1.

    `ordre` doit être une permutation des numéros présents (ex. [2, 3, 4, 5, 6, 1]).
    """
    _, _, blocs = _blocs(texte)
    par_num = {int(m.group(1)): m for m in blocs}
    nums = sorted(par_num)
    if sorted(ordre) != nums or len(par_num) != len(blocs):
        raise ValueError(f"ordre {ordre} invalide pour les indices {nums}")
    corps = {n: m.group(0).split("\n", 1)[1] if "\n" in m.group(0) else "" for n, m in par_num.items()}
    tetes = {n: m.group(0).split("\n", 1)[0] for n, m in par_num.items()}
    nouveau = {cible: corps[source] for cible, source in zip(nums, ordre)}
    morceaux, pos = [], 0
    for m in blocs:  # dans l'ordre du fichier
        n = int(m.group(1))
        c = nouveau[n]
        if m.group(0).endswith("\n") and not c.endswith("\n") and c:
            c += "\n"
        if not m.group(0).endswith("\n") and c.endswith("\n"):
            c = c[:-1]
        morceaux += [texte[pos:m.start()], tetes[n] + "\n" + c]
        pos = m.end()
    resultat = "".join(morceaux) + texte[pos:]
    assert sorted(valeurs(resultat)) == sorted(valeurs(texte))
    return resultat


def mettre_en_dernier(texte: str, indice: str) -> str:
    """Déplace l'indice signalé (retrouvé par son texte) en dernière position ; les suivants remontent d'un rang."""
    vals = valeurs(texte)
    _, _, blocs = _blocs(texte)
    nums = sorted(int(m.group(1)) for m in blocs)
    cibles = [n for n, v in zip(nums, vals) if _norm(v) == _norm(indice)]
    if not cibles:
        raise ValueError(f"indice introuvable : {indice}")
    n = cibles[0]
    return reordonner(texte, [x for x in nums if x != n] + [n])
