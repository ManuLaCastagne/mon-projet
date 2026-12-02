#!/usr/bin/env python3
"""CM-038 — Pique d'acquisition : 5 émissions de Questions pour un champion (chaîne YouTube officielle).

À lancer sur l'iMac (Apple Silicon). Pour chaque émission, on compare deux façons d'obtenir le texte :
  1. les sous-titres YouTube (manuels s'il y en a, sinon automatiques), sans télécharger la vidéo ;
  2. une transcription locale de la piste audio avec MLX Whisper (large-v3-turbo).
Puis on mesure les temps, la taille et l'accord entre les deux textes.

Ce qui sort :
  - dans ~/CultureMax-corpus/ (hors du dépôt, jamais versionné) : sous-titres, audio, transcriptions.
    Ces copies servent à l'extraction (CM-039) puis seront détruites ;
  - dans outils/jeux_tv/resultats/ (versionné) : uniquement des mesures et des identifiants, aucun texte
    d'émission.

Reprise : une étape déjà faite (fichier présent) n'est pas refaite. On peut relancer après une coupure.

Usage :
  python cm038_acquisition.py                      # cherche les 5 dernières émissions complètes
  python cm038_acquisition.py --chaine URL          # en partant de l'adresse de la chaîne
  python cm038_acquisition.py --videos URL1 URL2    # émissions choisies à la main
  python cm038_acquisition.py --francetv URL        # en plus : essai sur une émission France.tv (TLMVPSP)
  python cm038_acquisition.py --sans-whisper        # sous-titres seulement
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import platform
import re
import time
import unicodedata
from pathlib import Path

ICI = Path(__file__).resolve().parent
RESULTATS = ICI / "resultats"
CORPUS = Path.home() / "CultureMax-corpus"
MODELE = "mlx-community/whisper-large-v3-turbo"
DUREE_MIN = 15 * 60  # une émission complète, pas un extrait
NOM_CHAINE = re.compile(r"questions\s+pour\s+un\s+champion", re.I)


# --- Texte : sous-titres WebVTT -> texte propre --------------------------------------------------------

def vtt_en_texte(vtt: str) -> str:
    """Texte d'un fichier WebVTT, sans horodatages ni balises.

    Les sous-titres automatiques de YouTube répètent chaque ligne dans le repère suivant (défilement) :
    on ne garde une ligne que si elle n'est pas identique à la précédente.
    """
    lignes, avant = [], None
    for l in vtt.splitlines():
        l = l.strip()
        if not l or l == "WEBVTT" or "-->" in l or re.match(r"^(Kind|Language|NOTE|STYLE)\b", l) or l.isdigit():
            continue
        l = re.sub(r"<[^>]+>", "", l)
        l = re.sub(r"&nbsp;", " ", l).strip()
        if l and l != avant:
            lignes.append(l)
        avant = l or avant
    return " ".join(lignes)


def mots(texte: str) -> list[str]:
    t = unicodedata.normalize("NFD", texte.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+", t)


def accord(a: str, b: str) -> float:
    """Proportion de mots communs, dans l'ordre (0 à 1). Mesure grossière, suffisante pour comparer."""
    ma, mb = mots(a), mots(b)
    if not ma or not mb:
        return 0.0
    return round(difflib.SequenceMatcher(None, ma, mb, autojunk=False).ratio(), 3)


def indices_questions(texte: str) -> dict:
    """Repères bruts du format QPUC, pour estimer le volume avant l'extraction (CM-039)."""
    m = mots(texte)
    return {
        "mots": len(m),
        "points_interrogation": texte.count("?"),
        "top": sum(1 for x in m if x == "top"),
        "je_suis": len(re.findall(r"\bje suis\b", " ".join(m))),
    }


# --- Choix des émissions ----------------------------------------------------------------------------------

def est_emission(entree: dict) -> bool:
    chaine = entree.get("channel") or entree.get("uploader") or ""
    return bool(NOM_CHAINE.search(chaine)) and (entree.get("duration") or 0) >= DUREE_MIN


def lister(n: int, chaine: str | None) -> list[dict]:
    import yt_dlp

    source = (chaine.rstrip("/") + "/videos") if chaine else "ytsearch40:Questions pour un champion émission Samuel Étienne"
    with yt_dlp.YoutubeDL({"quiet": True, "extract_flat": "in_playlist", "playlistend": 40}) as ydl:
        info = ydl.extract_info(source, download=False)
    retenues = []
    for e in info.get("entries") or []:
        if chaine and not e.get("channel"):
            e["channel"] = info.get("channel") or info.get("uploader") or ""
        if est_emission(e):
            retenues.append({"id": e["id"], "url": f"https://www.youtube.com/watch?v={e['id']}"})
        if len(retenues) == n:
            break
    return retenues


# --- Une émission -------------------------------------------------------------------------------------------

def chrono(f, *a, **k):
    t0 = time.perf_counter()
    r = f(*a, **k)
    return r, round(time.perf_counter() - t0, 1)


def meta_et_sous_titres(url: str, dossier: Path) -> dict:
    import yt_dlp

    opts = {
        "quiet": True, "skip_download": True, "writesubtitles": True, "writeautomaticsub": True,
        "subtitleslangs": ["fr", "fr-FR", "fr-orig"], "subtitlesformat": "vtt",
        "outtmpl": str(dossier / "st.%(ext)s"),
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
    vtt = sorted(dossier.glob("st*.vtt"))
    return {
        "titre": info.get("title"), "chaine": info.get("channel") or info.get("uploader"),
        "date": info.get("upload_date"), "duree_s": info.get("duration"),
        "sous_titres_manuels": sorted(k for k in (info.get("subtitles") or {}) if k.startswith("fr")),
        "sous_titres_auto": sorted(k for k in (info.get("automatic_captions") or {}) if k.startswith("fr")),
        "fichier_vtt": vtt[0].name if vtt else None,
    }


def audio(url: str, dossier: Path) -> Path:
    import yt_dlp

    deja = sorted(dossier.glob("audio.*"))
    if deja:
        return deja[0]
    with yt_dlp.YoutubeDL({"quiet": True, "format": "bestaudio/best", "outtmpl": str(dossier / "audio.%(ext)s")}) as ydl:
        ydl.extract_info(url, download=True)
    return sorted(dossier.glob("audio.*"))[0]


def whisper(chemin: Path, sortie: Path) -> dict:
    import mlx_whisper

    r = mlx_whisper.transcribe(str(chemin), path_or_hf_repo=MODELE, language="fr")
    segments = [{"debut": round(s["start"], 1), "fin": round(s["end"], 1), "texte": s["text"].strip()} for s in r["segments"]]
    sortie.write_text(json.dumps(segments, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"segments": len(segments)}


def traiter(url: str, ident: str, avec_whisper: bool) -> dict:
    dossier = CORPUS / ident
    dossier.mkdir(parents=True, exist_ok=True)
    m = {"id": ident, "url": url}
    fiche = dossier / "mesures.json"
    if fiche.exists():
        m = json.loads(fiche.read_text(encoding="utf-8"))
    try:
        if "titre" not in m:
            info, m["t_sous_titres_s"] = chrono(meta_et_sous_titres, url, dossier)
            m.update(info)
        if m.get("fichier_vtt"):
            st = vtt_en_texte((dossier / m["fichier_vtt"]).read_text(encoding="utf-8"))
            (dossier / "sous_titres.txt").write_text(st, encoding="utf-8")
            m["sous_titres"] = indices_questions(st)
        if avec_whisper and "whisper" not in m:
            chemin, m["t_audio_s"] = chrono(audio, url, dossier)
            m["audio_mo"] = round(chemin.stat().st_size / 1e6, 1)
            res, m["t_whisper_s"] = chrono(whisper, chemin, dossier / "whisper.json")
            texte = " ".join(s["texte"] for s in json.loads((dossier / "whisper.json").read_text(encoding="utf-8")))
            (dossier / "whisper.txt").write_text(texte, encoding="utf-8")
            m["whisper"] = {**res, **indices_questions(texte)}
            if m.get("duree_s"):
                m["whisper"]["facteur_temps_reel"] = round(m["duree_s"] / max(m["t_whisper_s"], 0.1), 1)
        if (dossier / "sous_titres.txt").exists() and (dossier / "whisper.txt").exists():
            m["accord_sous_titres_whisper"] = accord((dossier / "sous_titres.txt").read_text(encoding="utf-8"),
                                                    (dossier / "whisper.txt").read_text(encoding="utf-8"))
        m.pop("erreur", None)
    except Exception as e:  # on note et on passe à la suite : la pique doit dire ce qui ne marche pas
        m["erreur"] = f"{type(e).__name__}: {str(e)[:300]}"
    fiche.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    return m


# --- Rapport ---------------------------------------------------------------------------------------------------

def rapport(mesures: list[dict]) -> str:
    l = [f"# CM-038 — mesures d'acquisition ({dt.date.today():%d/%m/%Y})", "",
         f"Machine : {platform.machine()} · {platform.mac_ver()[0] or platform.system()} · modèle {MODELE}", "",
         "| Émission | Durée | Sous-titres | Mots ST | Whisper (s) | ×temps réel | Mots W | Accord ST/W | « ? » W | Erreur |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for m in mesures:
        st, w = m.get("sous_titres") or {}, m.get("whisper") or {}
        sorte = "manuels" if m.get("sous_titres_manuels") else ("auto" if m.get("sous_titres_auto") else "aucun")
        l.append(f"| {m.get('date') or ''} {m['id']} | {round((m.get('duree_s') or 0) / 60)} min | {sorte} | {st.get('mots', '')} | "
                 f"{m.get('t_whisper_s', '')} | {w.get('facteur_temps_reel', '')} | {w.get('mots', '')} | "
                 f"{m.get('accord_sous_titres_whisper', '')} | {w.get('points_interrogation', '')} | {m.get('erreur', '')} |")
    return "\n".join(l) + "\n"


def principal() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--episodes", type=int, default=5)
    p.add_argument("--chaine", help="adresse de la chaîne YouTube officielle (sinon : recherche)")
    p.add_argument("--videos", nargs="*", help="adresses d'émissions choisies à la main")
    p.add_argument("--francetv", help="adresse d'une émission France.tv à essayer (TLMVPSP)")
    p.add_argument("--sans-whisper", action="store_true")
    a = p.parse_args()

    CORPUS.mkdir(exist_ok=True)
    RESULTATS.mkdir(exist_ok=True)
    liste = CORPUS / "episodes.json"
    if a.videos:
        episodes = [{"id": re.sub(r".*[?&]v=([\w-]{11}).*", r"\1", u), "url": u} for u in a.videos]
    elif liste.exists():
        episodes = json.loads(liste.read_text(encoding="utf-8"))
    else:
        episodes = lister(a.episodes, a.chaine)
        if not episodes:
            raise SystemExit("Aucune émission complète trouvée. Relance avec --chaine <adresse de la chaîne officielle> ou --videos.")
    liste.write_text(json.dumps(episodes, ensure_ascii=False, indent=1), encoding="utf-8")

    mesures = []
    for i, e in enumerate(episodes, 1):
        print(f"[{i}/{len(episodes)}] {e['url']}", flush=True)
        mesures.append(traiter(e["url"], e["id"], not a.sans_whisper))
    if a.francetv:
        print(f"[France.tv] {a.francetv}", flush=True)
        mesures.append(traiter(a.francetv, "francetv-" + re.sub(r"\W+", "-", a.francetv.rstrip("/").split("/")[-1])[:60], not a.sans_whisper))

    # Seules les mesures sont versionnées : aucun texte d'émission ne sort de ~/CultureMax-corpus.
    garde = ("id", "url", "titre", "date", "duree_s", "sous_titres_manuels", "sous_titres_auto", "t_sous_titres_s", "sous_titres",
             "t_audio_s", "audio_mo", "t_whisper_s", "whisper", "accord_sous_titres_whisper", "erreur")
    (RESULTATS / "mesures_cm038.json").write_text(
        json.dumps([{k: m[k] for k in garde if k in m} for m in mesures], ensure_ascii=False, indent=1), encoding="utf-8")
    (RESULTATS / "rapport_cm038.md").write_text(rapport(mesures), encoding="utf-8")
    print("\n" + rapport(mesures))
    print(f"Mesures : {RESULTATS}/rapport_cm038.md — textes (non versionnés) : {CORPUS}")


if __name__ == "__main__":
    principal()
