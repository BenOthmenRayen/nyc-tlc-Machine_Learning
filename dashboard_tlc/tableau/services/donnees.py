"""Lecture des fichiers du projet et calculs d'analyse (mis en cache en mémoire).

Tous les fichiers sont cherchés à partir de settings.DATA_ROOT (le dossier des notebooks),
dans les sous-dossiers ml_data/, agg_data/, renamed_data/, clean_data/, etc.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from django.conf import settings

TRANCHES = ["Nuit", "Pointe du matin", "Journée", "Pointe du soir", "Soirée"]
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
CATEGORIES = ["yellow", "green", "fhv", "hvfhv"]

# Dictionnaire des colonnes du dataset supervisé (page Feature engineering)
DICTIONNAIRE = {
    "date_heure": ("Temps", "Date et heure du créneau (une ligne = une zone pendant une heure)."),
    "zone_id": ("Identifiant", "Identifiant officiel TLC de la zone (LocationID)."),
    "arrondissement": ("Zone", "Arrondissement (borough) de la zone : Manhattan, Brooklyn, Queens, Bronx, Staten Island, EWR."),
    "segment_zone": ("Zone", "Segment de la zone issu de mon clustering K-Means (partie non supervisée)."),
    "zone_cbd": ("Zone", "1 si la zone est dans le périmètre du péage urbain de Manhattan (CBD)."),
    "heure": ("Temps", "Heure de la journée (0 à 23)."),
    "jour_semaine": ("Temps", "Jour de la semaine (0 = lundi, 6 = dimanche)."),
    "week_end": ("Temps", "1 si samedi ou dimanche."),
    "mois": ("Temps", "Mois de l'année (1 à 12)."),
    "jour_ferie": ("Temps", "1 si jour férié américain."),
    "periode_cbd": ("Temps", "1 si la date est après l'entrée en vigueur du péage CBD (5 janvier 2025)."),
    "lag_1j": ("Historique", "Part des taxis dans la même zone, à la même heure, la veille."),
    "lag_7j": ("Historique", "Part des taxis dans la même zone, à la même heure, une semaine plus tôt."),
    "moy_7j": ("Historique", "Moyenne de la part des taxis sur les 7 derniers jours (même zone, même heure)."),
    "n_total": ("Volume", "Nombre total de courses (taxis + VTC) de la ligne : dénominateur de la cible."),
    "part_taxi": ("Cible", "Part des courses réalisées par les taxis (Yellow + Green) : variable à prédire."),
    "ensemble": ("Découpage", "Jeu d'appartenance : apprentissage ou test (mars 2025)."),
}

VARIABLES_NUMERIQUES = ["part_taxi", "n_total", "lag_1j", "lag_7j", "moy_7j"]
VARIABLES_DISCRETES = ["heure", "jour_semaine", "mois", "week_end", "jour_ferie", "periode_cbd",
                       "zone_cbd", "segment_zone", "arrondissement", "tranche_horaire", "ensemble"]


# --------------------------------------------------------------------------- fichiers
def racine() -> Path:
    return Path(settings.DATA_ROOT)


@lru_cache(maxsize=None)
def trouver(nom: str):
    """Cherche un fichier par son nom dans DATA_ROOT (hors dossier du tableau de bord)."""
    dossier_app = Path(settings.BASE_DIR).resolve()
    for chemin in sorted(racine().rglob(nom)):
        if dossier_app not in chemin.resolve().parents and chemin.is_file():
            return chemin
    return None


def lire_csv(nom, **kwargs):
    chemin = trouver(nom)
    if chemin is None:
        return None
    try:
        return pd.read_csv(chemin, **kwargs)
    except Exception:
        return None


def taille_mo(chemin):
    return round(chemin.stat().st_size / 1024 ** 2, 1) if chemin else None


# --------------------------------------------------------------------------- datasets
@lru_cache(maxsize=1)
def dataset_supervise():
    df = lire_csv("dataset_supervise.csv")
    if df is None:
        return None
    df["date_heure"] = pd.to_datetime(df["date_heure"])
    df["tranche_horaire"] = pd.cut(df["heure"], [-1, 5, 9, 15, 19, 23], labels=TRANCHES).astype(str)
    df["nb_taxi"] = (df["part_taxi"] * df["n_total"]).round()
    return df


@lru_cache(maxsize=1)
def dataset_tranche():
    df = lire_csv("dataset_supervise_tranche.csv")
    if df is None:
        return None
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()
    return df


def resume_dataset():
    df = dataset_supervise()
    if df is None:
        return None
    return {
        "lignes": len(df),
        "zones": int(df["zone_id"].nunique()),
        "debut": df["date_heure"].min().strftime("%d/%m/%Y"),
        "fin": df["date_heure"].max().strftime("%d/%m/%Y"),
        "courses": int(df["n_total"].sum()),
        "part_taxi_ponderee": round(float(np.average(df["part_taxi"], weights=df["n_total"])) * 100, 1),
        "lignes_apprentissage": int((df["ensemble"] == "apprentissage").sum()),
        "lignes_test": int(df["ensemble"].str.contains("test", case=False).sum()),
        "mois": sorted(df["date_heure"].dt.strftime("%Y-%m").unique().tolist()),
    }


# --------------------------------------------------------------------------- données brutes
def apercu_fichier(chemin, nrows=300):
    try:
        ech = pd.read_csv(chemin, nrows=nrows, low_memory=False)
    except Exception as e:
        return {"erreur": str(e)}
    colonnes = [{"nom": c, "type": str(ech[c].dtype),
                 "manquants": round(float(ech[c].isna().mean()) * 100, 1),
                 "exemple": "" if ech[c].dropna().empty else str(ech[c].dropna().iloc[0])[:40]}
                for c in ech.columns]
    apercu = ech.head(8).astype(str)
    return {"colonnes": colonnes, "entetes": list(apercu.columns), "lignes": apercu.values.tolist()}


@lru_cache(maxsize=1)
def fichiers_bruts():
    """Pour chaque catégorie : fichier renommé (sinon nettoyé), taille, colonnes et aperçu."""
    resultat = []
    for cat in CATEGORIES:
        etapes = []
        for etape, nom in [("Renommé", f"{cat}_renomme.csv"), ("Nettoyé", f"{cat}_clean.csv.gz"),
                           ("Agrégé par zone", f"{cat}_zone.csv")]:
            chemin = trouver(nom)
            if chemin:
                etapes.append({"etape": etape, "fichier": nom, "taille": taille_mo(chemin),
                               "dossier": chemin.parent.name})
        source = next((trouver(n) for n in [f"{cat}_renomme.csv", f"{cat}_clean.csv.gz", f"{cat}_zone.csv"] if trouver(n)), None)
        resultat.append({"categorie": cat, "etapes": etapes,
                         "apercu": apercu_fichier(source) if source else None,
                         "source": source.name if source else None})
    return resultat


# --------------------------------------------------------------------------- univariée
def univariee(variable):
    df = dataset_supervise()
    if df is None or variable not in df.columns:
        return {"erreur": "variable inconnue"}
    s = df[variable]
    if variable in VARIABLES_NUMERIQUES:
        valeurs = np.log10(s.clip(lower=1)) if variable == "n_total" else s
        comptes, bords = np.histogram(valeurs.dropna(), bins=30)
        if variable == "n_total":
            etiquettes = [f"{10 ** b:.0f}" for b in bords[:-1]]
        else:
            etiquettes = [f"{b:.2f}" for b in bords[:-1]]
        stats = {"Moyenne": s.mean(), "Médiane": s.median(), "Écart-type": s.std(), "Minimum": s.min(),
                 "Maximum": s.max(), "Asymétrie": s.skew(), "Valeurs manquantes (%)": s.isna().mean() * 100}
        return {"type": "numerique", "etiquettes": etiquettes, "valeurs": comptes.tolist(),
                "stats": [[k, round(float(v), 3)] for k, v in stats.items()],
                "echelle_log": variable == "n_total"}
    comptes = s.value_counts().sort_index()
    if variable == "jour_semaine":
        etiquettes = [JOURS[int(i)] for i in comptes.index]
    elif variable == "tranche_horaire":
        comptes = comptes.reindex([t for t in TRANCHES if t in comptes.index])
        etiquettes = list(comptes.index)
    else:
        etiquettes = [str(i) for i in comptes.index]
    stats = [["Modalités", int(s.nunique())], ["Modalité la plus fréquente", str(s.mode().iloc[0])],
             ["Part de la plus fréquente (%)", round(float(s.value_counts(normalize=True).iloc[0]) * 100, 1)]]
    return {"type": "discrete", "etiquettes": etiquettes, "valeurs": comptes.astype(int).tolist(), "stats": stats}


# --------------------------------------------------------------------------- bivariée
def bivariee(variable, mesure):
    df = dataset_supervise()
    if df is None or variable not in df.columns:
        return {"erreur": "variable inconnue"}
    g = df.groupby(variable, observed=True)
    if mesure == "part_ponderee":
        serie = g["nb_taxi"].sum() / g["n_total"].sum() * 100
        titre = "Part des taxis pondérée par le volume (%)"
    elif mesure == "volume":
        serie = g["n_total"].mean()
        titre = "Nombre moyen de courses par ligne"
    else:
        serie = g["part_taxi"].mean() * 100
        titre = "Part moyenne des taxis par ligne (%)"
    if variable == "tranche_horaire":
        serie = serie.reindex([t for t in TRANCHES if t in serie.index])
    etiquettes = [JOURS[int(i)] for i in serie.index] if variable == "jour_semaine" else [str(i) for i in serie.index]
    return {"etiquettes": etiquettes, "valeurs": [round(float(v), 2) for v in serie.values], "titre": titre}


@lru_cache(maxsize=1)
def correlations():
    df = dataset_supervise()
    cols = ["part_taxi", "lag_1j", "lag_7j", "moy_7j", "n_total", "heure", "week_end", "zone_cbd", "periode_cbd", "jour_ferie"]
    cols = [c for c in cols if c in df.columns]
    m = df[cols].corr().round(2).fillna(0)
    return {"colonnes": cols, "lignes": [[c, m.loc[c].tolist()] for c in cols]}


@lru_cache(maxsize=1)
def nuage_lag():
    df = dataset_supervise()
    ech = df.sample(min(3000, len(df)), random_state=42)
    return [{"x": round(float(a), 3), "y": round(float(b), 3)} for a, b in zip(ech["lag_7j"], ech["part_taxi"])]


# --------------------------------------------------------------------------- feature engineering
@lru_cache(maxsize=1)
def description_colonnes():
    df = lire_csv("dataset_supervise.csv")
    lignes = []
    for c in df.columns:
        famille, texte = DICTIONNAIRE.get(c, ("Autre", ""))
        s = df[c]
        num = pd.api.types.is_numeric_dtype(s)
        lignes.append({
            "nom": c, "famille": famille, "description": texte, "type": str(s.dtype),
            "uniques": int(s.nunique()), "manquants": round(float(s.isna().mean()) * 100, 2),
            "min": round(float(s.min()), 3) if num else str(s.min())[:19],
            "max": round(float(s.max()), 3) if num else str(s.max())[:19],
            "moyenne": round(float(s.mean()), 3) if num else "—",
        })
    return lignes


def apercu_dataset(n=15):
    df = lire_csv("dataset_supervise.csv", nrows=n)
    return {"entetes": list(df.columns), "lignes": df.round(3).astype(str).values.tolist()}


# --------------------------------------------------------------------------- non supervisé
@lru_cache(maxsize=1)
def profil_segments():
    """Profil des 5 segments calculé à partir du dataset supervisé (toujours disponible)."""
    df = dataset_supervise()
    if df is None or "segment_zone" not in df.columns:
        return None
    nuit = df["heure"].between(0, 5)
    lignes = []
    for seg, g in df.groupby("segment_zone"):
        lignes.append({
            "segment": seg,
            "zones": int(g["zone_id"].nunique()),
            "part_taxi": round(float(g["nb_taxi"].sum() / g["n_total"].sum()) * 100, 1),
            "courses_moy": round(float(g["n_total"].mean()), 1),
            "part_courses": round(float(g["n_total"].sum() / df["n_total"].sum()) * 100, 1),
            "part_nuit": round(float(g.loc[nuit[g.index], "n_total"].sum() / g["n_total"].sum()) * 100, 1),
            "part_cbd": round(float(g.groupby("zone_id")["zone_cbd"].first().mean()) * 100, 1),
            "arrondissement": g["arrondissement"].mode().iloc[0],
        })
    lignes.sort(key=lambda d: -d["part_taxi"])
    par_heure = (df.groupby(["segment_zone", "heure"])["nb_taxi"].sum()
                 / df.groupby(["segment_zone", "heure"])["n_total"].sum() * 100).round(1)
    courbes = {seg: par_heure.loc[seg].reindex(range(24)).fillna(0).tolist() for seg in par_heure.index.levels[0]
               if seg in par_heure.index.get_level_values(0)}
    return {"segments": lignes, "courbes_heure": courbes}


@lru_cache(maxsize=1)
def zones_par_segment():
    """Liste des zones : priorité à zones_segments.csv, sinon reconstruite depuis le dataset."""
    df = dataset_supervise()
    base = (df.groupby("zone_id").agg(arrondissement=("arrondissement", "first"), segment_zone=("segment_zone", "first"),
                                      zone_cbd=("zone_cbd", "first"), courses=("n_total", "sum"), nb_taxi=("nb_taxi", "sum"))
            .reset_index())
    base["part_taxi"] = (base["nb_taxi"] / base["courses"] * 100).round(1)
    seg = lire_csv("zones_segments.csv")
    if seg is not None:
        cle = next((c for c in ["zone_id", "location_id", "LocationID", "PULocationID"] if c in seg.columns), None)
        nom = next((c for c in ["nom_zone", "zone", "Zone", "zone_nom"] if c in seg.columns and c != cle), None)
        autres = [c for c in seg.columns if "dbscan" in c.lower() or "cluster" in c.lower()]
        if cle:
            garder = [cle] + ([nom] if nom else []) + autres
            base = base.merge(seg[garder].drop_duplicates(cle).rename(columns={cle: "zone_id", **({nom: "nom_zone"} if nom else {})}),
                              on="zone_id", how="left")
    if "nom_zone" not in base.columns:
        base["nom_zone"] = "Zone " + base["zone_id"].astype(str)
    return base.sort_values(["segment_zone", "part_taxi"], ascending=[True, False])


def scores_k():
    """Courbes de choix de k (fichiers produits par le notebook K-Means), lues telles quelles."""
    sorties = []
    for nom, titre in [("scores_k_avant_acp.csv", "Avant ACP"), ("scores_k_apres_acp.csv", "Après ACP")]:
        df = lire_csv(nom)
        if df is None or df.shape[1] < 2:
            continue
        x = df.columns[0]
        series = [{"nom": c, "valeurs": [round(float(v), 4) for v in df[c]]}
                  for c in df.columns[1:] if pd.api.types.is_numeric_dtype(df[c])]
        sorties.append({"titre": titre, "x": [str(v) for v in df[x]], "nom_x": x, "series": series})
    return sorties


@lru_cache(maxsize=1)
def projection_acp():
    """Nuage ACP coloré par segment, uniquement si X_acp.csv contient le segment ou une clé de zone."""
    acp = lire_csv("X_acp.csv")
    if acp is None:
        return None
    num = [c for c in acp.columns if pd.api.types.is_numeric_dtype(acp[c]) and c.lower() not in ("zone_id", "location_id")]
    if len(num) < 2:
        return None
    if "segment_zone" not in acp.columns:
        cle = next((c for c in ["zone_id", "location_id", "LocationID"] if c in acp.columns), None)
        if cle is None:
            return None
        zones = zones_par_segment()[["zone_id", "segment_zone"]]
        acp = acp.rename(columns={cle: "zone_id"}).merge(zones, on="zone_id", how="inner")
    points = {}
    for seg, g in acp.groupby("segment_zone"):
        points[seg] = [{"x": round(float(a), 3), "y": round(float(b), 3)} for a, b in zip(g[num[0]], g[num[1]])]
    return {"axes": num[:2], "points": points}
