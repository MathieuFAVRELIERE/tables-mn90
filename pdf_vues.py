"""
Prépare l'affichage des pages du PDF officiel avec un cadre sur la ligne (ou la case) lue.
Les positions viennent de data/positions_pdf.json (créé par preparer_donnees_pdf.py),
en % de la page : x, y = coin haut-gauche ; l, h = largeur et hauteur.
"""
import json
import os

LIEN_PDF = "https://ffessm-ctr-aura.fr/wp-content/uploads/2019/03/MN90.pdf"

DOSSIER = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(DOSSIER, "data", "positions_pdf.json"), encoding="utf-8") as f:
    POSITIONS = json.load(f)


def _cadre(groupe, cle, style):
    """Un rectangle à dessiner. style : "principal" (cadre rouge) ou "bande" (surligné jaune)."""
    r = dict(POSITIONS[groupe][cle])
    r["style"] = style
    return r


def vue_ligne(titre, profondeur_lue, duree_lue):
    """Page 4 ou 5 avec la ligne (profondeur, durée) encadrée."""
    cadre = _cadre("table", f"{profondeur_lue}|{duree_lue}", "principal")
    page = str(cadre["page"])
    return {"titre": f"{titre} — ligne {profondeur_lue} m / {duree_lue} min (page {page} du PDF)",
            "image": POSITIONS["pages"][page],
            "cadres": [cadre]}


def vue_tableaux(gps, intervalle_lu, azote_lu, profondeur_t2):
    """Page 6 : case du tableau I (GPS x intervalle) et case du tableau II (azote x profondeur)."""
    min_t1 = int(intervalle_lu.split(":")[0]) * 60 + int(intervalle_lu.split(":")[1])
    az = f"{azote_lu:.2f}"
    cadres = [
        _cadre("tableau1", f"{gps}|ligne", "bande"),
        _cadre("tableau1", f"col|{min_t1}", "bande"),
        _cadre("tableau1", f"{gps}|{min_t1}", "principal"),
        _cadre("tableau2", f"{az}|ligne", "bande"),
        _cadre("tableau2", f"col|{profondeur_t2}", "bande"),
        _cadre("tableau2", f"{az}|{profondeur_t2}", "principal"),
    ]
    return {"titre": f"Tableaux I et II — groupe {gps} / {intervalle_lu}, puis azote {az} / {profondeur_t2} m (page 6 du PDF)",
            "image": POSITIONS["pages"]["6"],
            "cadres": cadres,
            "paysage": True}                  # page en largeur : on l'affiche en entier
