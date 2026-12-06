"""Menu latéral : une seule définition, partagée par toutes les pages."""

MENU = [
    ("Vue d'ensemble", [
        ("accueil", "Accueil", "bi-house-door"),
    ]),
    ("Comprendre les données", [
        ("donnees_brutes", "Données brutes", "bi-database"),
        ("univariee", "Analyse univariée", "bi-bar-chart"),
        ("bivariee", "Analyse bivariée", "bi-diagram-3"),
        ("features", "Feature engineering", "bi-gear-wide-connected"),
    ]),
    ("Non supervisé", [
        ("non_supervise", "Segmentation des zones", "bi-grid-3x3-gap"),
    ]),
    ("Supervisé", [
        ("modeles", "Comparaison des modèles", "bi-trophy"),
        ("modele_knn", "KNN", "bi-bullseye"),
        ("modele_arbre", "Arbre de décision", "bi-tree"),
        ("modele_svr", "SVR", "bi-vector-pen"),
        ("modele_xgboost", "XGBoost", "bi-lightning-charge"),
        ("analyse_avancee", "Analyse avancée", "bi-search"),
        ("prediction", "Prédiction", "bi-magic"),
    ]),
]


def navigation(request):
    actif = getattr(getattr(request, "resolver_match", None), "url_name", None)
    return {"menu": MENU, "page_active": actif}
