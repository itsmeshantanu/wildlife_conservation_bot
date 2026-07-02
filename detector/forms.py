from django import forms
from .models import Sighting


class ImageUploadForm(forms.ModelForm):
    class Meta:
        model = Sighting
        fields = ["image"]
        widgets = {
            "image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }
