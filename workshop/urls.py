from django.urls import path
from . import views
from .feeds import WorkOrderFeed, WorkOrderAtomFeed

urlpatterns = [
    path("", views.home, name="home"),
    path("client/", views.client_dashboard, name="client_dashboard"),
    path("client/vehicle/add/", views.add_vehicle, name="vehicle_add"),
    path("mechanic/", views.mechanic_board, name="mechanic_board"),
    path("wo/<int:pk>/", views.workorder_detail, name="workorder_detail"),
    path("task/<int:pk>/start/", views.start_task, name="start_task"),
    path("task/<int:pk>/finish/", views.finish_task, name="finish_task"),
    path("task/<int:pk>/progress/", views.update_task_progress, name="update_task_progress"),
    path("feeds/workorders/rss/", WorkOrderFeed(), name="workorder_feed_rss"),
    path("feeds/workorders/atom/", WorkOrderAtomFeed(), name="workorder_feed_atom"),
]
