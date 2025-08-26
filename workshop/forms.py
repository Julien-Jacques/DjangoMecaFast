from django import forms
from .models import Vehicle, TaskType

class VehicleWithTasksForm(forms.ModelForm):
    tasks = forms.ModelMultipleChoiceField(
        label="Tâches initiales",
        queryset=TaskType.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        help_text="Coche les tâches à créer sur un nouvel ordre de travail."
    )
    description = forms.CharField(
        label="Description de l'ordre de travail",
        widget=forms.Textarea(attrs={"rows":3}),
        required=False,
    )

    class Meta:
        model = Vehicle
        fields = ["make", "model", "plate", "tasks", "description"]
        widgets = {
            "make": forms.TextInput(attrs={"required": True}),
            "model": forms.TextInput(attrs={"required": True}),
            "plate": forms.TextInput(attrs={"required": True}),
        }