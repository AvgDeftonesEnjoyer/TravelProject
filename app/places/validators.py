from django.core.exceptions import ValidationError
from app.projects.models import Project
from app.places.models import ProjectPlace


def validate_place_limit(project: Project) -> None:
    """
    Check place limit in project (maximum 10).
    
    Args:
        project: Project to check
        
    Raises:
        ValidationError: If place limit is reached
    """
    places_count = project.places.count()
    if places_count >= 10:
        raise ValidationError(
            "Project cannot contain more than 10 places"
        )


def validate_unique_place(project: Project, external_id: str, exclude_place=None) -> None:
    """
    Validate uniqueness of external_id within project.
    
    Args:
        project: Project
        external_id: Place ID from API
        exclude_place: Place to exclude from check (when updating)
        
    Raises:
        ValidationError: If place with such external_id already exists
    """
    query = ProjectPlace.objects.filter(project=project, external_id=external_id)
    
    if exclude_place:
        query = query.exclude(pk=exclude_place.pk)
    
    if query.exists():
        raise ValidationError(
            f"Place with external_id '{external_id}' already exists in this project"
        )
