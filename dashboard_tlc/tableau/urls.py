from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("connexion/", auth_views.LoginView.as_view(template_name="tableau/login.html",
                                                    redirect_authenticated_user=True), name="connexion"),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="deconnexion"),

    path("", views.accueil, name="accueil"),
    path("donnees/brutes/", views.donnees_brutes, name="donnees_brutes"),
    path("donnees/univariee/", views.univariee, name="univariee"),
    path("donnees/bivariee/", views.bivariee, name="bivariee"),
    path("donnees/features/", views.features, name="features"),
    path("non-supervise/", views.non_supervise, name="non_supervise"),
    path("supervise/modeles/", views.modeles, name="modeles"),
    path("supervise/knn/", views.modele_detail, {"cle": "knn"}, name="modele_knn"),
    path("supervise/arbre/", views.modele_detail, {"cle": "arbre"}, name="modele_arbre"),
    path("supervise/svr/", views.modele_detail, {"cle": "svr"}, name="modele_svr"),
    path("supervise/xgboost/", views.modele_detail, {"cle": "xgboost"}, name="modele_xgboost"),
    path("supervise/analyse-avancee/", views.analyse_avancee, name="analyse_avancee"),
    path("supervise/prediction/", views.prediction, name="prediction"),

    path("api/univariee/", views.api_univariee, name="api_univariee"),
    path("api/bivariee/", views.api_bivariee, name="api_bivariee"),
]
