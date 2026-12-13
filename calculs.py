"""
Calculs MN90 à partir des tables officielles FFESSM.
Source des données : https://ffessm-ctr-aura.fr/wp-content/uploads/2019/03/MN90.pdf
(données extraites du PDF par preparer_donnees_pdf.py et vérifiées ligne par ligne)
"""
import os

import pandas as pd

# Dossier où se trouve ce fichier : les chemins marchent même si on lance l'appli d'ailleurs
DOSSIER = os.path.dirname(os.path.abspath(__file__))


def chemin(nom_fichier):
    return os.path.join(DOSSIER, "data", nom_fichier)


# ========== 1. CHARGEMENT DES DONNÉES ==========

# Table principale : colonnes séparées par des tabulations, "-" = pas de palier (NaN)
table = pd.read_csv(chemin("table_mn90.csv"), sep=r"\s+", na_values=["-", "–", "—"])

# Renommer les colonnes avec des noms simples
table = table.rename(columns={
    "Profondeur": "profondeur", "Temps": "duree",
    "15m": "p15", "12m": "p12", "9m": "p9", "6m": "p6", "3m": "p3",
    "DTR": "dtr", "GPS": "gps",
})

# Les 5 profondeurs de palier de la table officielle (du plus profond au moins profond)
PALIERS = [15, 12, 9, 6, 3]

# Tableau I (azote résiduel) et Tableau II (majoration) : séparateur ";"
azote = pd.read_csv(chemin("mn90_azote_residuel.csv"), sep=";", index_col="GPS", encoding="utf-8-sig")
majo = pd.read_csv(chemin("mn90_majorations.csv"), sep=";", index_col="Coefficient", encoding="utf-8-sig")

# En-têtes "12m", "15m"... -> nombres 12, 15...
majo.columns = majo.columns.str.replace("m", "").astype(int)


# ========== 2. PLONGÉE SIMPLE ==========

def lire_table(profondeur, duree):
    """Renvoie les paliers, la DTR (en minutes) et le GPS pour une plongée simple."""

    # Profondeur égale ou juste au-dessus
    profs_possibles = table[table["profondeur"] >= profondeur]
    if profs_possibles.empty:
        return "Hors table : au-delà de 65 m."
    prof_table = profs_possibles["profondeur"].min()

    # Durée égale ou juste au-dessus, pour cette profondeur
    lignes = table[(table["profondeur"] == prof_table) & (table["duree"] >= duree)]
    if lignes.empty:
        return f"Hors table : durée trop longue pour {prof_table} m."
    ligne = lignes.sort_values("duree").iloc[0]

    # Paliers : on garde seulement les cases non vides
    paliers = {p: int(ligne[f"p{p}"]) for p in PALIERS if pd.notna(ligne[f"p{p}"])}

    return {
        "profondeur_lue": int(prof_table),
        "duree_lue": int(ligne["duree"]),
        "paliers": paliers,
        "dtr": int(ligne["dtr"]),
        "gps": ligne["gps"],                  # "A" à "P", ou "*" = pas de successive possible
        "secours": int(prof_table) > 60,      # 62 et 65 m : tables de secours seulement
    }


# ========== 3. PLONGÉES SUCCESSIVES ET CONSÉCUTIVES ==========

def en_minutes(texte):
    """Convertit '1:30' en 90."""
    heures, minutes = texte.split(":")
    return int(heures) * 60 + int(minutes)


def lire_azote(gps, intervalle):
    """Tableau I. L'intervalle s'arrondit EN DESSOUS (sécurité).
    Renvoie (colonne lue, azote résiduel) ; azote = None si la case est vide dans le tableau."""
    colonnes = [c for c in azote.columns if en_minutes(c) <= intervalle]
    col = max(colonnes, key=en_minutes)        # la plus grande colonne <= intervalle
    valeur = azote.loc[gps, col]
    return col, (None if pd.isna(valeur) else float(valeur))


def lire_majoration(azote_res, profondeur):
    """Tableau II. Azote et profondeur s'arrondissent AU-DESSUS.
    Renvoie (ligne lue, colonne lue, majoration) ou None si la profondeur dépasse 60 m."""
    ligne = min(a for a in majo.index if a >= azote_res)
    colonnes = [p for p in majo.columns if p >= profondeur]
    if not colonnes:
        return None
    colonne = min(colonnes)
    return ligne, colonne, int(majo.loc[ligne, colonne])


def deux_plongees(p1, d1, intervalle, p2, d2):
    """p = profondeur (m), d = durée (min), intervalle en minutes."""

    # Cas 1 : consécutive (intervalle strictement inférieur à 15 min) -> une seule plongée
    if intervalle < 15:
        return {"type": "consécutive", "resultat": lire_table(max(p1, p2), d1 + d2)}

    # On lit la 1re plongée pour connaître son GPS
    plongee1 = lire_table(p1, d1)
    if isinstance(plongee1, str):              # un texte = "Hors table"
        return "1re plongée — " + plongee1

    # Cas 2 : 12 h ou plus -> la 2e plongée est une plongée isolée (simple)
    if intervalle >= 12 * 60:
        return {"type": "simple (isolée)", "resultat": lire_table(p2, d2)}

    gps = plongee1["gps"]
    if gps == "*":
        return "GPS * : la table interdit une plongée successive après cette 1re plongée."
    if p2 > 60:
        return "2e plongée : la plongée au-delà de 60 m est interdite (pas de colonne dans le tableau II)."

    # Cas 3 : successive -> GPS -> azote -> majoration -> durée fictive
    col_t1, az = lire_azote(gps, intervalle)
    if az is None:
        return (f"Tableau I : la case du groupe {gps} pour {col_t1} est vide dans la table officielle. "
                "Vérifie la conduite à tenir avec ton moniteur.")
    ligne_t2, col_t2, maj = lire_majoration(az, p2)
    return {
        "type": "successive",
        "plongee1": plongee1,
        "gps_1ere": gps,
        "intervalle_lu": col_t1,               # colonne du tableau I (ex. "1:00")
        "azote_residuel": az,
        "azote_lu": ligne_t2,                  # ligne du tableau II (arrondi au-dessus)
        "profondeur_t2": col_t2,               # colonne du tableau II
        "majoration": maj,
        "duree_fictive": d2 + maj,
        # Règle du PDF : la profondeur retenue dans le tableau II (arrondie au-dessus) est celle
        # prise en compte pour la décompression (ex. 2e plongée à 8 m -> colonne 12 m -> ligne 12 m)
        "resultat": lire_table(col_t2, d2 + maj),
    }


# ========== 4. PROFIL POUR LE GRAPHIQUE ==========

def profil(profondeur, duree, paliers):
    """Liste des points (temps en min, profondeur en m) pour le graphique (dessin indicatif)."""
    points = [(0, 0)]                          # départ : surface, temps 0

    # Descente à 20 m/min
    t = profondeur / 20
    points.append((t, profondeur))

    # Fond : la durée MN90 compte depuis le départ de la surface
    t = duree
    points.append((t, profondeur))

    # Remontée : 15 m/min jusqu'au 1er palier, puis 6 m/min (règles du PDF FFESSM)
    actuelle = profondeur
    vitesse = 15
    for prof_palier, minutes in paliers.items():     # ex : {6: 4, 3: 22}, du plus profond au moins profond
        t += (actuelle - prof_palier) / vitesse      # trajet jusqu'au palier
        points.append((t, prof_palier))
        t += minutes                                 # on reste au palier
        points.append((t, prof_palier))
        actuelle = prof_palier
        vitesse = 6

    # Dernière remontée jusqu'à la surface
    t += actuelle / vitesse
    points.append((t, 0))

    # Format attendu par le graphique : [{"x": temps, "y": profondeur}, ...]
    return [{"x": round(x, 1), "y": y} for x, y in points]


# ========== 5. TESTS (toujours à la fin du fichier) ==========
if __name__ == "__main__":
    # Plongée simple (valeurs à retrouver dans le PDF, page 4)
    print(lire_table(20, 50))   # 20 m / 50 min : 3 m 4 min, DTR 6, GPS I
    print(lire_table(19, 41))   # arrondi -> 20 m / 45 min : 3 m 1 min, DTR 3, GPS I
    print(lire_table(40, 45))   # 9 m 1, 6 m 18, 3 m 45, DTR 68, GPS N (page 5)
    print(lire_table(70, 10))   # hors table

    # Deux plongées
    print(deux_plongees(20, 50, 75, 20, 15))   # successive : 1h15 d'intervalle
    print(deux_plongees(20, 15, 10, 22, 20))   # consécutive : 10 min d'intervalle
