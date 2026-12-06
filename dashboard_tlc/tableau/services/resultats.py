"""Résultats obtenus dans les notebooks (09 à 13), repris tels quels pour l'affichage.

Ces valeurs viennent des sorties des notebooks exécutés : test = mars 2025 (106 511 lignes zone × heure).
"""

SEGMENTS = ["Aéroports et longs trajets", "Banlieue FHV", "Manhattan taxi", "Quartiers de sortie", "Résidentiel VTC"]
SEG_NB_LIGNES = [1964, 5815, 33477, 26990, 38265]
SEG_PART = [0.800, 0.049, 0.859, 0.415, 0.214]
SEG_MAE_NAIVE = [7.044, 4.331, 6.224, 14.305, 14.124]

REFERENCE = {"MAE": 11.02, "RMSE": 15.80, "R2": 0.774, "p5": 39.8, "p10": 59.2, "p15": 72.2, "secteur": 90.0}

MODELES = {
    "knn": {
        "nom": "KNN (k plus proches voisins)", "icone": "bi-bullseye", "url": "modele_knn",
        "principe": "Pour prédire une situation (zone × jour × heure), le KNN cherche dans l'apprentissage les k situations "
                    "les plus proches selon la distance entre leurs variables normalisées, puis fait la moyenne de leurs parts "
                    "de taxis. Il n'y a pas de vraie phase d'entraînement : le modèle mémorise les exemples. La normalisation "
                    "(StandardScaler) est indispensable, car le modèle repose sur des distances.",
        "parametres": [["n_neighbors", "20"], ["weights", "distance"], ["Normalisation", "StandardScaler (ajusté sur l'apprentissage)"]],
        "grille_colonnes": ["k", "pondération", "MAE validation"],
        "grille": [[20, "distance", 8.06], [20, "uniform", 8.08], [10, "distance", 8.13], [10, "uniform", 8.13],
                   [50, "distance", 8.16], [50, "uniform", 8.23], [100, "distance", 8.33], [5, "uniform", 8.36],
                   [5, "distance", 8.38], [100, "uniform", 8.43]],
        "courbe": {"x": [5, 10, 20, 50, 100], "titre": "MAE de validation selon k",
                   "series": {"distance": [8.38, 8.13, 8.06, 8.16, 8.33], "uniform": [8.36, 8.13, 8.08, 8.23, 8.43]}},
        "mae_validation": 8.06,
        "sans": {"MAE": 9.10, "RMSE": 12.83, "R2": 0.851, "p5": 43.5, "p10": 65.0, "p15": 79.4, "secteur": 91.6},
        "avec": {"MAE": 9.06, "RMSE": 12.79, "R2": 0.852, "p5": 43.7, "p10": 65.2, "p15": 79.6, "secteur": 91.6},
        "apprentissage": {"MAE": 0.21, "RMSE": 1.54, "R2": 0.998},
        "confusion": [[57516, 1292], [7641, 40062]],
        "seg_mae": [5.954, 3.472, 5.022, 11.867, 11.611],
        "temps": "88 s",
        "interpretation": [
            "La courbe de validation a une forme en U : avec k = 5, chaque prédiction dépend de quelques voisins et reproduit leur bruit (sur-apprentissage) ; avec k = 100, je moyenne des situations trop différentes (sous-apprentissage). k = 20 est le meilleur compromis, et la pondération par la distance réduit l'influence des voisins éloignés.",
            "Sur le test, le KNN réduit l'erreur de 1,96 point par rapport à la référence naïve (9,06 contre 11,02) et explique 85 % de la variance. Le segment n'apporte que 0,04 point.",
            "Le score d'apprentissage quasi parfait (MAE de 0,21) n'est pas un signe de sur-apprentissage : avec la pondération par la distance, chaque point d'apprentissage est son propre voisin à distance nulle. Le bon contrôle est l'écart entre la validation (8,06) et le test (9,06).",
            "Le modèle sous-estime la part des taxis quand elle est élevée (7 641 situations « taxi majoritaire » prédites VTC) : une moyenne de voisins tire les prédictions vers le centre.",
        ],
    },
    "arbre": {
        "nom": "Arbre de décision", "icone": "bi-tree", "url": "modele_arbre",
        "principe": "L'arbre découpe les données par une suite de questions simples sur les variables (par exemple « moy_7j > 0,51 ? ») "
                    "et prédit, dans chaque feuille, la moyenne de la part des taxis des exemples qui y arrivent. Il ne repose pas "
                    "sur des distances, donc la normalisation est inutile, et ses règles sont lisibles.",
        "parametres": [["max_depth", "10"], ["min_samples_leaf", "200"], ["Normalisation", "aucune (inutile pour un arbre)"]],
        "grille_colonnes": ["profondeur", "exemples min. par feuille", "MAE validation"],
        "grille": [[12, 200, 7.70], [10, 200, 7.70], [15, 200, 7.70], [8, 50, 7.71], [8, 200, 7.71],
                   [10, 500, 7.72], [15, 500, 7.72], [12, 500, 7.72], [8, 500, 7.73], [10, 50, 7.74]],
        "courbe": None,
        "mae_validation": 7.70,
        "sans": {"MAE": 8.99, "RMSE": 12.68, "R2": 0.854, "p5": 43.8, "p10": 65.3, "p15": 79.8, "secteur": 91.6},
        "avec": {"MAE": 9.00, "RMSE": 12.69, "R2": 0.854, "p5": 43.7, "p10": 65.4, "p15": 79.9, "secteur": 91.4},
        "apprentissage": {"MAE": 7.39, "RMSE": 10.52, "R2": 0.915},
        "confusion": [[57377, 1431], [7761, 39942]],
        "seg_mae": None,
        "temps": "1 s",
        "interpretation": [
            "Les profondeurs 10, 12 et 15 donnent la même MAE de validation (7,70) avec au moins 200 exemples par feuille : je retiens la profondeur 10, plus simple à résultat égal. Avec seulement 50 exemples par feuille, l'erreur remonte : l'arbre apprend le bruit.",
            "Sur le test, l'arbre obtient une MAE de 9,00 et un R² de 0,854 : il réduit l'erreur de 2,02 points par rapport à la référence. Le segment n'apporte rien (−0,01 point).",
            "L'écart entre apprentissage (7,39) et test (9,00) est un vrai indicateur pour un arbre : il reste modéré, ce qui montre que la contrainte de 200 exemples par feuille limite le sur-apprentissage.",
        ],
    },
    "svr": {
        "nom": "SVR (machine à vecteurs de support)", "icone": "bi-vector-pen", "url": "modele_svr",
        "principe": "Le SVR construit une fonction lisse qui passe au plus près des données en ignorant les erreurs plus petites "
                    "qu'epsilon (le « tube » de tolérance). C contrôle la régularisation : un C grand force le modèle à coller aux "
                    "données, un C petit le rend plus régulier. Son coût de calcul augmente très vite avec le nombre de lignes, "
                    "d'où un réglage sur 8 000 lignes et un entraînement final sur 20 000 lignes.",
        "parametres": [["C", "0,3"], ["epsilon", "0,02 (2 points)"], ["Lignes", "réglage 8 000 / entraînement 20 000"],
                       ["Vecteurs de support", "14 698"]],
        "grille_colonnes": ["C", "epsilon", "MAE validation"],
        "grille": [[0.3, 0.02, 8.52], [1.0, 0.02, 8.76], [0.3, 0.05, 8.80], [1.0, 0.05, 8.87], [3.0, 0.02, 9.04], [3.0, 0.05, 9.12]],
        "courbe": {"x": [0.3, 1.0, 3.0], "titre": "MAE de validation selon C",
                   "series": {"epsilon = 0,02": [8.52, 8.76, 9.04], "epsilon = 0,05": [8.80, 8.87, 9.12]}},
        "mae_validation": 8.52,
        "sans": {"MAE": 9.30, "RMSE": 12.60, "R2": 0.856, "p5": 40.0, "p10": 65.5, "p15": 80.0, "secteur": 92.0},
        "avec": {"MAE": 9.09, "RMSE": 12.56, "R2": 0.857, "p5": 42.7, "p10": 66.1, "p15": 80.4, "secteur": 92.0},
        "apprentissage": {"MAE": 7.03, "RMSE": 10.41, "R2": 0.917},
        "confusion": [[57327, 1481], [7067, 40636]],
        "seg_mae": [6.308, 5.419, 5.329, 11.603, 11.321],
        "temps": "325 s",
        "interpretation": [
            "La MAE augmente avec C quel que soit epsilon : mes données sont bruitées et profitent d'une forte régularisation. Un tube étroit (2 points) est toujours meilleur qu'un tube de 5 points. L'optimum (C = 0,3) est au bord de la grille : des valeurs plus petites seraient à tester.",
            "Sur le test, le SVR obtient la meilleure RMSE des 4 modèles d'origine (12,56) et le segment lui apporte un gain visible (0,21 point), mais sa MAE (9,09) reste proche des autres.",
            "Il fait moins bien que la référence sur Banlieue FHV (5,42 contre 4,33) : une fonction lisse a du mal à prédire exactement 0 dans des zones où il n'y a presque aucun taxi.",
            "73 % des lignes d'apprentissage sont des vecteurs de support : avec un tube étroit et une cible bruitée, la plupart des points sortent du tube, ce qui rend aussi le modèle lent (325 s).",
        ],
    },
    "xgboost": {
        "nom": "XGBoost", "icone": "bi-lightning-charge", "url": "modele_xgboost",
        "principe": "XGBoost construit des centaines de petits arbres les uns après les autres : chaque nouvel arbre corrige les "
                    "erreurs des précédents (boosting). Le pas d'apprentissage règle la part de chaque correction. Comme l'arbre, il "
                    "découpe par seuils et ne demande pas de normalisation.",
        "parametres": [["learning_rate", "0,03"], ["max_depth", "8"], ["n_estimators", "800"],
                       ["Régularisation", "min_child_weight = 50, subsample = 0,8, colsample_bytree = 0,8"]],
        "grille_colonnes": ["profondeur", "pas", "arbres", "MAE validation"],
        "grille": [[6, 0.03, 800, 7.28], [8, 0.03, 800, 7.28], [8, 0.03, 300, 7.29], [10, 0.03, 300, 7.29], [6, 0.10, 300, 7.29],
                   [4, 0.10, 800, 7.30], [10, 0.03, 800, 7.31], [8, 0.10, 300, 7.31], [6, 0.03, 300, 7.32], [6, 0.10, 800, 7.32]],
        "courbe": {"x": [4, 6, 8, 10], "titre": "MAE de validation selon la profondeur",
                   "series": {"pas 0,03 / 300 arbres": [7.40, 7.32, 7.29, 7.29], "pas 0,03 / 800 arbres": [7.34, 7.28, 7.28, 7.31],
                              "pas 0,1 / 300 arbres": [7.33, 7.29, 7.31, 7.35], "pas 0,1 / 800 arbres": [7.30, 7.32, 7.40, 7.52]}},
        "mae_validation": 7.28,
        "sans": {"MAE": 8.77, "RMSE": 12.38, "R2": 0.861, "p10": None, "secteur": None},
        "avec": {"MAE": 8.74, "RMSE": 12.35, "R2": 0.862, "p10": 66.1, "secteur": 93.2},
        "apprentissage": {"MAE": 6.90, "RMSE": 9.76, "R2": 0.927},
        "confusion": None,
        "seg_mae": [5.553, 3.582, 4.801, 11.388, 11.255],
        "temps": "27 s",
        "interpretation": [
            "Les dix meilleures combinaisons sont toutes entre 7,28 et 7,32 : XGBoost est très robuste au réglage. Le sur-apprentissage apparaît seulement quand le modèle est trop puissant (pas rapide, 800 arbres, profondeur 10 : 7,52).",
            "C'est le meilleur des 4 modèles sur le test : MAE de 8,74, RMSE de 12,35 et R² de 0,862, soit un gain de 2,28 points sur la référence. Il est aussi rapide (27 s).",
            "Il bat la référence dans tous les segments, y compris Banlieue FHV, et c'est le plus précis dans chaque segment. Les segments mixtes restent les plus difficiles (environ 11,3 points).",
            "L'écart apprentissage / test (6,90 contre 8,74) reste modéré : pas de sur-apprentissage marqué.",
        ],
    },
}

ORDRE = ["knn", "arbre", "svr", "xgboost"]

# ---------------------------------------------------------------- analyse avancée (notebook 13)
AVANCEE = {
    "reproduction": [
        ["Référence naïve (lag_7j)", 11.02, 15.80, 0.774, 5.13, 9.42],
        ["KNN", 9.06, 12.79, 0.852, 4.37, 7.71],
        ["Arbre", 9.00, 12.69, 0.854, 4.42, 7.63],
        ["SVR", 9.05, 12.60, 0.856, 4.78, 7.67],
        ["XGBoost", 8.74, 12.35, 0.862, 4.10, 7.36],
    ],
    "volume": {
        "classes": ["5-9", "10-19", "20-49", "50-99", "100+"],
        "part_lignes": [25.55, 30.27, 21.27, 8.39, 14.52],
        "naive": [15.69, 13.12, 10.20, 5.61, 2.75],
        "knn": [12.99, 10.49, 8.49, 4.81, 2.42],
        "arbre": [12.97, 10.30, 8.42, 4.97, 2.47],
        "svr": [13.09, 10.30, 8.19, 4.89, 3.02],
        "xgboost": [12.76, 10.09, 8.07, 4.57, 2.21],
        "plancher": [11.52, 8.61, 6.24, 3.43, 1.70],
        "zero_un": [29.21, 11.73, 3.73, 0.54, 0.06],
    },
    "plancher_global": 7.41, "mae_xgb": 8.74, "part_hasard": 85,
    "segments": [
        ["Banlieue FHV", 0.049, 0.046, 10, 3.582, 3.241, 0.341],
        ["Manhattan taxi", 0.859, 0.121, 80, 4.801, 4.189, 0.612],
        ["Aéroports et longs trajets", 0.800, 0.160, 144.5, 5.553, 4.226, 1.327],
        ["Résidentiel VTC", 0.214, 0.168, 10, 11.255, 9.710, 1.545],
        ["Quartiers de sortie", 0.415, 0.243, 17, 11.388, 9.287, 2.101],
    ],
    "corr_heure_volume": -0.58, "corr_heure_plancher": 0.94,
    "mois": {"x": ["2024-02 (app.)", "2024-03 (app.)", "2025-02 (app.)", "2025-03 (test)"], "y": [75.45, 75.71, 76.27, 78.46]},
    "r2_groupes": [["Segment seul", 0.810], ["Zone seule", 0.888], ["Zone × heure", 0.910], ["lag_7j seul (test)", 0.774]],
    "corrections": [
        ["C3 binomial pondéré + volume", 8.63, 12.23, 0.864, 4.01, 7.23],
        ["C2 XGBoost binomial pondéré", 8.66, 12.27, 0.864, 4.03, 7.26],
        ["C1 XGBoost pondéré", 8.68, 12.28, 0.863, 4.04, 7.27],
        ["XGBoost d'origine", 8.74, 12.35, 0.862, 4.10, 7.36],
        ["C4 cible lissée + volume", 9.04, 13.00, 0.847, 4.20, 7.67],
        ["C5 logistique interprétable", 9.16, 13.11, 0.844, 4.39, 7.74],
        ["Arbre lisible (profondeur 3)", 9.78, 13.60, 0.832, 4.90, 8.29],
    ],
    "odds": [["moy_7j", 3.639], ["Staten Island", 0.554], ["lag_7j", 1.466], ["lag_1j", 1.247], ["Brooklyn", 1.109],
             ["Queens", 1.102], ["volume de la veille (log)", 1.082], ["Manhattan taxi", 1.071], ["Résidentiel VTC", 0.943],
             ["Banlieue FHV", 0.945], ["zone CBD", 0.950]],
    "regles_arbre": [["moy_7j ≤ 0,10", 0.06], ["0,10 < moy_7j ≤ 0,20", 0.15], ["0,20 < moy_7j ≤ 0,33", 0.27],
                     ["0,33 < moy_7j ≤ 0,51", 0.41], ["0,51 < moy_7j ≤ 0,69", 0.66], ["0,69 < moy_7j ≤ 0,83", 0.81],
                     ["0,83 < moy_7j ≤ 0,91", 0.88], ["moy_7j > 0,91", 0.94]],
    "tranche": {
        "heure": {"lignes": 106511, "volume": 17, "naive": 11.02, "modele": 8.63, "plancher": 7.41, "r2": 0.864, "hasard": 86,
                  "moins20": 55.8, "moins10": 25.6},
        "tranche": {"lignes": 27260, "volume": 61, "naive": 7.24, "modele": 5.86, "plancher": 4.43, "r2": 0.922, "hasard": 76,
                    "moins20": 16.9, "moins10": 6.9, "pondere": 2.38, "secteur": 95.7},
    },
}
