"""
Préparation des données à partir du PDF officiel FFESSM des tables MN90.
Source : https://ffessm-ctr-aura.fr/wp-content/uploads/2019/03/MN90.pdf

À lancer UNE SEULE FOIS (les fichiers produits sont déjà fournis) :
    conda install -c conda-forge pymupdf
    python preparer_donnees_pdf.py

Ce que fait le script :
  1. lit la position de chaque mot du PDF (pages 4-5 : table principale, page 6 : tableaux I et II) ;
  2. écrit les 3 fichiers de données dans data/ ;
  3. enregistre les pages 4, 5 et 6 en images dans static/pages/ ;
  4. écrit data/positions_pdf.json : où se trouve chaque ligne / case sur ces images
     (en % de la largeur et de la hauteur de la page), pour pouvoir les encadrer.
"""
import json
import re

import pymupdf  # bibliothèque PyMuPDF

PDF = "MN90.pdf"
doc = pymupdf.open(PDF)
positions = {"pages": {}, "table": {}, "tableau1": {}, "tableau2": {}}


# ---------- Outils ----------

def mots_affiches(num_page):
    """Mots de la page avec leurs coordonnées dans le sens de lecture (pages 6-7 tournées de 90°)."""
    page = doc[num_page]
    mots = []
    for w in page.get_text("words"):                     # w = (x0, y0, x1, y1, texte, ...)
        r = pymupdf.Rect(w[:4]) * page.rotation_matrix
        mots.append((r.x0, r.y0, r.x1, r.y1, w[4]))
    return mots


def en_pourcent(num_page, x0, y0, x1, y1):
    """Rectangle en points PDF -> rectangle en % de la page (pour le CSS)."""
    l, h = doc[num_page].rect.width, doc[num_page].rect.height
    return {"page": num_page + 1, "x": round(x0 / l * 100, 2), "y": round(y0 / h * 100, 2),
            "l": round((x1 - x0) / l * 100, 2), "h": round((y1 - y0) / h * 100, 2)}


def duree_en_minutes(texte):
    """'15 min' -> 15 ; '1h20' -> 80 ; '2h' -> 120"""
    t = texte.replace(" ", "")
    m = re.fullmatch(r"(\d+)min", t)
    if m:
        return int(m.group(1))
    m = re.fullmatch(r"(\d+)h(\d\d)?", t)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2) or 0)
    raise ValueError("durée illisible : " + texte)


def h_mm(minutes):
    """75 -> '1:15'"""
    return f"{minutes // 60}:{minutes % 60:02d}"


# ---------- 1. Table principale (pages 4 et 5) ----------

def blocs_entete(mots):
    """Repère les 3 ou 4 blocs de colonnes (Prof. | Durée | paliers | DTR | GPS) d'une page."""
    entete = sorted([w for w in mots if 40 < w[1] < 52], key=lambda w: w[0])
    blocs, i = [], 0
    while i < len(entete):
        x0, _, x1, _, t = entete[i]
        if t == "Prof.":
            blocs.append({"x0": x0, "cols": {}})
        elif t == "Durée":
            blocs[-1]["duree_x0"] = x0
        elif t in ("DTR", "GPS"):
            blocs[-1]["cols"][t] = (x0, x1)
        elif re.fullmatch(r"\d+m", t):                   # "3m" écrit en un seul mot
            blocs[-1]["cols"][int(t[:-1])] = (x0, x1)
        elif re.fullmatch(r"\d+", t) and entete[i + 1][4] == "m":   # "9" puis "m"
            blocs[-1]["cols"][int(t)] = (x0, entete[i + 1][2])
            i += 1
        i += 1
    for k, b in enumerate(blocs):
        b["x1"] = blocs[k + 1]["x0"] if k + 1 < len(blocs) else 10_000
    return blocs


table = {}                                               # table[(prof, durée)] = ligne
for num_page in (3, 4):
    mots = mots_affiches(num_page)
    largeur = doc[num_page].rect.width
    for b in blocs_entete(mots):
        debut_paliers = min(x0 for c, (x0, x1) in b["cols"].items() if c not in ("DTR", "GPS"))
        centres = {c: (x0 + x1) / 2 for c, (x0, x1) in b["cols"].items()}
        mots_bloc = [w for w in mots if 55 < w[1] < 600 and b["x0"] - 2 <= w[0] < b["x1"] - 2]
        lignes = []                                      # regrouper les mots par ligne (même hauteur)
        for w in sorted(mots_bloc, key=lambda w: w[1]):
            if lignes and abs(lignes[-1][0][1] - w[1]) < 1.5:
                lignes[-1].append(w)
            else:
                lignes.append([w])
        prof = None
        for ligne_mots in lignes:
            ws = sorted(ligne_mots, key=lambda w: w[0])
            if re.fullmatch(r"\d+m", ws[0][4]) and ws[0][0] < b["duree_x0"] - 3:
                prof = int(ws[0][4][:-1])                # nouvelle profondeur, ex. "25m"
                ws = ws[1:]
            duree = duree_en_minutes(" ".join(w[4] for w in ws if w[2] <= debut_paliers - 1))
            ligne = {"paliers": {}, "dtr": None, "gps": None}
            for w in ws:
                if w[2] <= debut_paliers - 1:
                    continue
                cx = (w[0] + w[2]) / 2
                col = min(centres, key=lambda c: abs(centres[c] - cx))
                assert abs(centres[col] - cx) < 5, f"valeur mal alignée : {w}"
                if col == "DTR":
                    ligne["dtr"] = int(w[4])
                elif col == "GPS":
                    ligne["gps"] = w[4]
                else:
                    assert col not in ligne["paliers"]
                    ligne["paliers"][col] = int(w[4])
            assert ligne["dtr"] is not None and ligne["gps"] is not None, (prof, duree)
            assert (prof, duree) not in table, ("doublon", prof, duree)
            table[(prof, duree)] = ligne
            y0 = min(w[1] for w in ligne_mots) - 1.2
            y1 = max(w[3] for w in ligne_mots) + 0.4
            positions["table"][f"{prof}|{duree}"] = en_pourcent(
                num_page, b["x0"] - 1, y0, min(b["x1"] - 3, largeur - 14), y1)

assert len(table) == 364, len(table)

PALIERS = [15, 12, 9, 6, 3]
with open("data/table_mn90.csv", "w", encoding="utf-8") as f:
    f.write("\t".join(["Profondeur", "Temps"] + [f"{p}m" for p in PALIERS] + ["DTR", "GPS"]) + "\n")
    for (prof, duree) in sorted(table):
        l = table[(prof, duree)]
        cases = [str(l["paliers"].get(p, "-")) for p in PALIERS]
        f.write("\t".join([str(prof), str(duree)] + cases + [str(l["dtr"]), l["gps"]]) + "\n")


# ---------- 2. Tableaux I et II (page 6) ----------

def lire_grille(mots, y_entete, y_min, y_max, x_label_max, nom_col, nom_ligne, num_page, cle_pos):
    """Lit un tableau : en-têtes de colonnes en haut, étiquettes de lignes à gauche."""
    entete = sorted([w for w in mots if abs(w[1] - y_entete) < 1.5 and w[0] > x_label_max], key=lambda w: w[0])
    cols = [(nom_col(w[4]), (w[0] + w[2]) / 2) for w in entete]
    ecart = min(cols[i + 1][1] - cols[i][1] for i in range(len(cols) - 1))   # largeur d'une colonne
    zone = [w for w in mots if y_min < w[1] < y_max]
    grille = {}
    for lab in sorted([w for w in zone if w[2] <= x_label_max], key=lambda w: w[1]):
        ligne = nom_ligne(lab[4])
        grille[ligne] = {}
        y0, y1 = lab[1] - 1, lab[3] + 0.5
        for w in [w for w in zone if w[0] > x_label_max and abs(w[1] - lab[1]) < 2.5]:
            cx = (w[0] + w[2]) / 2
            col, ccx = min(cols, key=lambda c: abs(c[1] - cx))
            assert abs(ccx - cx) < 4 and col not in grille[ligne], w
            grille[ligne][col] = w[4]
        for col, ccx in cols:                            # une case par colonne, même vide
            positions[cle_pos][f"{ligne}|{col}"] = en_pourcent(num_page, ccx - ecart / 2, y0, ccx + ecart / 2, y1)
        positions[cle_pos][f"{ligne}|ligne"] = en_pourcent(num_page, lab[0] - 2, y0, cols[-1][1] + ecart / 2, y1)
    y_haut = min(w[1] for w in entete) - 1
    y_bas = max(w[3] for w in zone)
    for col, ccx in cols:
        positions[cle_pos][f"col|{col}"] = en_pourcent(num_page, ccx - ecart / 2, y_haut, ccx + ecart / 2, y_bas + 0.5)
    return grille, [c[0] for c in cols]


m6 = mots_affiches(5)
t1, cols1 = lire_grille(m6, 54.5, 58, 200, 45, duree_en_minutes, lambda s: s, 5, "tableau1")
y2 = next(w[1] for w in m6 if w[4] == "12m")
t2, cols2 = lire_grille(m6, y2, y2 + 4, 425, 50, lambda s: int(s[:-1]),
                       lambda s: s.replace(",", "."), 5, "tableau2")

with open("data/mn90_azote_residuel.csv", "w", encoding="utf-8") as f:
    f.write(";".join(["GPS"] + [h_mm(c) for c in cols1]) + "\n")
    for g, valeurs in t1.items():
        f.write(";".join([g] + [valeurs.get(c, "").replace(",", ".") for c in cols1]) + "\n")

with open("data/mn90_majorations.csv", "w", encoding="utf-8") as f:
    f.write(";".join(["Coefficient"] + [f"{c}m" for c in cols2]) + "\n")
    for az, valeurs in t2.items():
        f.write(";".join([az] + [valeurs[c] for c in cols2]) + "\n")


# ---------- 3. Images des pages 4, 5, 6 ----------

for num_page in (3, 4, 5):
    page = doc[num_page]
    page.get_pixmap(dpi=200).save(f"static/pages/page{num_page + 1}.png")
    positions["pages"][str(num_page + 1)] = f"pages/page{num_page + 1}.png"

json.dump(positions, open("data/positions_pdf.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("Table principale :", len(table), "lignes ; tableau I :", len(t1), "groupes ; tableau II :", len(t2), "lignes")
