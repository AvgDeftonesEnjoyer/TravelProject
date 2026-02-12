from django.db import models
from app.projects.models import Project

class ProjectPlace(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='places')
    external_id = models.CharField(max_length=255)
    notes = models.TextField(null=True, blank=True)
    is_visited = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.project.name} - {self.external_id}"
    
    class Meta:
        unique_together = ('project', 'external_id')
