from django.core.management.base import BaseCommand

from tableau.services.modele import chemin_modele, entrainer


class Command(BaseCommand):
    help = "Entraîne le modèle de prédiction (XGBoost binomial, zone × tranche horaire) et le sauvegarde."

    def handle(self, *args, **options):
        self.stdout.write("Entraînement en cours (environ 1 minute)...")
        paquet = entrainer()
        m = paquet["metriques"]
        self.stdout.write(self.style.SUCCESS(
            f"Modèle sauvegardé : {chemin_modele()}\n"
            f"Moteur : {paquet['moteur']}\n"
            f"Test : MAE = {m['MAE']} points | MAE pondérée = {m['MAE_ponderee']} | R² = {m['R2']}"))
