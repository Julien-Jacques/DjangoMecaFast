from django.contrib import admin
from .models import Vehicle, TaskType, WorkOrder, TaskInstance
@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("owner", "make", "model", "plate")
    search_fields = ("owner__username", "plate", "make", "model")
@admin.register(TaskType)
class TaskTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "duration_minutes", "must_be_last")
    filter_horizontal = ("prerequisites",)
class TaskInstanceInline(admin.TabularInline):
    model = TaskInstance
    extra = 0
@admin.register(WorkOrder)
class WorkOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "vehicle", "created_at", "progress", "is_complete")
    inlines = [TaskInstanceInline]
