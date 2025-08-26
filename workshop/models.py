from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError

class Vehicle(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="vehicles")
    make = models.CharField(max_length=100)
    model = models.CharField(max_length=100)
    plate = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return f"{self.make} {self.model} ({self.plate})"

    @property
    def progress(self) -> float:
        """Moyenne pondérée des tâches de tous les WOs du véhicule."""
        total = 0
        count = 0
        for wo in self.workorders.all():
            tasks = list(wo.tasks.all())
            if not tasks:
                continue
            total += sum(t.progress for t in tasks)
            count += len(tasks)
        return round(total / count, 1) if count else 0.0


class TaskType(models.Model):
    name = models.CharField(max_length=100, unique=True)
    duration_minutes = models.PositiveIntegerField(default=30)
    prerequisites = models.ManyToManyField("self", symmetrical=False, blank=True, related_name="dependents")
    must_be_last = models.BooleanField(default=False, help_text="Ex: lavage extérieur")

    def __str__(self):
        return self.name


class WorkOrder(models.Model):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="workorders")
    created_at = models.DateTimeField(default=timezone.now)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"WO#{self.pk} - {self.vehicle}"

    @property
    def progress(self) -> float:
        tasks = list(self.tasks.all())
        if not tasks:
            return 0.0
        return round(sum(t.progress for t in tasks) / len(tasks), 1)

    @property
    def is_complete(self) -> bool:
        return not self.tasks.exclude(status=TaskInstance.Status.DONE).exists()


class TaskInstance(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "En attente"
        RUNNING = "RUNNING", "En cours"
        DONE = "DONE", "Terminée"

    workorder = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name="tasks")
    task_type = models.ForeignKey(TaskType, on_delete=models.PROTECT)
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_tasks")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    progress = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("workorder", "task_type")
        ordering = ["pk"]

    def __str__(self):
        return f"{self.task_type.name} on {self.workorder}"

    # ---------- Helpers ----------
    def can_start(self) -> bool:
        """
        Peut démarrer si:
        - Tous les prérequis qui SONT PRÉSENTS dans cet OT sont DONE
        - Si must_be_last=True: toutes les autres tâches de l''OT sont DONE
        - Règle métier: "Changement disques" uniquement si "Changement pneus" est EN COURS
        """
        # prérequis présents dans l'OT
        prereqs = list(self.task_type.prerequisites.all())
        if prereqs:
            present_ids = set(self.workorder.tasks.values_list("task_type_id", flat=True))
            done_ids = set(self.workorder.tasks.filter(status=self.Status.DONE).values_list("task_type_id", flat=True))
            for p in prereqs:
                # On ne bloque QUE si le prérequis existe dans l'OT ET n'est pas encore DONE
                if p.id in present_ids and p.id not in done_ids:
                    return False

        # 'must_be_last' => toutes les autres tâches doivent être terminées
        if self.task_type.must_be_last:
            if self.workorder.tasks.exclude(pk=self.pk).exclude(status=self.Status.DONE).exists():
                return False

        # "disques pendant pneus" : disques démarre uniquement si pneus est EN COURS
        if self.task_type.name == "Changement disques":
            pneus = self.workorder.tasks.select_related("task_type").filter(task_type__name="Changement pneus").first()
            if not pneus or pneus.status != self.Status.RUNNING:
                return False

        return True

    @property
    def blocked_reasons(self):
        """
        Raison(s) lisible(s) du blocage pour l'UI.
        - N'affiche un prérequis manquant que s'il est PRÉSENT dans l'OT.
        - "must_be_last" => bloque sur "toutes les autres tâches" si non finies.
        - "disques pendant pneus" => pneus doit être EN COURS.
        """
        reasons = []

        # prérequis présents mais pas encore DONE
        prereqs = list(self.task_type.prerequisites.all())
        if prereqs:
            present_ids = set(self.workorder.tasks.values_list("task_type_id", flat=True))
            done_ids = set(self.workorder.tasks.filter(status=self.Status.DONE).values_list("task_type_id", flat=True))
            missing = [p.name for p in prereqs if (p.id in present_ids and p.id not in done_ids)]
            if missing:
                reasons.append(", ".join(missing))

        # doit être la dernière
        if self.task_type.must_be_last:
            if self.workorder.tasks.exclude(pk=self.pk).exclude(status=self.Status.DONE).exists():
                reasons.append("toutes les autres tâches")

        # disques pendant pneus
        if self.task_type.name == "Changement disques":
            pneus = self.workorder.tasks.select_related("task_type").filter(task_type__name="Changement pneus").first()
            if not pneus or pneus.status != self.Status.RUNNING:
                reasons.append("Changement pneus (doit être EN COURS)")

        return reasons

    # ---------- Transitions ----------
    def clean(self):
        # 'lavage dernier' au moment de la complétion
        if self.task_type.must_be_last and self.status == self.Status.DONE:
            if self.workorder.tasks.exclude(pk=self.pk).exclude(status=self.Status.DONE).exists():
                raise ValidationError("Cette tâche doit être effectuée en dernier.")

        # pneus ne peuvent pas être terminés avant disques
        if self.status == self.Status.DONE and self.task_type.name == "Changement pneus":
            disques = self.workorder.tasks.select_related("task_type").filter(task_type__name="Changement disques").first()
            if disques and disques.status != self.Status.DONE:
                raise ValidationError("Les pneus ne peuvent pas être terminés tant que les disques ne sont pas terminés.")

    def start(self, user=None):
        if not self.can_start():
            raise ValidationError("Les prérequis ne sont pas remplis.")
        self.status = self.Status.RUNNING
        if user:
            self.assigned_to = user
        if not self.started_at:
            self.started_at = timezone.now()
        if self.progress == 0:
            self.progress = 1
        self.full_clean()
        self.save()

    def finish(self):
        self.update_progress(100)

    def update_progress(self, value: int):
        intended = max(0, min(100, int(value)))
        if intended == 100 and self.task_type.name == "Changement pneus":
            disques = self.workorder.tasks.select_related("task_type").filter(task_type__name="Changement disques").first()
            if disques and disques.status != self.Status.DONE:
                raise ValidationError("Impossible de terminer 'Changement pneus' avant 'Changement disques'.")
        self.progress = intended
        if self.progress == 100:
            self.status = self.Status.DONE
            if not self.finished_at:
                self.finished_at = timezone.now()
        elif self.progress > 0 and self.status == self.Status.PENDING:
            if not self.can_start():
                raise ValidationError("Les prérequis ne sont pas remplis pour démarrer cette tâche.")
            self.status = self.Status.RUNNING
            if not self.started_at:
                self.started_at = timezone.now()
        self.full_clean()
        self.save()

