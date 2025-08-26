from django.contrib.syndication.views import Feed
from django.urls import reverse
from django.utils.feedgenerator import Atom1Feed
from .models import TaskInstance

class WorkOrderFeed(Feed):
    title = "MecaFast  Flux des travaux"
    link = "/feeds/workorders/"
    description = "Mises à jour récentes des ordres de travail (tâches et états)."
    def items(self): return TaskInstance.objects.order_by("-finished_at", "-started_at", "-pk")[:20]
    def item_title(self, item): return f"{item.workorder}  {item.task_type.name} : {item.status} ({item.progress}%)"
    def item_description(self, item): return f"Véhicule: {item.workorder.vehicle}. Assigné à: {item.assigned_to or 'non assigné'}."
    def item_link(self, item): return reverse("workorder_detail", args=[item.workorder_id])
    def item_pubdate(self, item): return item.finished_at or item.started_at

class WorkOrderAtomFeed(WorkOrderFeed):
    feed_type = Atom1Feed
    subtitle = WorkOrderFeed.description
