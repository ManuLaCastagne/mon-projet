"""CM-037 : poser l'image choisie par le PO dans une fiche (lien Wikimedia Commons).

Le choix vient d'un ticket de l'application : `- [image] Thème/Fiche · « choix : File:Nom.jpg »`.
L'image choisie par le PO est posée telle quelle (on ne juge pas son contenu) ; l'ancienne est gardée
en commentaire, jamais supprimée.
"""
import hashlib
import re
from urllib.parse import quote, unquote

from certifier_tv import remplacer_image

CHOIX = re.compile(r"choix : (?:File|Fichier):(\S.*?)\s*$")


def nom_choisi(q: str) -> str | None:
    """Nom de fichier Commons tiré de la précision d'un ticket, ou None."""
    m = CHOIX.search(q or "")
    return unquote(m.group(1)).replace(" ", "_") if m else None


def url_originale(nom: str) -> str:
    """URL de l'original sur upload.wikimedia.org (même forme que les fiches existantes)."""
    nom = unquote(nom).replace(" ", "_")
    h = hashlib.md5(nom.encode("utf-8")).hexdigest()
    return f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{quote(nom, safe='')}"


def poser_image_choisie(texte: str, titre: str, nom: str) -> str:
    """Remplace l'image de tête (ancienne gardée en commentaire) ou l'ajoute juste après l'en-tête."""
    url = url_originale(nom)
    avant = texte.partition("###### Questions")[0]
    if re.search(r"^!\[[^\]]*\]\(https://[^)\s]+\)", avant, re.M):
        return remplacer_image(texte, url).replace("<!-- image remplacée (cm020) :", "<!-- image remplacée (cm037, choix du PO) :", 1)
    m = re.match(r"---\n.*?\n---\n", texte, re.S)
    fin = m.end() if m else 0
    return texte[:fin] + f"![Image de {titre}]({url})\n\n" + texte[fin:].lstrip("\n")
