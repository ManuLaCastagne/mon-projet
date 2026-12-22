"""Fusionne deux fiches du coffre qui décrivent le même concept (CM-071, décision du PO du 22/12/2026).

Usage (depuis la racine de mon-projet, sur la branche du lot de fusion) :
  python3 -I <outillage>/fusionner.py "data/Thème/Fiche gardée.md" "data/Thème/Fiche absorbée.md" [--orthographe]
         [--garder 1,3] [--ecarter 2] [--nom "Nom final"] [--date AAAA-MM-JJ]

Règles du PO :
- nom gardé = titre français (VO en alias), orthographe correcte ; même concept dans deux thèmes : thème qui porte le
  plus de questions, mais Géographie et Architecture l'emportent toujours (localisation) ;
- rien n'est supprimé : la fiche absorbée est déplacée (`git mv`) dans `archives/fusions/<Thème>/` ;
- l'historique de l'application suit la fiche gardée : la fusion est inscrite dans `outils/nettoyage/renommages.json`
  (lu par culture-max, CM-070). Une question reprise telle quelle garde son identifiant (même texte affiché).

Ce que fait le script, sur la fiche gardée :
- alias : nom de la fiche absorbée et ses alias ;
- en-tête (seulement avec `--entete`, après relecture : les en-têtes des coquilles sont souvent faux) : indices vides,
  dates, debut/fin, image complétés par ceux de l'absorbée, sans jamais écraser ; un indice qui contient le nom gardé
  n'est pas repris ; les marqueurs de revue de l'absorbée ne sont pas repris ;
- alias : pas pour une copie numérotée (« Invalides 1 ») ;
- questions : celles de l'absorbée sont ajoutées, sauf les doublons (texte proche d'une question gardée, ratio ≥ 0,6) et
  celles qui contiennent le nom gardé, versées dans « Archives questions » avec un commentaire. `--garder` / `--ecarter`
  (rangs dans l'absorbée, à partir de 1) imposent le choix ;
- questions « Question : … » écrites hors section dans l'absorbée (ancien format, que le jeu ignore) : reprises de même ;
- description : reprise si la fiche gardée n'en a pas (sauf `--archiver-description`), sinon versée dans
  « Archives description » ;
- archives et autres sections de l'absorbée ajoutées.
Dans tout le coffre, les liens vers la fiche absorbée pointent vers la fiche gardée (sauf dans les sections Archives,
historique exact). Dans les questions, le texte affiché ne change jamais ([[A]] → [[Gardée|A]]) : l'identifiant de la
question reste le même. Ailleurs, `--orthographe` remplace aussi le texte affiché (nom mal orthographié).

`--nom` renomme ensuite la fiche gardée (même dossier) : ancien nom en alias, liens redirigés, renommage inscrit.
Utile quand le bon thème porte un nom mal orthographié (ex. Sport/Shaquille O'Neil gardée, renommée « Shaquille O'Neal »).

À faire ensuite : relire la fiche gardée (questions et description), lancer les tests, l'audit et le build culture-max.
"""
import argparse
import datetime
import difflib
import glob
import json
import os
import re
import subprocess
import sys
import unicodedata

LIEN = re.compile(r"\[\[([^\]|#]+)(#[^\]|]*)?(?:\|([^\]]+))?\]\]")
SEUIL = 0.6
NE_PAS_REPRENDRE = re.compile(r"^(revue_claude|creation|verifie_\w*|certifi\w*|fusion\w*|culture_g_justification)$")
RENOMMAGES = os.path.join("outils", "nettoyage", "renommages.json")


def norm(t: str) -> str:
    t = re.sub(r"<!--.*?-->", "", t)
    t = LIEN.sub(lambda m: m.group(3) or m.group(1), t)
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


# --- En-tête (édition au niveau du texte, pour préserver la mise en forme du coffre)
def couper(texte: str):
    if not texte.startswith("---\n"):  # fiche sans en-tête (coquille créée par un lien) : en-tête vide
        return "", "---\n" + texte
    fin = texte.index("\n---", 3)
    return texte[4:fin + 1], texte[fin + 1:]


def blocs(fm: str):
    """[[clé, [lignes]]] ; les lignes de suite (« - x », indentées) restent avec leur clé."""
    out = []
    for ligne in fm.split("\n"):
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:", ligne)
        if m:
            out.append([m.group(1), [ligne]])
        elif out:
            out[-1][1].append(ligne)
        elif ligne.strip():
            out.append(["", [ligne]])
    return out


def valeurs(lignes):
    scal = lignes[0].split(":", 1)[1].strip()
    items = [re.sub(r"^\s*-\s*", "", x).strip() for x in lignes[1:] if re.match(r"^\s*-\s*\S", x)]
    return [scal] if scal and not scal.startswith("[") else items or ([scal] if scal not in ("", "[]") else [])


def assembler(bl) -> str:
    t = "\n".join(l for _, lignes in bl for l in lignes).rstrip("\n")
    return t + "\n" if t else ""


# --- Corps
def sections(corps: str):
    """[[titre ou '' pour le début, [lignes]]]"""
    out = [["", []]]
    for ligne in corps.split("\n"):
        if ligne.startswith("###### "):
            out.append([ligne[7:].strip(), [ligne]])
        else:
            out[-1][1].append(ligne)
    return out


def genre(titre: str) -> str:
    t = norm(titre)
    if t.startswith("archives"):
        return "archives questions" if "question" in t else "archives description" if "description" in t else "archives " + t
    if t.startswith("question"):
        return "questions"
    return t


def contenu(lignes):
    return [l for l in lignes[1:] if l.strip()]


def section(secs, g):
    return next((s for s in secs if s[0] and genre(s[0]) == g), None)


def ajouter(secs, g, titre, nouvelles):
    """Ajoute des lignes (séparées par une ligne vide, format du coffre) à la section, créée au besoin."""
    if not nouvelles:
        return
    s = section(secs, g)
    if s is None:
        s = [titre, ["###### " + titre]]
        secs.append(s)
    while len(s[1]) > 1 and not s[1][-1].strip():
        s[1].pop()
    for n in nouvelles:
        s[1] += ["", n]
    s[1].append("")


def lien_vers(texte: str, ancien: str, nouveau: str, theme_ancien: str, garder_libelle: bool) -> str:
    def rempl(m):
        cible = m.group(1).strip()
        if cible not in (ancien, theme_ancien + "/" + ancien):
            return m.group(0)
        ancre, libelle = m.group(2) or "", m.group(3)
        if libelle is None and garder_libelle and cible == ancien and ancien != nouveau:
            libelle = ancien
        if libelle is None and cible != ancien:  # [[Thème/Nom]] : le texte affiché était « Nom »
            libelle = ancien if garder_libelle else None
        return "[[" + nouveau + ancre + ("|" + libelle if libelle and libelle != nouveau else "") + "]]"
    return LIEN.sub(rempl, texte)


def rediriger(racine, ancien, nouveau, theme_ancien, orthographe, exclure=()):
    """Liens [[ancien]] → fiche gardée, dans tout le coffre, hors sections Archives. → nombre de lignes modifiées."""
    n = 0
    for f in glob.glob(os.path.join(racine, "data", "**", "*.md"), recursive=True):
        if os.path.abspath(f) in exclure:
            continue
        t = open(f, encoding="utf-8").read()
        if "[[" + ancien not in t and "[[" + theme_ancien + "/" + ancien not in t:
            continue
        sortie, g = [], ""
        for ligne in t.split("\n"):
            if ligne.startswith("###### "):
                g = genre(ligne[7:])
            elif not g.startswith("archives"):
                l2 = lien_vers(ligne, ancien, nouveau, theme_ancien, garder_libelle=(g == "questions" or not orthographe))
                if l2 != ligne:
                    n += 1
                    ligne = l2
            sortie.append(ligne)
        open(f, "w", encoding="utf-8").write("\n".join(sortie))
    return n


QUESTION_LIBRE = re.compile(r"^\s*Question\s*:\s*(.+)$")


def fusionner_textes(gardee: str, absorbee: str, nom_g: str, nom_a: str, date: str, garder=(), ecarter=(),
                     entete=False, archiver_description=False):
    """Fusion du contenu (pur, testable). → (nouveau texte de la fiche gardée, rapport)."""
    fm_g, corps_g = couper(gardee)
    fm_a, corps_a = couper(absorbee)
    bg, ba = blocs(fm_g), blocs(fm_a)
    cles_g = {k: b for k, b in bg if k}
    rapport = {"alias": [], "entete": [], "questions_ajoutees": [], "questions_archivees": [], "description": ""}
    ng = norm(nom_g)

    # Alias
    deja = {norm(nom_g)} | {norm(x) for x in (valeurs(cles_g["aliases"]) if "aliases" in cles_g else [])}
    nouveaux = []
    for a in [nom_a] + (valeurs(dict((k, b) for k, b in ba)["aliases"]) if any(k == "aliases" for k, _ in ba) else []):
        copie = re.fullmatch(re.escape(norm(nom_g)) + r" \d+", norm(a))  # « Invalides 1 » : pas un alias
        if a and norm(a) not in deja and not copie:
            deja.add(norm(a))
            nouveaux.append(a)
    if nouveaux:
        if "aliases" in cles_g:
            lignes = cles_g["aliases"]
            if lignes[0].split(":", 1)[1].strip():  # « aliases: X » sur une ligne : passage en liste
                anciens = valeurs(lignes)
                lignes[:] = ["aliases:"] + ["  - " + x for x in anciens]
            while len(lignes) > 1 and not lignes[-1].strip():
                lignes.pop()
            lignes += ["  - " + x for x in nouveaux]
        else:
            pos = 1 if bg and bg[0][0] == "tags" else 0
            bg.insert(pos, ["aliases", ["aliases:"] + ["  - " + x for x in nouveaux]])
        rapport["alias"] = nouveaux

    # En-tête : compléter sans écraser
    for k, lignes in (ba if entete else []):
        if not k or k == "aliases" or k == "tags" or NE_PAS_REPRENDRE.match(k):
            continue
        va = valeurs(lignes)
        if not va:
            continue
        if k.startswith("indice") and any(ng and ng in norm(v) for v in va):
            continue
        if k in cles_g:
            if valeurs(cles_g[k]):
                continue
            idx = next(i for i, (kk, _) in enumerate(bg) if kk == k)
            bg[idx][1] = list(lignes)
        else:
            bg.append([k, list(lignes)])
        rapport["entete"].append(k)

    # Corps
    sg, sa = sections(corps_g), sections(corps_a)
    qs_g = [l for l in contenu(section(sg, "questions")[1])] if section(sg, "questions") else []
    qs_a = [l for l in contenu(section(sa, "questions")[1])] if section(sa, "questions") else []
    # « Question : … » écrit hors section (ancien format, ignoré par le jeu) : repris comme question
    qs_a += [m.group(1).strip() for l in sa[0][1] for m in [QUESTION_LIBRE.match(l)] if m]
    qs_g = qs_g + [m.group(1).strip() for l in sg[0][1] for m in [QUESTION_LIBRE.match(l)] if m]
    ajout, archive = [], []
    for i, q in enumerate(qs_a, 1):
        if q.lstrip().startswith("!"):
            continue
        proche = max((difflib.SequenceMatcher(None, norm(q), norm(x)).ratio() for x in qs_g + ajout), default=0)
        if i in ecarter or (i not in garder and (proche >= SEUIL or (ng and re.search(r"\b" + re.escape(ng) + r"\b", norm(q))))):
            motif = "écartée à la main" if i in ecarter else "doublon" if proche >= SEUIL else "contient le nom de la fiche"
            archive.append(re.sub(r"\s*<!--.*?-->\s*$", "", q) + f" <!-- fusion {date} : reprise de « {nom_a} », {motif} -->")
            rapport["questions_archivees"].append([i, motif, q])
        else:
            ajout.append(q)
            rapport["questions_ajoutees"].append([i, q])
    ajouter(sg, "questions", "Questions", ajout)

    # Image
    img = re.compile(r"!\[([^\]]*)\]\((\S*)\)")
    debut_g = sg[0][1]
    a_img = next((m for l in sa[0][1] for m in [img.search(l)] if m and m.group(2)), None)
    g_img = next(((i, m) for i, l in enumerate(debut_g) for m in [img.search(l)] if m), None)
    if entete and a_img and (g_img is None or not g_img[1].group(2)):
        ligne = f"![Image de {nom_g}]({a_img.group(2)})"
        if g_img:
            debut_g[g_img[0]] = ligne
        else:
            debut_g.insert(1, ligne)  # la ligne 0 est la fin de l'en-tête (« --- »)
        rapport["entete"].append("image")

    # Description
    da = contenu(section(sa, "description")[1]) if section(sa, "description") else []
    dg = section(sg, "description")
    if da:
        if not archiver_description and (dg is None or not contenu(dg[1])):
            if dg is None:
                ajouter(sg, "description", "Description", da)
            else:
                ajouter(sg, "description", dg[0], da)
            rapport["description"] = "reprise"
        else:
            ajouter(sg, "archives description", "Archives description", [f"<!-- fusion {date} : description de « {nom_a} » -->"] + da)
            rapport["description"] = "archivée"

    # Archives et autres sections de l'absorbée
    for titre, lignes in sa[1:]:
        g = genre(titre)
        if g in ("questions", "description"):
            continue
        ajouter(sg, g, titre, contenu(lignes))
    ajouter(sg, "archives questions", "Archives questions", archive)

    corps = "\n".join(l for _, lignes in sg for l in lignes)
    return "---\n" + assembler(bg) + corps, rapport


def noter_renommage(racine: str, de: str, vers: str, motif: str, date: str):
    """Inscrit « ancienne fiche → fiche gardée » dans renommages.json (lu par culture-max pour l'historique, CM-070)."""
    chemin = os.path.join(racine, RENOMMAGES)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    table = json.load(open(chemin, encoding="utf-8")) if os.path.exists(chemin) else {"fiches": [], "questions": []}
    table.setdefault("fiches", [])
    table.setdefault("questions", [])
    for e in table["fiches"]:  # une fiche qui avait été renommée vers l'absorbée suit désormais la fiche gardée
        if e["vers"] == de:
            e["vers"] = vers
    table["fiches"] = [e for e in table["fiches"] if e["de"] != de and e["de"] != e["vers"]]
    table["fiches"].append({"de": de, "vers": vers, "motif": motif, "date": date})
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(table, f, ensure_ascii=False, indent=1)
        f.write("\n")


def ajouter_alias(texte: str, nom: str) -> str:
    fm, corps = couper(texte)
    bl = blocs(fm)
    for k, lignes in bl:
        if k == "aliases":
            if norm(nom) not in {norm(x) for x in valeurs(lignes)}:
                if lignes[0].split(":", 1)[1].strip():
                    lignes[:] = ["aliases:"] + ["  - " + x for x in valeurs(lignes)]
                while len(lignes) > 1 and not lignes[-1].strip():
                    lignes.pop()
                lignes.append("  - " + nom)
            break
    else:
        bl.insert(1 if bl and bl[0][0] == "tags" else 0, ["aliases", ["aliases:", "  - " + nom]])
    return "---\n" + assembler(bl) + corps


def cle(chemin: str) -> str:
    rel = os.path.relpath(chemin, "data") if not os.path.isabs(chemin) else chemin
    return rel[:-3].replace(os.sep, "/")


def principal(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("gardee")
    p.add_argument("absorbee")
    p.add_argument("--orthographe", action="store_true", help="hors questions, le texte affiché des liens devient le nom gardé")
    p.add_argument("--garder", default="", help="rangs (dans l'absorbée) des questions à reprendre malgré tout")
    p.add_argument("--ecarter", default="", help="rangs (dans l'absorbée) des questions à archiver")
    p.add_argument("--entete", action="store_true", help="compléter l'en-tête (indices, dates, image) depuis l'absorbée")
    p.add_argument("--archiver-description", action="store_true", help="verser la description de l'absorbée dans les archives même si la gardée n'en a pas")
    p.add_argument("--nom", default="", help="nom final de la fiche gardée (renommage après la fusion)")
    p.add_argument("--date", default=datetime.date.today().isoformat())
    a = p.parse_args(argv)
    rangs = lambda s: {int(x) for x in s.split(",") if x.strip()}
    for c in (a.gardee, a.absorbee):
        assert c.startswith("data/") and c.endswith(".md") and os.path.exists(c), f"fiche introuvable : {c}"
    assert os.path.abspath(a.gardee) != os.path.abspath(a.absorbee), "même fiche"
    nom_g, nom_a = os.path.basename(a.gardee)[:-3], os.path.basename(a.absorbee)[:-3]
    theme_a = a.absorbee.split("/")[1]
    texte, rapport = fusionner_textes(open(a.gardee, encoding="utf-8").read(), open(a.absorbee, encoding="utf-8").read(),
                                      nom_g, nom_a, a.date, rangs(a.garder), rangs(a.ecarter), a.entete, a.archiver_description)
    open(a.gardee, "w", encoding="utf-8").write(texte)
    archive = os.path.join("archives", "fusions", theme_a, nom_a + ".md")
    if os.path.exists(archive):
        archive = archive[:-3] + f" ({a.date}).md"
    os.makedirs(os.path.dirname(archive), exist_ok=True)
    subprocess.check_call(["git", "mv", a.absorbee, archive])
    n = rediriger(".", nom_a, nom_g, theme_a, a.orthographe) if (nom_a, theme_a) != (nom_g, a.gardee.split("/")[1]) else 0
    noter_renommage(".", cle(a.absorbee), cle(a.gardee), "fusion", a.date)
    final = a.gardee
    if a.nom and a.nom != nom_g:
        final = os.path.join(os.path.dirname(a.gardee), a.nom + ".md")
        assert not glob.glob(os.path.join("data", "**", glob.escape(a.nom) + ".md"), recursive=True), f"une fiche « {a.nom} » existe déjà"
        subprocess.check_call(["git", "mv", a.gardee, final])
        t = ajouter_alias(open(final, encoding="utf-8").read(), nom_g).replace("![Image de " + nom_g + "]", "![Image de " + a.nom + "]")
        open(final, "w", encoding="utf-8").write(t)
        n += rediriger(".", nom_g, a.nom, a.gardee.split("/")[1], a.orthographe)
        noter_renommage(".", cle(a.gardee), cle(final), "renommage", a.date)
        # l'alias « nom final » éventuellement repris de l'absorbée n'a plus lieu d'être
        t = open(final, encoding="utf-8").read()
        t = re.sub(r"\n  - " + re.escape(a.nom) + r"(?=\n)", "", t, count=1)
        open(final, "w", encoding="utf-8").write(t)
        fm_final = blocs(couper(t)[0])
        rapport["indices_avec_nom"] = [v for k, l in fm_final if k.startswith("indice") for v in valeurs(l) if norm(a.nom) in norm(v)]
    print(json.dumps({"gardee": cle(final), "absorbee": cle(a.absorbee), "archive": archive, "liens": n, **rapport},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(principal())
