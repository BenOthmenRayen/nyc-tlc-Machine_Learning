"""Modèle de prédiction retenu : XGBoost binomial pondéré par le volume, au niveau zone × tranche horaire.

Entraînement : python manage.py entrainer_modele  (lit ml_data/dataset_supervise_tranche.csv)
"""
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from django.conf import settings

from .donnees import TRANCHES, dataset_tranche

NUM_T = ["tranche", "jour_semaine", "week_end", "mois", "jour_ferie", "periode_cbd", "zone_cbd",
         "lag_1j", "lag_7j", "moy_7j", "log_n_lag_1j", "log_n_lag_7j"]
CATS = ["arrondissement", "segment_zone"]
PARAMS_XGB = dict(learning_rate=0.03, max_depth=8, n_estimators=800, min_child_weight=50,
                  subsample=0.8, colsample_bytree=0.8, tree_method="hist", random_state=42, n_jobs=-1)


def chemin_modele() -> Path:
    return Path(settings.MODELE_DIR) / "modele_tranche.joblib"


def matrice(d, colonnes=None):
    X = pd.get_dummies(d[NUM_T + CATS], columns=CATS, dtype=int)
    X.columns = [str(c).replace("[", "(").replace("]", ")").replace("<", "inf") for c in X.columns]
    if colonnes is not None:
        X = X.reindex(columns=colonnes, fill_value=0)
    return X.astype(float)


def entrainer():
    df = dataset_tranche()
    if df is None:
        raise FileNotFoundError("dataset_supervise_tranche.csv introuvable (exécute la partie 5 du notebook 13).")
    train = df[df["ensemble"] == "apprentissage"]
    test = df[df["ensemble"].str.contains("test", case=False)]
    X_tr = matrice(train)
    X_te = matrice(test, X_tr.columns)
    try:
        from xgboost import XGBRegressor
        modele = XGBRegressor(objective="reg:logistic", **PARAMS_XGB)
        moteur = "XGBoost (reg:logistic, pondéré par le volume)"
    except ImportError:
        from sklearn.ensemble import HistGradientBoostingRegressor
        modele = HistGradientBoostingRegressor(max_depth=8, learning_rate=0.05, max_iter=500, random_state=42)
        moteur = "HistGradientBoosting (xgboost non installé)"
    modele.fit(X_tr, train["part_taxi"].values, sample_weight=train["n_total"].values)
    pred = np.clip(modele.predict(X_te), 0, 1)
    y = test["part_taxi"].values
    metriques = {
        "MAE": round(float(np.abs(y - pred).mean() * 100), 2),
        "MAE_ponderee": round(float(np.average(np.abs(y - pred), weights=test["n_total"]) * 100), 2),
        "R2": round(float(1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()), 3),
        "lignes_apprentissage": int(len(train)), "lignes_test": int(len(test)),
    }
    paquet = {"modele": modele, "colonnes": list(X_tr.columns), "metriques": metriques, "moteur": moteur}
    chemin_modele().parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(paquet, chemin_modele())
    charger.cache_clear()
    return paquet


@lru_cache(maxsize=1)
def charger():
    if not chemin_modele().exists():
        return None
    return joblib.load(chemin_modele())


def choix_formulaire():
    df = dataset_tranche()
    if df is None:
        return None
    zones = (df.groupby("zone_id").agg(arrondissement=("arrondissement", "first"), segment=("segment_zone", "first"))
             .reset_index().sort_values(["arrondissement", "zone_id"]))
    return {
        "zones": [(int(r.zone_id), f"Zone {r.zone_id} – {r.arrondissement} ({r.segment})") for r in zones.itertuples()],
        "date_min": df["date"].min().strftime("%Y-%m-%d"),
        "date_max": df["date"].max().strftime("%Y-%m-%d"),
        "tranches": list(enumerate(TRANCHES)),
    }


def predire(zone_id, date, tranche):
    paquet = charger()
    if paquet is None:
        return {"erreur": "Le modèle n'est pas encore entraîné : exécute « python manage.py entrainer_modele »."}
    df = dataset_tranche()
    ligne = df[(df["zone_id"] == zone_id) & (df["date"] == pd.Timestamp(date)) & (df["tranche"] == tranche)]
    if ligne.empty:
        return {"erreur": "Aucune donnée pour cette zone, cette date et cette tranche (pas de courses enregistrées "
                          "ou pas d'historique sur les 7 jours précédents). Essaie une autre date ou une autre tranche."}
    r = ligne.iloc[0]
    p = float(np.clip(paquet["modele"].predict(matrice(ligne, paquet["colonnes"]))[0], 0, 1))
    reel = float(r["part_taxi"])
    historique = df[(df["zone_id"] == zone_id) & (df["tranche"] == tranche)
                    & (df["date"] < pd.Timestamp(date)) & (df["date"] >= pd.Timestamp(date) - pd.Timedelta(days=14))]
    return {
        "zone": int(zone_id), "arrondissement": r["arrondissement"], "segment": r["segment_zone"],
        "tranche": TRANCHES[int(tranche)], "date": pd.Timestamp(date).strftime("%d/%m/%Y"),
        "jeu": r["ensemble"], "courses": int(r["n_total"]),
        "prediction": round(p * 100, 1), "part_vtc": round(100 - p * 100, 1), "reel": round(reel * 100, 1), "erreur": round(abs(p - reel) * 100, 1),
        "naive": round(float(r["lag_7j"]) * 100, 1), "moy_7j": round(float(r["moy_7j"]) * 100, 1),
        "secteur": "Taxi" if p > 0.5 else "VTC",
        "historique": {"dates": historique["date"].dt.strftime("%d/%m").tolist(),
                       "parts": (historique["part_taxi"] * 100).round(1).tolist()},
        "metriques": paquet["metriques"], "moteur": paquet["moteur"],
    }
