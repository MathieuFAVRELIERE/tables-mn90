from flask import Flask, render_template, request

from calculs import lire_table, deux_plongees, en_minutes, profil
from pdf_vues import LIEN_PDF, vue_ligne, vue_tableaux
from quiz import THEMES, nouvelle_question

app = Flask(__name__)                    # crée l'application web


# ===== Page 1 : plongée simple (adresse "/") =====
@app.route("/", methods=["GET", "POST"])
def accueil():
    resultat = None
    points = None                        # pas de graphique au départ
    vues = []                            # pages du PDF à afficher, avec leurs cadres
    profondeur, duree = "", ""

    # POST = l'utilisateur a cliqué sur "Calculer"
    if request.method == "POST":
        profondeur = int(request.form["profondeur"])
        duree = int(request.form["duree"])
        resultat = lire_table(profondeur, duree)

        # Profil et page du PDF seulement si on n'est pas "Hors table"
        if not isinstance(resultat, str):
            points = profil(profondeur, duree, resultat["paliers"])
            vues.append(vue_ligne("Ta lecture", resultat["profondeur_lue"], resultat["duree_lue"]))

    return render_template("index.html", resultat=resultat, profondeur=profondeur,
                           duree=duree, points=points, vues=vues, lien_pdf=LIEN_PDF)


# ===== Page 2 : deux plongées (adresse "/deux-plongees") =====
@app.route("/deux-plongees", methods=["GET", "POST"])
def page_deux_plongees():
    resultat = None
    saisie = {}
    points1, points2 = None, None              # les 2 courbes
    vues = []

    if request.method == "POST":
        saisie = request.form
        # On lit les cases une fois et on les garde dans des variables
        p1, d1 = int(saisie["p1"]), int(saisie["d1"])
        p2, d2 = int(saisie["p2"]), int(saisie["d2"])
        resultat = deux_plongees(p1, d1, en_minutes(saisie["intervalle"]), p2, d2)

        # Graphique et pages du PDF seulement si rien n'est "Hors table" ou interdit
        if not isinstance(resultat, str) and not isinstance(resultat["resultat"], str):
            final = resultat["resultat"]
            paliers2 = final["paliers"]

            if resultat["type"] == "consécutive":
                # Une seule plongée : profondeur max, durées additionnées
                points2 = profil(max(p1, p2), d1 + d2, paliers2)
                vues.append(vue_ligne("Plongée unique (durées additionnées)", final["profondeur_lue"], final["duree_lue"]))
            else:
                # 1re plongée : ses propres paliers
                p1_lue = lire_table(p1, d1)
                points1 = profil(p1, d1, p1_lue["paliers"])
                # 2e plongée : durée RÉELLE, mais paliers calculés avec la durée fictive
                points2 = profil(p2, d2, paliers2)

                vues.append(vue_ligne("1re plongée", p1_lue["profondeur_lue"], p1_lue["duree_lue"]))
                if resultat["type"] == "successive":
                    vues.append(vue_tableaux(resultat["gps_1ere"], resultat["intervalle_lu"],
                                             resultat["azote_lu"], resultat["profondeur_t2"]))
                    titre = "2e plongée avec la durée fictive"
                else:
                    titre = "2e plongée"
                vues.append(vue_ligne(titre, final["profondeur_lue"], final["duree_lue"]))

    return render_template("deux_plongees.html", resultat=resultat, saisie=saisie,
                           points1=points1, points2=points2, vues=vues, lien_pdf=LIEN_PDF)


# ===== Page 3 : quiz (adresse "/quiz", ou "/quiz?theme=successive" par exemple) =====
@app.route("/quiz")
def page_quiz():
    theme = request.args.get("theme")          # lit le ?theme=... de l'adresse (None s'il n'y en a pas)
    if theme not in THEMES:                    # thème inconnu -> au hasard
        theme = None
    question = nouvelle_question(theme)
    return render_template("quiz.html", q=question, theme=theme,
                           vues=question["vues"], lien_pdf=LIEN_PDF)


# ===== Lancement du serveur =====
if __name__ == "__main__":
    app.run(debug=True, port=5001)
