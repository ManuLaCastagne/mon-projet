"""Lit l'extrait texte d'un article de Wikipédia FR, avec cache local et reprise sur 429.

Usage :
  python3 -I wp_extrait.py "Titre exact"                  -> début de l'article (N=2500 caractères par défaut)
  python3 -I wp_extrait.py "Titre exact" "motif" "motif2"  -> seulement les phrases qui contiennent un motif (regex, sans casse)

Notes (exécution du 01/12/2026) :
- seul fr.wikipedia.org est joignable depuis la session (en.wikipedia est refusé par le proxy) ;
- l'API renvoie souvent 429 : attente croissante (8 s, 16 s…), et 2 s entre deux requêtes ;
- le cache évite de relire une page déjà téléchargée (dossier WP_CACHE, par défaut ./wp_cache).
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

titre = sys.argv[1]
dossier = os.environ.get("WP_CACHE", "wp_cache")
os.makedirs(dossier, exist_ok=True)
cache = os.path.join(dossier, urllib.parse.quote(titre, safe="") + ".txt")
if os.path.exists(cache):
    texte = open(cache, encoding="utf-8").read()
else:
    url = ("https://fr.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1"
           "&redirects=1&format=json&titles=" + urllib.parse.quote(titre))
    req = urllib.request.Request(url, headers={"User-Agent": "CultureMaxVerification/1.0 (verification de quiz)"})
    for essai in range(8):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=30))
            break
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(8 * (essai + 1))
    else:
        print("ECHEC 429")
        sys.exit(1)
    page = list(d["query"]["pages"].values())[0]
    texte = page.get("title", "") + "\n" + page.get("extract", "(article absent)")
    open(cache, "w", encoding="utf-8").write(texte)
    time.sleep(2)

motifs = sys.argv[2:]
try:
    if not motifs:
        print(texte[: int(os.environ.get("N", "2500"))])
    else:
        for phrase in re.split(r"(?<=[.!?])\s+|\n", texte):
            if any(re.search(m, phrase, re.I) for m in motifs):
                print("-", phrase.strip()[:350])
except BrokenPipeError:
    pass
