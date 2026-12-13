# 🤿 Appli Tables MN90 : apprendre à lire les tables de plongée

Une petite application pour **s'entraîner à lire les tables de plongée MN90 de la FFESSM**. Elle fonctionne dans ton navigateur internet (Safari, Chrome, Firefox, Edge…), directement sur ton ordinateur.

- **Plongée simple** : tu entres une profondeur et une durée. L'appli t'indique les paliers, la DTR (durée totale de remontée) et le GPS (groupe de plongée successive).
- **Deux plongées** : plongées successives et consécutives, avec toutes les étapes du calcul (tableaux I et II, majoration, durée fictive).
- **Quiz** : une question au hasard. Tu cherches avec ta table, puis tu découvres la réponse et son explication.
- **La page de la table officielle s'affiche**, avec la ligne à lire **encadrée en rouge**.
- **Un graphique du profil de plongée** montre un petit plongeur animé.

> 📄 **Source des données :** tables officielles FFESSM (MN90)
> **https://ffessm-ctr-aura.fr/wp-content/uploads/2019/03/MN90.pdf**
>
> ⚠️ **Outil pédagogique uniquement.** Ne l'utilise pas pour planifier une vraie plongée. Ta référence reste la table officielle FFESSM et ton moniteur.

---

## 📥 Installation (une seule fois, environ 10 minutes)

Tu n'as pas besoin de savoir programmer. Il suffit de suivre les étapes dans l'ordre.

### Étape 1 : installer Python (gratuit)

Python est le « moteur » qui fait tourner l'appli.

1. Va sur **https://www.python.org/downloads/**
2. Clique sur le gros bouton jaune **« Download Python »**.
3. Ouvre le fichier téléchargé et suis l'installation.
   - **Sur Windows : coche impérativement la case « Add python.exe to PATH »** en bas de la première fenêtre, puis clique sur « Install Now ».
   - Sur Mac : clique sur « Continuer » jusqu'à la fin.

### Étape 2 : télécharger l'appli

1. En haut de cette page GitHub, clique sur le bouton vert **« <> Code »**, puis sur **« Download ZIP »**.
2. Ouvre le fichier ZIP téléchargé (double-clic) : un dossier **`tables-mn90-main`** apparaît.
3. Range ce dossier où tu veux, par exemple sur ton Bureau.

### Étape 3 : lancer l'appli

**Sur Mac**
1. Ouvre le dossier de l'appli.
2. Fais un **clic droit** (ou Ctrl + clic) sur **`lancer_mac.command`**, puis choisis **« Ouvrir »**. Confirme avec **« Ouvrir »** si le Mac demande une autorisation. C'est normal : le fichier vient d'internet.
3. Une fenêtre noire (le Terminal) s'ouvre. **La première fois, elle installe ce qu'il faut, ce qui prend 1 à 2 minutes.**
4. Ton navigateur s'ouvre sur l'appli. 🎉

**Sur Windows**
1. Ouvre le dossier de l'appli.
2. Double-clique sur **`lancer_windows.bat`**. Si Windows affiche « Windows a protégé votre ordinateur », clique sur **« Informations complémentaires »** puis **« Exécuter quand même »**.
3. Une fenêtre noire s'ouvre. **La première fois, elle installe ce qu'il faut, ce qui prend 1 à 2 minutes.**
4. Ton navigateur s'ouvre sur l'appli. 🎉

> Si le navigateur affiche « page introuvable », attends quelques secondes et **actualise la page** (touche F5, ou Cmd + R sur Mac).

---

## ▶️ Les fois suivantes

Il suffit de refaire l'**étape 3**. C'est beaucoup plus rapide, puisque tout est déjà installé.

L'appli est à l'adresse **http://127.0.0.1:5001**. Tu peux l'ajouter à tes favoris.

## ⏹️ Arrêter l'appli

**Ferme la fenêtre noire** (le Terminal). L'appli s'arrête.

---

## ❓ Problèmes fréquents

| Problème | Solution |
|---|---|
| Windows : « python n'est pas reconnu » ou « py n'est pas reconnu » | Réinstalle Python (étape 1) en **cochant « Add python.exe to PATH »**. |
| Mac : « python3 : command not found » ou une fenêtre propose d'installer des « outils de développement » | Installe Python depuis python.org (étape 1), puis relance. |
| Mac : « lancer_mac.command ne peut pas être ouvert » | Fais bien **clic droit → Ouvrir**, et non un double-clic, la première fois. |
| Mac : « Permission refusée » au lancement | Ouvre l'app **Terminal**, tape `chmod +x ` (avec un espace à la fin), glisse le fichier `lancer_mac.command` dans la fenêtre, appuie sur Entrée, puis relance. |
| Le graphique ne s'affiche pas | Le graphique a besoin d'une connexion internet. Le reste de l'appli fonctionne sans. |
| « Address already in use » ou port 5001 occupé | L'appli tourne déjà dans une autre fenêtre noire : ferme-la, puis relance. |

---

## 📚 Pour les curieux : comment c'est fait

L'appli est écrite en **Python**, avec **Flask** pour les pages web et **pandas** pour lire les tables.

```
tables-mn90-main/
├── app.py                    ← le serveur web : les 3 pages (simple, deux plongées, quiz)
├── calculs.py                ← tous les calculs MN90 (lecture des tables, successives, consécutives)
├── quiz.py                   ← fabrique les questions du quiz et leurs explications
├── pdf_vues.py               ← place les cadres rouges sur les pages du PDF
├── preparer_donnees_pdf.py   ← extrait les tables du PDF officiel (déjà fait, inutile de le relancer)
├── data/                     ← les tables officielles (CSV) et la position des lignes dans le PDF
├── templates/                ← les pages HTML
├── static/                   ← images des pages du PDF, style, animation du plongeur
├── requirements.txt          ← la liste des bibliothèques Python nécessaires
├── lancer_mac.command        ← lanceur Mac
└── lancer_windows.bat        ← lanceur Windows
```

**Comment les données ont été vérifiées :** les 364 lignes de la table principale et les tableaux I et II ont été extraits automatiquement du PDF officiel. Ils ont ensuite été comparés à une deuxième saisie indépendante, sans aucune différence. Enfin, chaque DTR a été recalculée avec le tableau IV (paliers + temps de remontée) : les 364 lignes sont cohérentes.

**Lancer à la main** (pour ceux qui connaissent le terminal) :

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python app.py                    # puis ouvrir http://127.0.0.1:5001
```

---

*Projet personnel réalisé pour apprendre Python. Tables : FFESSM, établies à partir des tables MN90 de la Marine nationale.*
