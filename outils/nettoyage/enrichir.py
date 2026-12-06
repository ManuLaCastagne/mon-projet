"""CM-043 : enrichissements demandés par le PO depuis l'application (« Enrichir »).

Une ligne de ticket a la forme :
    - [enrichir] Thème/Fiche · jeu TV? · « question » · intention : « faire le lien avec Napoléon III »

L'interprétation de l'intention, la vérification des faits et la rédaction relèvent de la session de nuit.
Ce module ne fait que les gestes sûrs sur la fiche, sans jamais rien supprimer :
  - ajouter une question (refus si une question proche existe déjà) ;
  - ajouter un paragraphe à la description (lien entre concepts, anecdote mnémotechnique).
Les reformulations passent par corriger_faits.py, qui archive l'ancienne version.
"""
import datetime as dt
import re

import certifier_tv as ct

LIGNE = re.compile(r"^- \[enrichir\] (?P<theme>[^/\n]+)/(?P<fiche>[^·\n]+?)(?P<tv> · jeu TV)?(?: · « (?P<question>.*) »)? · intention : « (?P<intention>.*) »\s*$")


def marque(date: str | None = None) -> str:
    return f"<!-- cm043 enrichissement {date or dt.date.today().isoformat()} -->"


def lire(ligne: str) -> dict | None:
    """Champs d'une ligne [enrichir] du ticket, ou None si ce n'en est pas une."""
    m = LIGNE.match(ligne.strip())
    if not m:
        return None
    d = m.groupdict()
    d["tv"] = bool(d["tv"])
    return {k: v.strip() if isinstance(v, str) else v for k, v in d.items()}


def ajouter_question(texte: str, question: str, date: str | None = None) -> str:
    """Ajoute une question à la section Questions ; lève ct.DejaCouverte si une question proche existe."""
    debut, entete, corps = ct._decouper(texte)
    proche = ct.question_proche(corps, question)
    if proche:
        raise ct.DejaCouverte(proche)
    ligne_tv = f"{question.strip()} {ct.MARQUE_TV}"
    return debut + entete + ct.ajouter_question(corps, question).replace(ligne_tv, f"{question.strip()} {marque(date)}", 1)


def ajouter_a_description(texte: str, paragraphe: str, date: str | None = None) -> str:
    """Ajoute un paragraphe à la fin de la section Description (créée en fin de fiche si absente)."""
    debut, entete, corps = ct._decouper(texte)
    ajout = f"{paragraphe.strip()} {marque(date)}"
    m = re.search(r"^###### Description[^\n]*\n", corps, re.M)
    if not m:
        return debut + entete + corps.rstrip("\n") + f"\n\n###### Description\n\n{ajout}\n"
    suite = corps[m.end():]
    n = re.search(r"^#", suite, re.M)
    fin = m.end() + (n.start() if n else len(suite))
    section = corps[m.end():fin].rstrip("\n")
    return debut + entete + corps[:m.end()] + section + "\n\n" + ajout + "\n" + ("\n" if n else "") + corps[fin:]
