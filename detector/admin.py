from django.contrib import admin
from .models import Sighting


@admin.register(Sighting)
class SightingAdmin(admin.ModelAdmin):
    list_display = (
        "common_name",
        "scientific_name",
        "conservation_status",
        "is_high_priority",
        "confidence_score",
        "created_at",
    )
    list_filter = ("conservation_status", "is_high_priority")
    search_fields = ("common_name", "scientific_name")
