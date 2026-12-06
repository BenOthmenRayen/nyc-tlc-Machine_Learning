# Tableau de bord NYC TLC – Taxis vs VTC (Objectif 6)

Application Django qui présente tout le travail Machine Learning du projet : les données, l'analyse exploratoire, la segmentation
des zones (non supervisé), les 4 modèles supervisés, l'analyse avancée et un formulaire de prédiction.

## 1. Où placer le dossier

Copie le dossier `dashboard_tlc` **dans le dossier des notebooks** (`NOOTEBOOK_VF`), à côté de `ml_data`, `agg_data`, `clean_data`…

```
NOOTEBOOK_VF/
├── ml_data/                  ← dataset_supervise.csv, dataset_supervise_tranche.csv, zones_segments.csv…
├── agg_data/  clean_data/  renamed_data/
├── 01_extraction_nettoyage.ipynb … 13_analyse_avancee.ipynb
└── dashboard_tlc/            ← ce dossier
```

L'application lit les fichiers du dossier parent. Pour un autre emplacement, définis la variable d'environnement
`TLC_DATA_ROOT` avec le chemin du dossier des notebooks.

Fichiers nécessaires :
- `ml_data/dataset_supervise.csv` (notebook 08) : pour toutes les pages d'analyse ;
- `ml_data/dataset_supervise_tranche.csv` (partie 5 du notebook 13) : pour la prédiction.

Fichiers utilisés s'ils existent : `zones_segments.csv`, `scores_k_avant_acp.csv`, `scores_k_apres_acp.csv`, `X_acp.csv`,
`*_renomme.csv`, `*_clean.csv.gz`, `*_zone.csv`.

## 2. Installation et lancement (une seule fois)

Dans un terminal, depuis le dossier `dashboard_tlc` :

```bash
python -m venv venv
venv\Scripts\activate            # Windows   (Linux / Mac : source venv/bin/activate)
pip install -r requirements.txt

python manage.py migrate                          # crée la base des comptes (SQLite)
python manage.py creer_compte admin MonMotDePasse # crée l'UNIQUE compte autorisé
python manage.py entrainer_modele                 # entraîne et sauvegarde le modèle de prédiction (~1 min)
python manage.py runserver
```

Ouvre ensuite http://127.0.0.1:8000 et connecte-toi avec le compte créé.

Pour les lancements suivants : `venv\Scripts\activate` puis `python manage.py runserver`.

> Les graphiques et le style viennent de CDN (Bootstrap, Chart.js) : une connexion Internet est nécessaire à l'affichage.

## 3. Les pages

| Section | Page | Contenu |
|---|---|---|
| Vue d'ensemble | Accueil | Chiffres clés, question du projet, résumé des résultats |
| Comprendre les données | Données brutes | Les 4 catégories TLC, étapes de traitement, colonnes et aperçu |
| | Analyse univariée | Distribution de chaque variable (sélecteur dynamique) |
| | Analyse bivariée | Part des taxis selon chaque variable, nuage lag_7j / cible, corrélations |
| | Feature engineering | Dictionnaire des colonnes, statistiques, valeurs de chaque colonne |
| Non supervisé | Segmentation | Profil des 5 segments, courbes horaires, choix de k, ACP, liste des zones filtrable |
| Supervisé | Comparaison | Les 4 modèles côte à côte |
| | KNN / Arbre / SVR / XGBoost | Une page par modèle : principe, réglage, résultats, confusion, segments, interprétation |
| | Analyse avancée | Preuve du plancher du hasard, corrections, modèle interprétable, agrégation par tranche horaire |
| | Prédiction | Formulaire zone + date + tranche horaire → part des taxis prédite, réelle et historique |

## 4. Organisation du code

```
dashboard_tlc/
├── config/                 réglages Django (settings.py : DATA_ROOT, connexion)
├── tableau/
│   ├── services/
│   │   ├── donnees.py      lecture des CSV + calculs d'analyse (mis en cache)
│   │   ├── resultats.py    résultats des notebooks 09 à 13 (valeurs exactes)
│   │   └── modele.py       entraînement et prédiction (XGBoost binomial, zone × tranche horaire)
│   ├── management/commands/
│   │   ├── creer_compte.py      compte unique
│   │   └── entrainer_modele.py  entraînement du modèle
│   ├── templates/tableau/  pages HTML
│   ├── static/tableau/     style.css, app.js (graphiques)
│   ├── views.py  urls.py  contexte.py (menu latéral)
└── modele/                 modèle entraîné (modele_tranche.joblib, ignoré par Git)
```

## 5. Git

`db.sqlite3` et le modèle entraîné sont exclus par `.gitignore` : après un `git clone`, refaire `migrate`, `creer_compte` et
`entrainer_modele`.
