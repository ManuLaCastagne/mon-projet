"""Renomme une fiche du coffre selon la méthode autorisée par le PO le 25/11/2026.

Usage (depuis la racine de mon-projet, sur cm003/nettoyage) :
  python3 -I <outillage>/renommer.py "data/Thème/Ancien nom.md" "Nouveau nom"

Ce que fait le script :
- `git mv` (jamais suppression puis recréation) ; refuse si le nouveau fichier existe déjà ;
- ajoute l'ancien nom dans une clé `aliases` du frontmatter (refuse si la clé existe déjà : à traiter à la main) ;
- met à jour le texte alternatif de l'image (« Image de … ») ;
- inscrit le renommage dans outils/nettoyage/renommages.json (l'application y reporte l'historique, CM-070) ;
- remplace les liens [[Ancien nom]] et [[Ancien nom|…]] dans tout le coffre, SAUF dans les sections
  « ###### Archives … », qui restent l'historique exact.

À faire ensuite, à la main :
- vérifier qu'aucun indice, question ou description de la fiche ne contient le nouveau nom
  (sinon remplacer l'indice par un autre indice exact) ;
- vérifier qu'aucune fiche du même nom n'existe dans un autre dossier (`find data -name "Nouveau nom.md"`) :
  le 01/12/2026, « Philippe Égalité » existait déjà dans Culture générale, et le renommage a été abandonné ;
- relancer les tests, l'audit et le contrôle des frontmatters ; signaler le renommage dans le commentaire de lot.
"""
import glob
import os
import subprocess
import sys

ancien_chemin, nouveau = sys.argv[1], sys.argv[2]
dossier = os.path.dirname(ancien_chemin)
ancien = os.path.basename(ancien_chemin)[:-3]
nouveau_chemin = os.path.join(dossier, nouveau + ".md")
assert not os.path.exists(nouveau_chemin), f"{nouveau_chemin} existe déjà"
autres = [p for p in glob.glob("data/**/" + glob.escape(nouveau) + ".md", recursive=True)]
assert not autres, f"une fiche « {nouveau} » existe déjà : {autres}"

subprocess.check_call(["git", "mv", ancien_chemin, nouveau_chemin])
texte = open(nouveau_chemin, encoding="utf-8").read()
assert texte.startswith("---\n"), "frontmatter absent"
assert "\naliases" not in "\n" + texte.split("---")[1], "clé aliases déjà présente : à compléter à la main"
texte = "---\naliases:\n  - " + ancien + "\n" + texte[4:]
texte = texte.replace("![Image de " + ancien + "]", "![Image de " + nouveau + "]")
open(nouveau_chemin, "w", encoding="utf-8").write(texte)

n = 0
for f in glob.glob("data/**/*.md", recursive=True):
    t = open(f, encoding="utf-8").read()
    if "[[" + ancien not in t:
        continue
    sortie, archives = [], False
    for ligne in t.split("\n"):
        s = ligne.strip().lower()
        if s.startswith("###### archives"):
            archives = True
        elif s.startswith("###### "):
            archives = False
        if not archives:
            l2 = ligne.replace("[[" + ancien + "]]", "[[" + nouveau + "]]").replace("[[" + ancien + "|", "[[" + nouveau + "|")
            if l2 != ligne:
                n += 1
                ligne = l2
        sortie.append(ligne)
    open(f, "w", encoding="utf-8").write("\n".join(sortie))
# CM-071 : l'historique de culture-max suit la fiche renommée (CM-070).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fusionner import noter_renommage  # noqa: E402
import datetime  # noqa: E402
noter_renommage(".", ancien_chemin[5:-3], nouveau_chemin[5:-3], "renommage", datetime.date.today().isoformat())
print(f"{ancien} -> {nouveau} : {n} ligne(s) de lien mise(s) à jour")
