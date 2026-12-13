"""
Quiz MN90 : fabrique une question au hasard, avec sa réponse et son explication.
Les réponses sont calculées avec calculs.py (donc avec les tables officielles FFESSM).
"""
import random

from calculs import table, lire_table, deux_plongees
from pdf_vues import vue_ligne, vue_tableaux

LETTRES = "ABCDEFGHIJKLMNOP"


# ---------- Outils ----------

def texte_duree(minutes):
    """75 -> '1 h 15' ; 40 -> '40 min'"""
    if minutes < 60:
        return f"{minutes} min"
    return f"{minutes // 60} h {minutes % 60:02d}"


def texte_paliers(ligne):
    """Résultat d'une lecture de table, en une phrase."""
    if ligne["paliers"]:
        paliers = ", ".join(f"{m} min à {p} m" for p, m in ligne["paliers"].items())
    else:
        paliers = "pas de palier obligatoire"
    return f"{paliers} — DTR {ligne['dtr']} min — GPS {ligne['gps']}"


def plongee_au_hasard(prof_max=60, avec_gps=True):
    """Choisit une ligne de la table, puis une profondeur et une durée "réelles"
    qui tombent sur cette ligne après arrondi (pour faire travailler les arrondis)."""
    lignes = table[table["profondeur"] <= prof_max]
    if avec_gps:
        lignes = lignes[lignes["gps"] != "*"]
    ligne = lignes.sample(1).iloc[0]                     # une ligne au hasard
    prof_t, duree_t = int(ligne["profondeur"]), int(ligne["duree"])

    # profondeur réelle : entre la profondeur précédente de la table (exclue) et prof_t
    profs = sorted(table["profondeur"].unique())
    prof_prec = max([p for p in profs if p < prof_t], default=prof_t - 1)
    profondeur = random.randint(int(prof_prec) + 1, prof_t)

    # durée réelle : entre la durée précédente de la ligne (exclue) et duree_t
    durees = sorted(table[table["profondeur"] == prof_t]["duree"])
    duree_prec = max([d for d in durees if d < duree_t], default=0)
    duree = random.randint(int(duree_prec) + 1, duree_t)
    return profondeur, duree


def explication_arrondi(profondeur, duree, lue):
    lignes = []
    if profondeur == lue["profondeur_lue"]:
        lignes.append(f"{profondeur} m est dans la table : on garde {profondeur} m.")
    else:
        lignes.append(f"{profondeur} m n'est pas dans la table : on prend la profondeur immédiatement "
                      f"supérieure, {lue['profondeur_lue']} m.")
    if duree == lue["duree_lue"]:
        lignes.append(f"{texte_duree(duree)} est dans la table : on garde cette durée.")
    else:
        lignes.append(f"{texte_duree(duree)} n'est pas dans la table : on prend la durée immédiatement "
                      f"supérieure, {texte_duree(lue['duree_lue'])}. Pas d'interpolation !")
    return lignes


# ---------- Les 4 types de questions ----------

def question_simple():
    profondeur, duree = plongee_au_hasard()
    lue = lire_table(profondeur, duree)
    return {
        "theme": "Plongée simple",
        "enonce": f"Tu plonges à {profondeur} m pendant {texte_duree(duree)}. "
                  "Quels paliers fais-tu ? Quelle est la DTR et ton GPS ?",
        "reponse": texte_paliers(lue),
        "explication": explication_arrondi(profondeur, duree, lue) + [
            f"Sur la ligne {lue['profondeur_lue']} m / {texte_duree(lue['duree_lue'])}, "
            f"on lit : {texte_paliers(lue)}."],
        "vues": [vue_ligne("La ligne à lire", lue["profondeur_lue"], lue["duree_lue"])],
    }


def question_consecutive():
    for _ in range(200):                                 # on essaie jusqu'à tomber dans la table
        p1, d1 = plongee_au_hasard(prof_max=40)
        p2, d2 = plongee_au_hasard(prof_max=40)
        d1, d2 = max(5, d1 // 2), max(5, d2 // 2)        # durées plus courtes pour rester dans la table
        intervalle = random.randint(2, 14)
        res = deux_plongees(p1, d1, intervalle, p2, d2)
        if not isinstance(res["resultat"], str):
            break
    lue = res["resultat"]
    return {
        "theme": "Plongée consécutive",
        "enonce": f"1re plongée : {p1} m pendant {texte_duree(d1)}. Tu restes {intervalle} min en surface, "
                  f"puis 2e plongée : {p2} m pendant {texte_duree(d2)}. Quels paliers à la fin ?",
        "reponse": texte_paliers(lue),
        "explication": [
            f"Intervalle de {intervalle} min : strictement inférieur à 15 min, c'est une plongée consécutive.",
            "On fait comme si c'était une seule plongée : profondeur = la plus grande des deux "
            f"({max(p1, p2)} m), durée = la somme des deux ({d1} + {d2} = {d1 + d2} min).",
        ] + explication_arrondi(max(p1, p2), d1 + d2, lue),
        "vues": [vue_ligne("La ligne à lire", lue["profondeur_lue"], lue["duree_lue"])],
    }


def question_successive():
    for _ in range(500):
        p1, d1 = plongee_au_hasard(prof_max=40)
        intervalle = random.choice(range(15, 12 * 60, 5))
        p2, d2 = plongee_au_hasard(prof_max=40)
        res = deux_plongees(p1, d1, intervalle, p2, d2)
        if isinstance(res, dict) and res["type"] == "successive" and not isinstance(res["resultat"], str):
            break
    lue1, lue = res["plongee1"], res["resultat"]
    return {
        "theme": "Plongée successive",
        "enonce": f"1re plongée : {p1} m pendant {texte_duree(d1)}. Intervalle de surface : "
                  f"{texte_duree(intervalle)}. 2e plongée : {p2} m pendant {texte_duree(d2)}. "
                  "Quelle majoration ? Quels paliers pour la 2e plongée ?",
        "reponse": f"Majoration {res['majoration']} min → durée fictive {res['duree_fictive']} min → "
                   + texte_paliers(lue),
        "explication": [
            f"1re plongée lue {lue1['profondeur_lue']} m / {texte_duree(lue1['duree_lue'])} : GPS {res['gps_1ere']}.",
            f"Intervalle de {texte_duree(intervalle)} (entre 15 min et 12 h) : plongée successive. "
            f"Dans le tableau I, on prend l'intervalle immédiatement INFÉRIEUR : colonne {res['intervalle_lu']}.",
            f"Tableau I, ligne {res['gps_1ere']}, colonne {res['intervalle_lu']} : azote résiduel "
            f"{res['azote_residuel']:.2f}.",
            f"Tableau II : azote arrondi AU-DESSUS ({res['azote_lu']:.2f}) et profondeur de la 2e plongée "
            f"arrondie au-dessus ({res['profondeur_t2']} m) : majoration {res['majoration']} min.",
            f"Durée fictive = durée réelle + majoration = {d2} + {res['majoration']} = {res['duree_fictive']} min.",
            f"Lecture de la table avec {res['profondeur_t2']} m (profondeur retenue au tableau II) et "
            f"{res['duree_fictive']} min : ligne "
            f"{lue['profondeur_lue']} m / {texte_duree(lue['duree_lue'])} : {texte_paliers(lue)}.",
        ],
        "vues": [vue_ligne("1re plongée", lue1["profondeur_lue"], lue1["duree_lue"]),
                 vue_tableaux(res["gps_1ere"], res["intervalle_lu"], res["azote_lu"], res["profondeur_t2"]),
                 vue_ligne("2e plongée avec la durée fictive", lue["profondeur_lue"], lue["duree_lue"])],
    }


# Questions de règles, reprises du mode d'emploi du PDF FFESSM (pages 1 à 3)
REGLES = [
    ("Combien de plongées au maximum peut-on faire en 24 heures ?",
     "2 plongées.", "C'est la première règle du mode d'emploi des tables FFESSM."),
    ("À quelle vitesse remonte-t-on du fond jusqu'au premier palier ?",
     "Entre 15 et 17 mètres par minute.",
     "Pour les calculs d'examen, on prend 15 m/min."),
    ("À quelle vitesse remonte-t-on entre deux paliers, et du dernier palier à la surface ?",
     "6 mètres par minute, soit 30 secondes pour passer d'un palier à l'autre.", ""),
    ("Ta durée ou ta profondeur n'est pas dans la table. Que fais-tu ?",
     "Tu prends la valeur immédiatement supérieure.",
     "L'interpolation (calculer une valeur « entre deux » lignes) est interdite."),
    ("Comment compte-t-on la durée de la plongée ?",
     "Depuis l'instant où l'on quitte la surface jusqu'à l'instant où l'on quitte le fond pour remonter.",
     "Elle se compte en minutes entières : toute minute commencée compte comme une minute entière."),
    ("Quelle profondeur prend-on pour entrer dans la table ?",
     "La profondeur maximale atteinte pendant la plongée.", "Même si on n'y est resté que quelques secondes."),
    ("Jusqu'à quelle profondeur a-t-on le droit de plonger avec ces tables ?",
     "60 mètres.",
     "Les lignes 62 m et 65 m sont des tables de secours (dépassement accidentel). "
     "Ensuite, aucune nouvelle plongée pendant 12 heures."),
    ("Deux plongées séparées de 14 minutes en surface : c'est quel type de plongée ?",
     "Une plongée consécutive.",
     "Consécutive = intervalle strictement inférieur à 15 min. On additionne les durées et on garde "
     "la profondeur maximale des deux plongées."),
    ("Deux plongées séparées de 3 heures en surface : c'est quel type de plongée ?",
     "Une plongée successive.",
     "Successive = intervalle compris entre 15 min et 12 h. Il faut calculer une majoration avec "
     "les tableaux I et II."),
    ("Que signifie un GPS « * » ?",
     "Aucune plongée successive n'est possible après cette plongée.", ""),
    ("L'intervalle de surface n'est pas dans le tableau I. Quelle colonne prends-tu ?",
     "La valeur immédiatement INFÉRIEURE.",
     "Attention, c'est l'inverse de la table principale : on suppose que l'on a éliminé moins d'azote "
     "que la réalité, c'est plus prudent."),
    ("L'azote résiduel n'est pas dans la 1re colonne du tableau II. Quelle ligne prends-tu ?",
     "La valeur immédiatement SUPÉRIEURE.", "Plus d'azote = plus de majoration = plus de sécurité."),
    ("Qu'est-ce que la majoration ?",
     "Le temps qu'il faudrait passer à la profondeur de la 2e plongée pour avoir la même quantité "
     "d'azote dissous que l'azote résiduel.",
     "On l'ajoute à la durée réelle de la 2e plongée pour obtenir la durée fictive."),
]


def question_regle():
    enonce, reponse, explication = random.choice(REGLES)
    return {"theme": "Règle du mode d'emploi", "enonce": enonce, "reponse": reponse,
            "explication": [explication] if explication else [], "vues": []}


THEMES = {
    "simple": question_simple,
    "consecutive": question_consecutive,
    "successive": question_successive,
    "regle": question_regle,
}


def nouvelle_question(theme=None):
    """Renvoie une question du thème demandé, ou d'un thème au hasard."""
    if theme not in THEMES:
        theme = random.choice(list(THEMES))
    question = THEMES[theme]()
    question["theme_cle"] = theme
    return question


if __name__ == "__main__":
    for t in THEMES:
        q = nouvelle_question(t)
        print(q["theme"], "|", q["enonce"], "\n  ->", q["reponse"])
        for e in q["explication"]:
            print("     ", e)
