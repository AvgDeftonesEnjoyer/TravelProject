from django.core.exceptions import ValidationError
from app.projects.models import Project


def validate_project_deletion(project: Project) -> None:
    """
    Check if project can be deleted.
    Project cannot be deleted if at least one place is marked as visited.
    
    Args:
        project: Project to check
        
    Raises:
        ValidationError: If project cannot be deleted
    """
    if project.places.filter(is_visited=True).exists():
        raise ValidationError(
            "Cannot delete project: at least one place is marked as visited"
        )


def update_project_completion_status(project: Project) -> None:
    """
    Update project completion status.
    Project is considered completed when all places are visited.
    
    Args:
        project: Project to update
    """
    places_count = project.places.count()
    visited_count = project.places.filter(is_visited=True).count()
    
    if places_count > 0 and visited_count == places_count:
        project.is_completed = True
    else:
        project.is_completed = False
    
    project.save(update_fields=['is_completed'])
