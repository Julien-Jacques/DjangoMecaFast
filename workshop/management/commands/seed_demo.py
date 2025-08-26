from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from workshop.models import Vehicle, TaskType, WorkOrder, TaskInstance

class Command(BaseCommand):
    help = "Crée des données de démonstration pour MecaFast"
    def handle(self, *args, **kwargs):
        mech_group, _ = Group.objects.get_or_create(name="Mechanics")
        alice, _ = User.objects.get_or_create(username="alice", defaults={"email":"alice@example.com"}); alice.set_password("alice"); alice.save()
        bob, _ = User.objects.get_or_create(username="bob", defaults={"email":"bob@example.com"}); bob.set_password("bob"); bob.save()
        mech, _ = User.objects.get_or_create(username="mike", defaults={"email":"mike@garage.local"}); mech.set_password("mike"); mech.save(); mech.groups.add(mech_group)
        pneus, _ = TaskType.objects.get_or_create(name="Changement pneus", defaults={"duration_minutes":60})
        disques, _ = TaskType.objects.get_or_create(name="Changement disques", defaults={"duration_minutes":90})
        vidange, _ = TaskType.objects.get_or_create(name="Vidange", defaults={"duration_minutes":40})
        net_int, _ = TaskType.objects.get_or_create(name="Nettoyage intérieur", defaults={"duration_minutes":30})
        net_ext, _ = TaskType.objects.get_or_create(name="Lavage extérieur", defaults={"duration_minutes":20, "must_be_last":True})
        net_ext.prerequisites.add(net_int)
        v1, _ = Vehicle.objects.get_or_create(owner=alice, plate="AA-123-BB", defaults={"make":"Renault","model":"Clio 5"})
        v2, _ = Vehicle.objects.get_or_create(owner=alice, plate="CC-456-DD", defaults={"make":"Peugeot","model":"308"})
        v3, _ = Vehicle.objects.get_or_create(owner=bob, plate="EE-789-FF", defaults={"make":"Citroën","model":"C3"})
        for v in (v1, v2):
            wo = WorkOrder.objects.create(vehicle=v, description="Révision et divers travaux")
            for tt in (pneus, disques, vidange, net_int, net_ext):
                TaskInstance.objects.get_or_create(workorder=wo, task_type=tt)
        self.stdout.write(self.style.SUCCESS("Données de démo créées. Utilisateurs: alice/alice, bob/bob, mike/mike"))
