from django.db import models
from django.contrib.auth.models import User


class Sighting(models.Model):
    """A single logged detection result from an uploaded image."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sightings", null=True, blank=True)
    image = models.ImageField(upload_to="sightings/")
    scientific_name = models.CharField(max_length=200, blank=True)
    common_name = models.CharField(max_length=200, blank=True)
    confidence_score = models.FloatField(null=True, blank=True)
    conservation_status = models.CharField(max_length=50, blank=True)
    global_population = models.CharField(max_length=50, blank=True)
    is_high_priority = models.BooleanField(default=False)
    alert_message = models.CharField(max_length=300, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.common_name or 'Unknown'} ({self.conservation_status or 'n/a'})"
