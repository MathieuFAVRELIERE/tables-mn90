#!/bin/bash
# Lanceur Mac de l'appli Tables MN90 : double-clic (ou clic droit > Ouvrir la 1re fois)

cd "$(dirname "$0")"                       # se placer dans le dossier de l'appli

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python n'est pas installé. Installe-le depuis https://www.python.org/downloads/"
  read -p "Appuie sur Entrée pour fermer..."
  exit 1
fi

# 1re fois : créer un environnement Python et installer Flask et pandas
if [ ! -d ".venv" ]; then
  echo "Première installation (1 à 2 minutes)..."
  python3 -m venv .venv || { echo "Erreur pendant la création de l'environnement."; read -p "Entrée pour fermer..."; exit 1; }
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt || { rm -rf .venv; echo "Erreur d'installation. Vérifie ta connexion internet et relance."; read -p "Entrée pour fermer..."; exit 1; }
fi

# Ouvrir le navigateur dans 4 secondes (le temps que le serveur démarre)
(sleep 4; open "http://127.0.0.1:5001") &

echo ""
echo "L'appli tourne : http://127.0.0.1:5001"
echo "Pour l'arrêter : ferme cette fenêtre."
.venv/bin/python app.py
