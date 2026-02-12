from django.contrib import admin
from app.places.models import ProjectPlace


@admin.register(ProjectPlace)
class ProjectPlaceAdmin(admin.ModelAdmin):
    """Admin interface for ProjectPlace model"""
    list_display = ['id', 'project', 'external_id', 'is_visited', 'created_at']
    list_filter = ['is_visited', 'created_at', 'project']
    search_fields = ['external_id', 'notes', 'project__name']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'created_at'
