// ===== Animation du plongeur sur le graphique =====

const DUREE_ANIMATION = 8;     // secondes pour animer UNE plongée
const ARRET_PALIER = 1500;     // millisecondes d'arrêt en arrivant à un palier
const ARRET_SURFACE = 2000;    // millisecondes d'arrêt entre 2 plongées
const IMAGE = 16;              // millisecondes entre 2 images (~60 images/s)
const PAS_REMONTEE = 0.001;     // pendant une remontée : minutes de plongée par image (plus petit = plus lent)


// 1. Où est le plongeur à l'instant t ? (profondeur + ce qu'il fait)
function etatA(points, t) {
  const fin = points[points.length - 1].x;
  if (t >= fin) return { prof: 0, texte: "Surface ✅", palier: null };

  const profMax = Math.max(...points.map(p => p.y));

  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1];
    const b = points[i];
    if (t <= b.x && b.x > a.x) {
      // Interpolation : on avance "en ligne droite" entre a et b
      const ratio = (t - a.x) / (b.x - a.x);
      const prof = a.y + (b.y - a.y) * ratio;

      if (b.y > a.y) return { prof: prof, texte: "⬇️ Descente", palier: null };
      if (b.y < a.y) return { prof: prof, texte: "⬆️ Remontée", palier: null };
      if (a.y === profMax) return { prof: prof, texte: "🐠 Au fond", palier: null };

      const reste = Math.ceil(b.x - t);            // minutes restantes au palier
      return { prof: prof, texte: "🟠 Palier à " + a.y + " m — reste " + reste + " min", palier: a.y };
    }
  }
  return { prof: 0, texte: "Surface ✅", palier: null };
}

// 2. Transformer 12.5 minutes en "12:30"
function formatTemps(t) {
  const min = Math.floor(t);
  const sec = Math.floor((t - min) * 60);
  return min + ":" + String(sec).padStart(2, "0");
}

// 3. Fabriquer une petite image avec l'emoji (Chart.js accepte une image comme point)
function imageEmoji(emoji) {
  const c = document.createElement("canvas");
  c.width = 40;
  c.height = 40;
  const ctx = c.getContext("2d");
  ctx.font = "30px sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(emoji, 20, 22);
  return c;
}

// 4. Lancer l'animation sur une liste de plongées : [{nom: "...", points: [...]}, ...]
function animerPlongeur(chart, plongees) {
  const info = document.getElementById("info-plongeur");
  const boutonPause = document.getElementById("pause");
  const boutonRejouer = document.getElementById("rejouer");

  // Le plongeur = une courbe d'un seul point, dessiné avec l'emoji
  const plongeur = {
    label: "Plongeur",
    data: [{ x: 0, y: 0 }],
    pointStyle: imageEmoji("🤿"),
    pointRadius: 20,
    showLine: false,
    clip: false
  };
  chart.data.datasets.push(plongeur);
  // On cache "Plongeur" dans la légende
  chart.options.plugins.legend.labels.filter = item => item.text !== "Plongeur";

  // État de l'animation
  let numero = 0;            // quelle plongée (0 = la 1re)
  let t = 0;                 // temps dans la plongée (minutes)
  let dernierPalier = null;  // pour ne s'arrêter qu'une fois par palier
  let enPause = false;
  let prochain = null;       // le "minuteur" de la prochaine image

  function image() {
    if (enPause) return;

    const pl = plongees[numero];
    const fin = pl.points[pl.points.length - 1].x;
    const pas = fin / (DUREE_ANIMATION * 1000 / IMAGE);
    const etat = etatA(pl.points, t);

    // Dessiner le plongeur et le texte
    plongeur.data = [{ x: t, y: etat.prof }];
    chart.update("none");
    info.textContent = pl.nom + "   |   ⏱ " + formatTemps(t) + "   |   "
                     + etat.prof.toFixed(1) + " m   |   " + etat.texte;

    // Cas 1 : on arrive sur un NOUVEAU palier -> petit arrêt
    if (etat.palier !== null && etat.palier !== dernierPalier) {
      dernierPalier = etat.palier;
      t += pas;
      prochain = setTimeout(image, ARRET_PALIER);
      return;
    }
    if (etat.palier === null) dernierPalier = null;

    // Cas 2 : la plongée continue
    if (t < fin) {
      // Pendant une remontée, on avance plus lentement
      let avance = pas;
      if (etat.texte.startsWith("⬆️")) {
        avance = Math.min(pas, PAS_REMONTEE);
      }
      t = Math.min(fin, t + avance);
      prochain = setTimeout(image, IMAGE);
    }
    // Cas 3 : plongée finie, mais il en reste une autre -> intervalle de surface
    else if (numero < plongees.length - 1) {
      info.textContent += "   →   intervalle de surface…";
      numero += 1;
      t = 0;
      prochain = setTimeout(image, ARRET_SURFACE);
    }
    // Cas 4 : tout est fini -> rien à faire
  }

  // Bouton Pause / Reprendre
  boutonPause.onclick = function () {
    if (enPause) {
      enPause = false;
      boutonPause.textContent = "⏸ Pause";
      image();
    } else {
      enPause = true;
      clearTimeout(prochain);           // annule l'image prévue
      boutonPause.textContent = "▶ Reprendre";
    }
  };

  // Bouton Rejouer : on remet tout à zéro
  boutonRejouer.onclick = function () {
    clearTimeout(prochain);
    numero = 0;
    t = 0;
    dernierPalier = null;
    enPause = false;
    boutonPause.textContent = "⏸ Pause";
    image();
  };

  image();   // départ automatique
}