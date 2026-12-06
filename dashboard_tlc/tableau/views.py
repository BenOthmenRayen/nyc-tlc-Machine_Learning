from django import forms
from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import render

from .services import donnees, modele, resultats as R


def _absent(request, fichier):
    return render(request, "tableau/absent.html", {"fichier": fichier})


# --------------------------------------------------------------------------- accueil
@login_required
def accueil(request):
    resume = donnees.resume_dataset()
    if resume is None:
        return _absent(request, "ml_data/dataset_supervise.csv")
    t = R.AVANCEE["tranche"]
    contexte = {
        "resume": resume,
        "comparaison": {"noms": ["Référence naïve"] + [R.MODELES[k]["nom"].split(" (")[0] for k in R.ORDRE],
                        "mae": [R.REFERENCE["MAE"]] + [R.MODELES[k]["avec"]["MAE"] for k in R.ORDRE]},
        "tranche": t,
        "hasard": R.AVANCEE["part_hasard"],
    }
    return render(request, "tableau/accueil.html", contexte)


# --------------------------------------------------------------------------- données
@login_required
def donnees_brutes(request):
    return render(request, "tableau/donnees_brutes.html", {"fichiers": donnees.fichiers_bruts(),
                                                           "racine": donnees.racine()})


@login_required
def univariee(request):
    if donnees.dataset_supervise() is None:
        return _absent(request, "ml_data/dataset_supervise.csv")
    return render(request, "tableau/univariee.html", {
        "numeriques": donnees.VARIABLES_NUMERIQUES, "discretes": donnees.VARIABLES_DISCRETES})


@login_required
def api_univariee(request):
    return JsonResponse(donnees.univariee(request.GET.get("variable", "part_taxi")))


@login_required
def bivariee(request):
    if donnees.dataset_supervise() is None:
        return _absent(request, "ml_data/dataset_supervise.csv")
    return render(request, "tableau/bivariee.html", {
        "discretes": [v for v in donnees.VARIABLES_DISCRETES if v != "ensemble"],
        "correlations": donnees.correlations(), "nuage": donnees.nuage_lag()})


@login_required
def api_bivariee(request):
    return JsonResponse(donnees.bivariee(request.GET.get("variable", "heure"), request.GET.get("mesure", "part_ponderee")))


@login_required
def features(request):
    if donnees.dataset_supervise() is None:
        return _absent(request, "ml_data/dataset_supervise.csv")
    return render(request, "tableau/features.html", {
        "colonnes": donnees.description_colonnes(), "apercu": donnees.apercu_dataset(),
        "variables": donnees.VARIABLES_NUMERIQUES + donnees.VARIABLES_DISCRETES})


# --------------------------------------------------------------------------- non supervisé
@login_required
def non_supervise(request):
    profil = donnees.profil_segments()
    if profil is None:
        return _absent(request, "ml_data/dataset_supervise.csv (colonne segment_zone)")
    zones = donnees.zones_par_segment()
    colonnes_zones = [c for c in ["zone_id", "nom_zone", "arrondissement", "segment_zone", "zone_cbd", "courses", "part_taxi"]
                      + [c for c in zones.columns if "dbscan" in c.lower() or "cluster" in c.lower()] if c in zones.columns]
    return render(request, "tableau/non_supervise.html", {
        "profil": profil, "scores": donnees.scores_k(), "acp": donnees.projection_acp(),
        "zones_entetes": colonnes_zones, "zones": zones[colonnes_zones].astype(str).values.tolist(),
        "segments": [s["segment"] for s in profil["segments"]],
        "arrondissements": sorted(zones["arrondissement"].dropna().unique().tolist())})


# --------------------------------------------------------------------------- supervisé
@login_required
def modeles(request):
    lignes = [["Référence naïve (lag_7j)", R.REFERENCE["MAE"], R.REFERENCE["RMSE"], R.REFERENCE["R2"], R.REFERENCE["p10"],
               R.REFERENCE["secteur"], "—"]]
    for k in R.ORDRE:
        m = R.MODELES[k]
        lignes.append([m["nom"], m["avec"]["MAE"], m["avec"]["RMSE"], m["avec"]["R2"], m["avec"].get("p10") or "—",
                       m["avec"].get("secteur") or "—", m["temps"]])
    graph = {
        "noms": ["Référence"] + [R.MODELES[k]["nom"].split(" (")[0] for k in R.ORDRE],
        "mae": [R.REFERENCE["MAE"]] + [R.MODELES[k]["avec"]["MAE"] for k in R.ORDRE],
        "rmse": [R.REFERENCE["RMSE"]] + [R.MODELES[k]["avec"]["RMSE"] for k in R.ORDRE],
        "r2": [R.REFERENCE["R2"]] + [R.MODELES[k]["avec"]["R2"] for k in R.ORDRE],
        "segments": R.SEGMENTS,
        "seg": {R.MODELES[k]["nom"].split(" (")[0]: R.MODELES[k]["seg_mae"] for k in R.ORDRE if R.MODELES[k]["seg_mae"]},
        "seg_naive": R.SEG_MAE_NAIVE,
        "apport": {R.MODELES[k]["nom"].split(" (")[0]: round(R.MODELES[k]["sans"]["MAE"] - R.MODELES[k]["avec"]["MAE"], 2)
                   for k in R.ORDRE},
    }
    return render(request, "tableau/modeles.html", {"lignes": lignes, "graph": graph,
                                                    "fiches": [R.MODELES[k] for k in R.ORDRE]})


@login_required
def modele_detail(request, cle):
    if cle not in R.MODELES:
        raise Http404
    m = R.MODELES[cle]
    graph = {
        "courbe": m["courbe"],
        "test": {"noms": ["Référence", "SANS segment", "AVEC segment"],
                 "mae": [R.REFERENCE["MAE"], m["sans"]["MAE"], m["avec"]["MAE"]],
                 "rmse": [R.REFERENCE["RMSE"], m["sans"]["RMSE"], m["avec"]["RMSE"]]},
        "segments": R.SEGMENTS, "seg_mae": m["seg_mae"], "seg_naive": R.SEG_MAE_NAIVE,
        "precision": None if m["avec"].get("p5") is None else {
            "noms": ["±5 points", "±10 points", "±15 points"],
            "naive": [R.REFERENCE["p5"], R.REFERENCE["p10"], R.REFERENCE["p15"]],
            "modele": [m["avec"]["p5"], m["avec"]["p10"], m["avec"]["p15"]]},
    }
    confusion = None
    if m["confusion"]:
        (a, b), (c, d) = m["confusion"]
        confusion = {"vv": a, "vt": b, "tv": c, "tt": d,
                     "rappel_vtc": round(a / (a + b) * 100, 1), "rappel_taxi": round(d / (c + d) * 100, 1)}
    metriques = [
        ["Référence naïve (lag_7j)", R.REFERENCE["MAE"], R.REFERENCE["RMSE"], R.REFERENCE["R2"]],
        [f"{m['nom']} SANS segment", m["sans"]["MAE"], m["sans"]["RMSE"], m["sans"]["R2"]],
        [f"{m['nom']} AVEC segment", m["avec"]["MAE"], m["avec"]["RMSE"], m["avec"]["R2"]],
    ]
    return render(request, "tableau/modele_detail.html", {
        "m": m, "graph": graph, "confusion": confusion, "metriques": metriques,
        "gain": round(R.REFERENCE["MAE"] - m["avec"]["MAE"], 2),
        "apport": round(m["sans"]["MAE"] - m["avec"]["MAE"], 2)})


@login_required
def analyse_avancee(request):
    a = R.AVANCEE
    return render(request, "tableau/analyse_avancee.html", {"a": a, "graph": {
        "volume": a["volume"], "segments": a["segments"], "mois": a["mois"],
        "tranche": a["tranche"], "odds": a["odds"]}})


class FormulairePrediction(forms.Form):
    zone = forms.TypedChoiceField(coerce=int, label="Zone")
    date = forms.DateField(label="Date", widget=forms.DateInput(attrs={"type": "date"}))
    tranche = forms.TypedChoiceField(coerce=int, label="Tranche horaire")

    def __init__(self, *args, choix=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["zone"].choices = choix["zones"]
        self.fields["tranche"].choices = choix["tranches"]
        self.fields["date"].widget.attrs.update({"min": choix["date_min"], "max": choix["date_max"]})
        for f in self.fields.values():
            f.widget.attrs["class"] = "form-select" if isinstance(f, forms.ChoiceField) else "form-control"


@login_required
def prediction(request):
    choix = modele.choix_formulaire()
    if choix is None:
        return _absent(request, "ml_data/dataset_supervise_tranche.csv (partie 5 du notebook 13)")
    resultat = None
    if request.method == "POST":
        form = FormulairePrediction(request.POST, choix=choix)
        if form.is_valid():
            resultat = modele.predire(form.cleaned_data["zone"], form.cleaned_data["date"], form.cleaned_data["tranche"])
    else:
        form = FormulairePrediction(choix=choix, initial={"date": "2025-03-12", "tranche": 2})
    paquet = modele.charger()
    return render(request, "tableau/prediction.html", {
        "form": form, "resultat": resultat, "choix": choix,
        "modele_pret": paquet is not None, "metriques": paquet["metriques"] if paquet else None,
        "moteur": paquet["moteur"] if paquet else None})
