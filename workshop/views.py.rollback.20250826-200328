from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.http import require_POST
from django.utils import timezone

from .models import Vehicle, WorkOrder, TaskInstance, TaskType
from .forms import VehicleWithTasksForm  # déjà présent chez toi

@login_required
def home(request):
    if request.user.groups.filter(name="Mechanics").exists():
        return redirect("mechanic_board")
    return redirect("client_dashboard")

@login_required
def client_dashboard(request):
    vehicles = Vehicle.objects.filter(owner=request.user).prefetch_related("workorders__tasks__task_type")
    return render(request, "client_dashboard.html", {"vehicles": vehicles})

@login_required
def workorder_detail(request, pk):
    wo = get_object_or_404(WorkOrder.objects.prefetch_related("tasks__task_type", "vehicle__owner"), pk=pk)
    if wo.vehicle.owner != request.user and not request.user.is_staff and not request.user.groups.filter(name="Mechanics").exists():
        return HttpResponseForbidden("Accès refusé")
    return render(request, "workorder_detail.html", {"wo": wo, "now": timezone.now()})

@login_required
def mechanic_board(request):
    # Accès strict: staff OU membre du groupe "Mechanics"
    if not (request.user.is_staff or request.user.groups.filter(name="Mechanics").exists()):
        return HttpResponseForbidden("Accès réservé aux mécaniciens.")
    tasks = TaskInstance.objects.select_related("workorder__vehicle", "task_type").order_by("workorder__vehicle__plate","pk")
    return render(request, "mechanic_board.html", {"tasks": tasks})

@login_required
def add_vehicle(request):
    if request.method == "POST":
        form = VehicleWithTasksForm(request.POST)
        if form.is_valid():
            v = form.save(commit=False)
            v.owner = request.user
            v.save()
            selected_tasks = form.cleaned_data.get("tasks")
            desc = form.cleaned_data.get("description") or "Créé depuis l'ajout véhicule"
            if selected_tasks and selected_tasks.exists():
                wo = WorkOrder.objects.create(vehicle=v, description=desc)
                for tt in selected_tasks:
                    TaskInstance.objects.get_or_create(workorder=wo, task_type=tt)
            return redirect("client_dashboard")
    else:
        form = VehicleWithTasksForm()
    return render(request, "vehicle_form.html", {"form": form})

@login_required
@require_POST
def start_task(request, pk):
    task = get_object_or_404(TaskInstance.objects.select_related("workorder__vehicle", "task_type"), pk=pk)
    if not request.user.groups.filter(name="Mechanics").exists() and not request.user.is_staff:
        return HttpResponseForbidden()
    try:
        task.start(user=request.user)
        return HttpResponse(status=204, headers={"HX-Refresh": "true"})
    except Exception as e:
        return HttpResponse(str(e), status=400)

@login_required
@require_POST
def finish_task(request, pk):
    task = get_object_or_404(TaskInstance.objects.select_related("workorder__vehicle", "task_type"), pk=pk)
    if not request.user.groups.filter(name="Mechanics").exists() and not request.user.is_staff:
        return HttpResponseForbidden()
    try:
        task.finish()
        return HttpResponse(status=204, headers={"HX-Refresh": "true"})
    except Exception as e:
        return HttpResponse(str(e), status=400)

@login_required
@require_POST
def update_task_progress(request, pk):
    task = get_object_or_404(TaskInstance.objects.select_related("workorder__vehicle", "task_type"), pk=pk)
    if not request.user.groups.filter(name="Mechanics").exists() and not request.user.is_staff:
        return HttpResponseForbidden()
    try:
        value = int(request.POST.get("progress", 0))
        task.update_progress(value)
        return HttpResponse(status=204, headers={"HX-Refresh": "true"})
    except Exception as e:
        return HttpResponse(str(e), status=400)



