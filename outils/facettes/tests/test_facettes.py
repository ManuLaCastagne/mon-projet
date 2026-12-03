import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import facettes as F  # noqa: E402


def el(**k):
    e = {"qids": {"Q1"}, "types": set(), "metiers": set(), "pays": set(), "naissance": set(), "mort": set(),
         "publication": set(), "auteurs": set(), "realisateurs": set(), "debut_diffusion": set(), "fin_diffusion": set()}
    e.update(k)
    return e


def test_annee_et_siecle():
    assert F.annee("1857/11/26") == 1857 and F.annee(1972) == 1972 and F.annee(None) is None and F.annee("-63") == -63
    assert F.siecle(1857) == "XIXe" and F.siecle(1900) == "XIXe" and F.siecle(1901) == "XXe"


def test_requete_echappe_les_guillemets():
    r = F.requete(['Le "Mépris"', "L'Étranger"])
    assert '"Le \\"Mépris\\""@fr' in r and '"L\'Étranger"@fr' in r


def test_regrouper_garde_les_identifiants_et_ecarte_les_libelles_non_traduits():
    lignes = [{"titre": {"value": "Zep"}, "item": {"value": "http://www.wikidata.org/entity/Q1"},
               "type": {"value": "http://www.wikidata.org/entity/Q5"}, "metierLabel": {"value": "dessinateur"},
               "paysLabel": {"value": "Q999"}, "naissance": {"value": "1967-12-15T00:00:00Z"}}]
    e = F.regrouper(lignes)["Zep"]
    assert e["types"] == {"Q5"} and e["metiers"] == {"dessinateur"} and e["pays"] == set() and e["naissance"] == {1967}


def test_controles():
    f = {"nom": "Heidi", "theme": "Littérature", "debut": None, "alias": []}
    assert F.controler(f, None) == ("à trancher", "aucun article Wikipédia FR de ce nom")
    assert F.controler(f, el(types={F.HOMONYMIE}))[1] == "page d'homonymie"
    assert F.controler(dict(f, debut=1880), el(publication={1880})) == ("rattachée", "")
    assert F.controler(dict(f, debut=1950), el(publication={1880}))[0] == "à trancher"


def test_variante_choisie_quand_le_titre_est_une_homonymie():
    f = {"nom": "Heidi", "theme": "Littérature", "debut": None, "alias": [], "indices": []}
    els = {"Heidi": el(types={F.HOMONYMIE}), "Heidi (roman)": el(qids={"Q2"}, types={"Q7725634"}, publication={1880})}
    t, e = F.choisir(f, els)
    assert t == "Heidi (roman)" and F.nature(e["types"]) == "œuvre écrite"


def test_metier_principal_par_les_indices_puis_le_theme():
    toutes = F.familles({"acteur", "écrivain", "scénariste", "réalisateur"})
    assert set(toutes) >= {"acteur", "écrivain", "scénariste", "cinéaste"}
    assert F.familles_principales(toutes, ["romancier", "Prix Goncourt"], "Cinéma") == ["écrivain"]
    assert F.familles_principales(toutes, ["Palme d'or"], "Cinéma") == ["cinéaste"]
    assert F.familles_principales(["acteur"], ["César"], "Littérature") == ["acteur"]  # seul métier connu
    assert F.familles_principales(["acteur", "musicien"], ["César"], "Littérature") == []


def test_titre_exact_d_un_autre_sujet_remplace_par_la_variante_coherente():
    f = {"nom": "Vice", "theme": "Cinéma", "debut": None, "alias": [], "indices": []}
    els = {"Vice": el(types={"Q123"}), "Vice (film)": el(qids={"Q2"}, types={"Q11424"}, publication={2018})}
    assert F.choisir(f, els)[0] == "Vice (film)"
    assert F.nature({"Q5", "Q95074"}) == "personne"


def test_pays_modernes():
    assert F.pays_modernes({"Empire russe", "royaume d'Italie", "Suisse"}) == ["Italie", "Russie", "Suisse"]


def test_liens_oeuvre_createur_et_tiroirs():
    fiches = [{"nom": n, "theme": "Littérature", "debut": None, "alias": [], "indices": i} for n, i in
              [("Joël Dicker", ["romancier"]), ("Martin Suter", ["écrivain"]), ("Nicolas Bouvier", ["écrivain voyageur"]),
               ("La Vérité sur l'affaire Harry Quebert", [])]]
    els = {"Joël Dicker": el(qids={"Q10"}, types={"Q5"}, metiers={"romancier"}, pays={"Suisse"}, naissance={1985}),
           "Martin Suter": el(qids={"Q11"}, types={"Q5"}, metiers={"écrivain"}, pays={"Suisse"}, naissance={1948}),
           "Nicolas Bouvier": el(qids={"Q12"}, types={"Q5"}, metiers={"écrivain"}, pays={"Suisse"}, naissance={1929}),
           "La Vérité sur l'affaire Harry Quebert": el(qids={"Q13"}, types={"Q7725634"}, auteurs={"Q10", "Q99"})}
    r = F.facettes(fiches, els)
    assert r["La Vérité sur l'affaire Harry Quebert"]["auteurs"] == ["Joël Dicker"]
    assert r["La Vérité sur l'affaire Harry Quebert"]["auteurs_hors_coffre"] == 1
    t = dict(F.tiroirs(r))
    assert t["écrivain · Suisse"] == ["Joël Dicker", "Martin Suter", "Nicolas Bouvier"]
    assert t["écrivain · Suisse · né(e) au XXe s."] == ["Joël Dicker", "Martin Suter", "Nicolas Bouvier"]
