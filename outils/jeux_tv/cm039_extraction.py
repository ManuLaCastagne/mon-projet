#!/usr/bin/env python3
"""CM-039 — Extraction locale des questions et réponses d'une émission de QPUC, et évaluation.

À lancer sur l'iMac, après cm038_acquisition.py. Rien ne part vers une IA en ligne : 0 jeton Claude.

Étapes, pour chaque émission de ~/CultureMax-corpus/<id>/ :
  1. Transcription Whisper (whisper.json) réparée : les passages où Whisper a « décroché » (segments vides,
     répétitions, caractères non latins) sont remplacés par les sous-titres YouTube du même moment.
  2. Découpage en fenêtres horodatées qui se chevauchent.
  3. Un petit modèle local (MLX) liste, fenêtre par fenêtre, les questions posées et la réponse confirmée en
     plateau. Consigne stricte : pas de réponse si l'extrait ne la donne pas (null), jamais d'invention.
  4. Fusion des doublons entre fenêtres, puis extraction.json (reste sur l'iMac, avec les textes).
  5. Évaluation contre l'émission de référence validée par le PO (reference/<id>.json) : questions
     trouvées, réponses justes, réponses inventées. Seuls les chiffres vont dans resultats/.

Usage :
  python cm039_extraction.py                       # toutes les émissions du corpus, puis évaluation
  python cm039_extraction.py --emission TV0p1syaDYU
  python cm039_extraction.py --modele mlx-community/Qwen2.5-7B-Instruct-4bit
  python cm039_extraction.py --evaluer-seulement   # réévalue l'extraction existante
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import re
import time
import unicodedata
from pathlib import Path

ICI = Path(__file__).resolve().parent
CORPUS = Path.home() / "CultureMax-corpus"
REFERENCE = ICI / "reference"
RESULTATS = ICI / "resultats"
MODELE = "mlx-community/Qwen2.5-7B-Instruct-4bit"
TAILLE_FENETRE = 70      # segments par fenêtre (≈ 2 à 3 minutes d'émission)
RECOUVREMENT = 15        # segments repris d'une fenêtre à la suivante (une question à cheval n'est pas perdue)


# --- 1. Transcription réparée -------------------------------------------------------------------------------

def _secondes(h: str) -> float:
    p = h.replace(",", ".").split(":")
    return sum(float(x) * 60 ** i for i, x in enumerate(reversed(p)))


def reperes_vtt(vtt: str) -> list[dict]:
    """Repères horodatés des sous-titres YouTube, sans les répétitions du défilement automatique."""
    res, avant, debut = [], None, None
    for l in vtt.splitlines():
        l = l.strip()
        m = re.match(r"^(\d[\d:.,]+)\s*-->\s*(\d[\d:.,]+)", l)
        if m:
            debut = _secondes(m.group(1))
            continue
        if not l or l == "WEBVTT" or debut is None or re.match(r"^(Kind|Language|NOTE|STYLE)\b", l):
            continue
        t = re.sub(r"<[^>]+>", "", l).replace("&nbsp;", " ").strip()
        if t and t != avant:
            res.append({"debut": round(debut, 1), "texte": t, "source": "st"})
        avant = t or avant
    return res


NON_LATIN = re.compile(r"[Ѐ-ӿ֐-ۿ฀-๿぀-ヿ㐀-鿿가-힯]")


def douteux(segments: list[dict]) -> list[tuple[float, float]]:
    """Plages où Whisper a décroché : segment vide, caractères non latins, même texte court répété 4 fois ou plus."""
    marques = [False] * len(segments)
    for i, s in enumerate(segments):
        t = s["texte"].strip()
        if not t or NON_LATIN.search(t):
            marques[i] = True
    i = 0
    while i < len(segments):
        j = i
        while j + 1 < len(segments) and segments[j + 1]["texte"].strip() == segments[i]["texte"].strip():
            j += 1
        if j - i >= 3 and len(segments[i]["texte"].strip()) < 25:  # 4 fois ou plus (« Ducasse » x3 est normal)
            for k in range(i, j + 1):
                marques[k] = True
        i = j + 1
    plages = []
    for i, m in enumerate(marques):
        if not m:
            continue
        a, b = segments[i]["debut"], segments[i].get("fin", segments[i]["debut"])
        if plages and a - plages[-1][1] <= 5:
            plages[-1] = (plages[-1][0], max(plages[-1][1], b))
        else:
            plages.append((a, b))
    return plages


def reparer(segments: list[dict], reperes: list[dict], trou: float = 4.0) -> tuple[list[dict], list[tuple[float, float]]]:
    """Complète Whisper par les sous-titres du même moment, là où il a décroché ou s'est tu.

    1. Les segments des plages douteuses sont écartés.
    2. Partout où il reste un silence de plus de `trou` secondes entre deux segments Whisper (plage écartée, ou
       passage que Whisper n'a pas transcrit), on insère les sous-titres YouTube de cet intervalle.
    3. Même chose pour un segment « étiré » (moins d'un mot par seconde sur 3 s ou plus) : Whisper en garde le
       texte, les sous-titres y ajoutent ce qu'il a sauté.
    """
    plages = douteux(segments)
    dedans = lambda t: any(a - 1 <= t <= b + 1 for a, b in plages)
    garde = [dict(s, source="whisper") for s in segments if not dedans(s["debut"])]
    trous, fin_prec = [], 0.0
    for s in garde:
        if s["debut"] - fin_prec > trou:
            trous.append((fin_prec, s["debut"]))
        duree = s.get("fin", s["debut"]) - s["debut"]
        if duree >= 3 and len(s["texte"].split()) / duree < 1.0:  # segment « étiré » : Whisper a sauté de la parole
            trous.append((s["debut"], s["fin"]))
        fin_prec = max(fin_prec, s.get("fin", s["debut"]))
    if reperes and reperes[-1]["debut"] - fin_prec > trou:
        trous.append((fin_prec, reperes[-1]["debut"] + 1))
    marge = 1.5  # les horodatages de Whisper et des sous-titres ne coïncident pas à la seconde près
    ajout = [r for r in reperes if any(a - marge <= r["debut"] < b + marge for a, b in trous)]
    return sorted(garde + ajout, key=lambda s: s["debut"]), plages


# --- 2 et 3. Fenêtres et modèle local -------------------------------------------------------------------------

def fenetres(segments: list[dict], taille: int = TAILLE_FENETRE, recouvrement: int = RECOUVREMENT) -> list[str]:
    pas = max(1, taille - recouvrement)
    res = []
    for i in range(0, max(1, len(segments) - recouvrement), pas):
        bloc = segments[i:i + taille]
        res.append("\n".join(f"[{int(s['debut'])}] {s['texte'].strip()}" for s in bloc if s["texte"].strip()))
    return res


CONSIGNE = """Voici un extrait horodaté (en secondes) de la transcription automatique d'une émission de « Questions pour un champion ». La transcription contient des fautes.

Liste TOUTES les questions de culture générale que l'animateur pose aux candidats dans cet extrait : manche « 9 points gagnants », jeux décisifs, « 4 à la suite » (questions rapides en rafale) et face-à-face (indices « Je suis… » : tous les indices d'un même mystère forment UNE seule question). Compte aussi les questions coupées par un buzzer.

Ignore : la publicité, les cadeaux, la question posée aux téléspectateurs par SMS, les présentations et la conversation.

Pour chaque question, donne :
- "t" : le nombre entre crochets de la ligne où la question commence ;
- "question" : un résumé de la question en 20 mots au plus, avec tes propres mots ;
- "reponse" : la bonne réponse, seulement si l'extrait la donne (confirmation de l'animateur, bonne réponse validée, ou réponse donnée après une erreur). Corrige l'orthographe d'un nom propre mal transcrit si tu en es sûr. Si l'extrait ne permet pas de connaître la réponse, mets null. N'invente jamais une réponse ;
- "confiance" : "haute", "moyenne" ou "basse".

Réponds uniquement par un tableau JSON, sans texte autour. S'il n'y a aucune question, réponds [].

Extrait :
"""


class ModeleLocal:
    def __init__(self, depot: str):
        from mlx_lm import load  # import tardif : les tests tournent sans MLX
        self.modele, self.tok = load(depot)

    def __call__(self, extrait: str) -> str:
        from mlx_lm import generate
        messages = [{"role": "user", "content": CONSIGNE + extrait}]
        prompt = self.tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        return generate(self.modele, self.tok, prompt=prompt, max_tokens=1500, verbose=False)


def lire_json(sortie: str) -> list[dict]:
    """Tableau JSON tiré de la réponse du modèle, même entouré de texte ou de ```json ; [] si illisible."""
    m = re.search(r"\[.*\]", sortie, re.S)
    if not m:
        return []
    try:
        v = json.loads(m.group(0))
    except json.JSONDecodeError:
        return []
    res = []
    for x in v if isinstance(v, list) else []:
        if isinstance(x, dict) and isinstance(x.get("t"), (int, float)) and x.get("question"):
            r = x.get("reponse")
            res.append({"t": int(x["t"]), "question": str(x["question"]).strip(),
                        "reponse": str(r).strip() if r not in (None, "", "null", "?") else None,
                        "confiance": x.get("confiance") if x.get("confiance") in ("haute", "moyenne", "basse") else "basse"})
    return res


# --- 4. Fusion -----------------------------------------------------------------------------------------------

ARTICLES = re.compile(r"^(le|la|les|l|un|une|des|du|de la|de l|d)\s+")


def norm(t: str | None) -> str:
    t = unicodedata.normalize("NFD", (t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    return ARTICLES.sub("", t)


def meme_reponse(a: str | None, b: str | None) -> bool:
    a, b = norm(a), norm(b)
    if not a or not b:
        return False
    if a == b or (len(a) >= 4 and a in b) or (len(b) >= 4 and b in a):
        return True
    ma, mb = set(a.split()), set(b.split())
    if ma & mb and len(ma & mb) / len(ma | mb) >= 0.5:
        return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.8


def fusionner(items: list[dict], ecart: int = 60) -> list[dict]:
    """Une question vue dans deux fenêtres qui se chevauchent n'est gardée qu'une fois (la mieux renseignée)."""
    rang = {"haute": 0, "moyenne": 1, "basse": 2}
    res: list[dict] = []
    for x in sorted(items, key=lambda x: x["t"]):
        double = next((y for y in res if abs(y["t"] - x["t"]) <= ecart and (
            meme_reponse(x["reponse"], y["reponse"]) or (abs(y["t"] - x["t"]) <= 3 and difflib.SequenceMatcher(
                None, norm(x["question"]), norm(y["question"])).ratio() >= 0.6))), None)
        if double is None:
            res.append(dict(x))
        elif (double["reponse"] is None and x["reponse"]) or rang[x["confiance"]] < rang[double["confiance"]]:
            double.update({k: v for k, v in x.items() if k != "t"})
    return res


# --- 5. Évaluation -------------------------------------------------------------------------------------------

def evaluer(extraction: list[dict], reference: dict, ecart: int = 60) -> dict:
    cibles = [q for q in reference["questions"] if q["cible"]]
    libres = list(range(len(extraction)))
    trouvees, justes, fausses, sans_rep, details = 0, 0, 0, 0, []
    for q in cibles:
        proches = [i for i in libres if abs(extraction[i]["t"] - q["t"]) <= ecart]
        bonne = next((i for i in sorted(proches, key=lambda i: abs(extraction[i]["t"] - q["t"]))
                      if meme_reponse(extraction[i]["reponse"], q["reponse"])), None)
        if bonne is None:
            pres = [i for i in proches if abs(extraction[i]["t"] - q["t"]) <= 20]
            bonne = min(pres, key=lambda i: abs(extraction[i]["t"] - q["t"])) if pres else None
        if bonne is None:
            details.append({"n": q["n"], "attendu": q["reponse"], "statut": "manquée"})
            continue
        libres.remove(bonne)
        trouvees += 1
        r = extraction[bonne]["reponse"]
        if meme_reponse(r, q["reponse"]):
            justes += 1
            statut = "juste"
        elif r is None:
            sans_rep += 1
            statut = "sans réponse"
        else:
            fausses += 1
            statut = "fausse"
        details.append({"n": q["n"], "attendu": q["reponse"], "extrait": r, "statut": statut})
    exclues = [q for q in reference["questions"] if not q["cible"]]
    en_trop = [extraction[i] for i in libres]
    hors_ref = [x for x in en_trop if not any(abs(x["t"] - q["t"]) <= 20 for q in exclues)]
    return {
        "cibles": len(cibles), "trouvees": trouvees, "taux_questions": round(trouvees / len(cibles), 3),
        "reponses_justes": justes, "reponses_fausses": fausses, "sans_reponse": sans_rep,
        "taux_reponses_justes": round(justes / trouvees, 3) if trouvees else 0.0,
        "en_trop": len(hors_ref), "details": details,
        "en_trop_details": [{"t": x["t"], "reponse": x["reponse"]} for x in hors_ref],
    }


# --- Orchestration ---------------------------------------------------------------------------------------------

def extraire(dossier: Path, modele) -> dict:
    segments = json.loads((dossier / "whisper.json").read_text(encoding="utf-8"))
    vtt = sorted(dossier.glob("st*.vtt"))
    reperes = reperes_vtt(vtt[0].read_text(encoding="utf-8")) if vtt else []
    repares, plages = reparer(segments, reperes)
    t0, items, fen = time.perf_counter(), [], fenetres(repares)
    for i, f in enumerate(fen, 1):
        t1 = time.perf_counter()
        lus = lire_json(modele(f))
        items += lus
        print(f"  fenêtre {i}/{len(fen)} : {len(lus)} question(s) en {time.perf_counter() - t1:.0f} s", flush=True)
    res = fusionner(items)
    (dossier / "extraction.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"questions": len(res), "plages_reparees": [[round(a), round(b)] for a, b in plages],
            "t_extraction_s": round(time.perf_counter() - t0, 1)}


def rapport(mesures: dict, evaluation: dict | None, modele: str) -> str:
    l = [f"# CM-039 — extraction locale ({dt.date.today():%d/%m/%Y})", "", f"Modèle : {modele}", "",
         "| Émission | Questions extraites | Plages réparées | Temps (s) |", "|---|---|---|---|"]
    for e, m in mesures.items():
        l.append(f"| {e} | {m.get('questions', '')} | {len(m.get('plages_reparees', []))} | {m.get('t_extraction_s', '')} | {m.get('erreur', '')}")
    if evaluation:
        ev = evaluation
        l += ["", "## Évaluation sur l'émission de référence", "",
              f"- Questions trouvées : {ev['trouvees']} / {ev['cibles']} ({ev['taux_questions']:.0%}) — critère ≥ 90 %",
              f"- Réponses justes : {ev['reponses_justes']} / {ev['trouvees']} ({ev['taux_reponses_justes']:.0%}) — critère ≥ 95 %",
              f"- Réponses fausses : {ev['reponses_fausses']} — critère : aucune invention",
              f"- Sans réponse (le modèle s'est abstenu) : {ev['sans_reponse']}",
              f"- Questions en trop (absentes de la référence) : {ev['en_trop']}", "",
              "| N° | Attendu | Extrait | Statut |", "|---|---|---|---|"]
        l += [f"| {d['n']} | {d['attendu']} | {d.get('extrait') or ''} | {d['statut']} |" for d in ev["details"] if d["statut"] != "juste"]
    return "\n".join(l) + "\n"


def principal() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--emission", help="identifiant d'une seule émission")
    p.add_argument("--modele", default=MODELE)
    p.add_argument("--evaluer-seulement", action="store_true")
    a = p.parse_args()
    dossiers = [CORPUS / a.emission] if a.emission else sorted(d for d in CORPUS.iterdir() if (d / "whisper.json").exists())
    mesures, modele = {}, None
    if not a.evaluer_seulement:
        print(f"Chargement du modèle {a.modele} (téléchargé une seule fois, environ 4,5 Go)…", flush=True)
        try:
            modele = ModeleLocal(a.modele)
        except Exception as e:  # le rapport garde la trace de l'échec, au lieu d'un terminal refermé
            mesures["modele"] = {"erreur": f"chargement impossible — {type(e).__name__}: {str(e)[:300]}"}
            dossiers = []
        for d in dossiers:
            print(f"[{d.name}]", flush=True)
            try:
                mesures[d.name] = extraire(d, modele)
            except Exception as e:
                mesures[d.name] = {"erreur": f"{type(e).__name__}: {str(e)[:200]}"}
    evaluation = None
    for ref in REFERENCE.glob("*.json"):
        ext = CORPUS / ref.stem / "extraction.json"
        if ext.exists():
            evaluation = evaluer(json.loads(ext.read_text(encoding="utf-8")), json.loads(ref.read_text(encoding="utf-8")))
    RESULTATS.mkdir(exist_ok=True)
    texte = rapport(mesures, evaluation, a.modele)
    (RESULTATS / "rapport_cm039.md").write_text(texte, encoding="utf-8")
    print("\n" + texte)


if __name__ == "__main__":
    principal()
