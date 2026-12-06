// Outils partagés pour les graphiques (Chart.js)
const COULEURS = ["#3b6cf6", "#f5b301", "#22a06b", "#e5484d", "#8e4ec6", "#0ea5b7", "#f76b15", "#64748b"];
const GRIS = "#94a3b8";

Chart.defaults.font.family = '"Segoe UI", system-ui, sans-serif';
Chart.defaults.color = "#4b5568";
Chart.defaults.plugins.legend.labels.boxWidth = 12;
Chart.defaults.maintainAspectRatio = false;

function donnees(id) {
  return JSON.parse(document.getElementById(id).textContent);
}

const _graphs = {};
function graphique(id, config) {
  if (_graphs[id]) _graphs[id].destroy();
  _graphs[id] = new Chart(document.getElementById(id), config);
  return _graphs[id];
}

function barres(id, etiquettes, series, options = {}) {
  return graphique(id, {
    type: "bar",
    data: {
      labels: etiquettes,
      datasets: series.map((s, i) => ({
        label: s.nom, data: s.valeurs, borderRadius: 4,
        backgroundColor: s.couleur || COULEURS[i % COULEURS.length],
      })),
    },
    options: Object.assign({
      plugins: { legend: { display: series.length > 1 } },
      scales: { y: { beginAtZero: true, title: { display: !!options.titreY, text: options.titreY || "" } } },
    }, options.extra || {}),
  });
}

function courbes(id, x, series, options = {}) {
  return graphique(id, {
    type: "line",
    data: {
      labels: x,
      datasets: series.map((s, i) => ({
        label: s.nom, data: s.valeurs, tension: 0.25, pointRadius: 3,
        borderColor: s.couleur || COULEURS[i % COULEURS.length],
        backgroundColor: s.couleur || COULEURS[i % COULEURS.length],
        borderDash: s.pointille ? [6, 4] : [],
      })),
    },
    options: {
      plugins: { legend: { display: series.length > 1 } },
      scales: {
        y: { beginAtZero: !!options.zero, title: { display: !!options.titreY, text: options.titreY || "" } },
        x: { title: { display: !!options.titreX, text: options.titreX || "" } },
      },
    },
  });
}

function nuage(id, groupes, options = {}) {
  return graphique(id, {
    type: "scatter",
    data: {
      datasets: Object.entries(groupes).map(([nom, pts], i) => ({
        label: nom, data: pts, pointRadius: options.rayon || 2.5,
        backgroundColor: (COULEURS[i % COULEURS.length]) + "99",
      })),
    },
    options: {
      plugins: { legend: { display: Object.keys(groupes).length > 1 } },
      scales: {
        x: { title: { display: true, text: options.titreX || "" } },
        y: { title: { display: true, text: options.titreY || "" } },
      },
    },
  });
}

// Filtre texte simple sur un tableau HTML
function filtrerTableau(idTableau, filtres) {
  document.querySelectorAll(`#${idTableau} tbody tr`).forEach(tr => {
    const texte = tr.textContent.toLowerCase();
    tr.style.display = filtres.every(f => !f || texte.includes(f.toLowerCase())) ? "" : "none";
  });
}
