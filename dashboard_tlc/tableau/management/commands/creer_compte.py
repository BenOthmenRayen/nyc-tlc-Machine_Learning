from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Crée (ou remplace) l'unique compte autorisé à se connecter au tableau de bord."

    def add_arguments(self, parser):
        parser.add_argument("identifiant")
        parser.add_argument("mot_de_passe")

    def handle(self, *args, **options):
        User = get_user_model()
        User.objects.exclude(username=options["identifiant"]).delete()   # un seul compte
        user, _ = User.objects.get_or_create(username=options["identifiant"])
        user.set_password(options["mot_de_passe"])
        user.is_active = True
        user.save()
        self.stdout.write(self.style.SUCCESS(f"Compte unique prêt : {user.username}"))
