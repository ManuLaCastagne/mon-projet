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


COLLEE = re.compile(r"^!\[\[[^\]]+?\.(?:png|jpe?g|gif|webp|avif)(?:\|[^\]]*)?\]\][ \t]*$", re.M | re.I)


def poser_image_choisie(texte: str, titre: str, nom: str) -> str:
    """Remplace l'image de tête (ancienne gardée en commentaire) ou l'ajoute juste après l'en-tête.

    CM-058 : une image collée dans Obsidian (`![[Pasted image ….png]]`) passe avant l'image distante dans l'application ;
    quand le PO en choisit une autre, la ligne collée est donc mise en commentaire (jamais supprimée), comme l'ancienne
    image distante.
    """
    url = url_originale(nom)
    avant, sep, apres = texte.partition("###### Questions")
    if COLLEE.search(avant):
        avant = COLLEE.sub(lambda m: f"<!-- image remplacée (cm058, choix du PO) : {m.group(0).strip()} -->", avant)
        texte = avant + sep + apres
    if re.search(r"^!\[[^\]]*\]\(https://[^)\s]+\)", avant, re.M):
        return remplacer_image(texte, url).replace("<!-- image remplacée (cm020) :", "<!-- image remplacée (cm037, choix du PO) :", 1)
    m = re.match(r"---\n.*?\n---\n", texte, re.S)
    fin = m.end() if m else 0
    return texte[:fin] + f"![Image de {titre}]({url})\n\n" + texte[fin:].lstrip("\n")
