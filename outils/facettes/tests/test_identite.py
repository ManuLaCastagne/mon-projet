import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import identite as I  # noqa: E402


def test_formes_et_metiers_dans_la_forme_de_la_fiche():
    assert I.formes("acteur ou actrice de cinéma") == ["acteur de cinéma", "actrice de cinéma"]
    t = "Quelle actrice française a joué dans… Elle est aussi réalisatrice depuis 2010."
    assert I.metiers(["acteur ou actrice", "acteur ou actrice de cinéma", "réalisateur ou réalisatrice de cinéma", "scénariste"], t) == ["actrice", "réalisatrice"]
    assert I.metiers(["artiste", "artiste peintre", "graveur ou graveuse d'estampes"], "Quel peintre du XVIIIe…") == ["peintre"]
    assert I.metiers(["archevêque", "pape", "personnalité politique"], "Quel pape polonais…") == ["pape"]
    assert I.metiers(["joueur ou joueuse de basket-ball"], "Quel pivot de la NBA…") == []
    assert I.metiers(["acteur ou actrice"], "Elle tourne avec l'acteur Alain Delon.") == []
    assert I.metiers(["acteur ou actrice"], "Elle tourne avec le réalisateur [[Jean Renoir]], puis comme acteur Pierre X.") == []
    assert I.metiers(["compositeur ou compositrice"], "Son chef-d'œuvre Carmen") == []
    assert I.metiers(["chef d'orchestre", "joueur ou joueuse de rugby à XV"], "Quel chef d'orchestre, ancien joueur…") == ["chef d'orchestre"]
    assert I.metiers(["prêtre catholique", "pape"], "Quel pape catholique…") == ["pape"]
    assert I.metiers(["écrivain ou écrivaine"], "Quel ecrivain") == ["écrivain"]
    assert I.metiers(["sportif ou sportive", "street artist"], "Quel sportif, street artist…") == ["street artist"]


def test_ecrire_fiche_n_ecrase_rien_et_insere_avant_le_score():
    t = "---\ntags:\n  - Art\nnationalite:\n  - Belgique\nculture_g_score: 64\n---\n\n###### Questions\n\nQ ?\n"
    n, aj = I.ecrire_fiche(t, {"nationalite": ["France"], "metier": ["peintre"], "lieu_naissance": "Valenciennes"})
    assert aj == ["metier", "lieu_naissance"]
    assert "  - Belgique\nmetier:\n  - \"peintre\"\nlieu_naissance:\n  - \"Valenciennes\"\nidentite: a_verifier\nculture_g_score: 64" in n
    assert n.endswith("---\n\n###### Questions\n\nQ ?\n")
    assert I.ecrire_fiche(n, {"metier": ["graveur"]}) == (n, [])
    assert I.ecrire_fiche("Q ?\n", {"metier": ["x"]}) == ("Q ?\n", [])


def test_proprietes_selon_la_nature():
    oeuvre = {"nature": "œuvre écrite", "auteurs": ["Émile Zola", "Inconnu"], "pays": ["France"]}
    assert I.proprietes(oeuvre, "", {"Émile Zola"}) == {"auteur": ["[[Émile Zola]]"], "pays": ["France"]}
    lieu = {"nature": "lieu", "pays": ["France"], "region": "Loire-Atlantique"}
    assert I.proprietes(lieu, "", set()) == {"pays": ["France"], "region": "Loire-Atlantique"}
    assert I.proprietes({"nature": "notion"}, "", set()) == {}


def test_le_domaine_n_est_pas_un_metier_et_un_pays_n_est_pas_en_lui_meme():
    assert I.metiers(["acteur ou actrice de cinéma", "musicien ou musicienne de jazz"], "le cinéma et le jazz") == []
    assert I.proprietes({"nature": "lieu", "nom": "Koweït", "pays": ["Koweït"]}, "", set()) == {}


def test_nationalites_modernes_et_ordre_de_la_fiche():
    f = {"nationalites_detail": ["France", "Empire russe", "duché de Varsovie"]}
    assert I.nationalites(f, "Quel compositeur polonais…", {"France", "Russie", "Pologne"}) == ["Pologne", "France"]
    assert I.nationalites({"nationalites_detail": ["Empire russe", "France"]}, "Quelle physicienne…", {"France", "Russie"}) == ["France"]
    assert I.nationalites({"nationalites_detail": ["royaume d'Angleterre"]}, "", {"Royaume-Uni"}) == ["Angleterre"]
    assert I.nationalites({"nationalites_detail": ["Athènes", "Hambourg"]}, "", {"Grèce"}) == []


def test_garde_fou_de_rattachement():
    assert not I.coherent("Anatomie/Zygomatiques", {"nature": "film"}, "")
    assert not I.coherent("Musique/X", {"nature": "lieu"}, "Quelle chanson… Quelle chanson de Daho…")
    assert I.coherent("Cinéma/X", {"nature": "film"}, "Quel film de 1985…")


def test_exclues_existent_dans_les_facettes():
    import json
    fac = json.loads((Path(__file__).resolve().parents[1] / "resultats" / "facettes_coffre.json").read_text(encoding="utf-8"))
    assert [k for k in I.EXCLUES if k not in fac] == []


def test_suites_seconde_qa():
    assert I.coherent("Cinéma/Brad Pitt", {"nature": "personne"}, "Dans quel film… Quel film…")
    assert I.metiers(["acteur ou actrice", "réalisateur ou réalisatrice"], "Quel réalisateur a reçu l'Oscar de la meilleure actrice pour…") == ["réalisateur"]
    assert I.proprietes({"nature": "film", "pays": ["Allemagne", "Italie", "États-Unis"]}, "Quel film américain, tourné en Italie…", set()) == {"pays": ["États-Unis"]}
    assert I.proprietes({"nature": "film", "pays": ["Italie", "États-Unis", "Allemagne"]}, "Il a été tourné principalement en [[Italie]].", set()) == {}
    assert I.metiers(["artiste cinétique"], "Quel artiste cinétique…") == []
    assert I.proprietes({"nature": "film", "pays": ["Espagne", "Italie", "Allemagne"]}, "---\ntags:\n  - Espagne\n---\nQuel western italien…", set()) == {"pays": ["Italie"]}
    assert I.proprietes({"nature": "film", "pays": ["France", "États-Unis", "Mexique"]}, "---\na: 1\n---\nL'intrigue se déroule au Mexique.", set()) == {}
