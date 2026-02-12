from rest_framework import serializers
from app.places.models import ProjectPlace
from app.places.services import ArtInstituteAPIService
from app.projects.models import Project


class ProjectPlaceSerializer(serializers.ModelSerializer):
    """Serializer for ProjectPlace with validation through Art Institute API"""
    
    class Meta:
        model = ProjectPlace
        fields = ['id', 'project', 'external_id', 'notes', 'is_visited', 
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'project', 'created_at', 'updated_at']

    def validate_external_id(self, value):
        """Validate external_id through Art Institute API"""
        if not ArtInstituteAPIService.validate_place(value):
            raise serializers.ValidationError(
                f"Place with external_id '{value}' does not exist in Art Institute API"
            )
        return value

    def validate(self, attrs):
        """Validate uniqueness of external_id within project"""
        project = attrs.get('project')
        if not project and self.instance:
            project = self.instance.project
        
        external_id = attrs.get('external_id')
        if not external_id and self.instance:
            external_id = self.instance.external_id
        
        if project and external_id:
            # Check for duplicate
            existing_place = ProjectPlace.objects.filter(
                project=project,
                external_id=external_id
            )
            
            if self.instance:
                existing_place = existing_place.exclude(pk=self.instance.pk)
            
            if existing_place.exists():
                raise serializers.ValidationError({
                    'external_id': f'Place with external_id "{external_id}" already exists in this project'
                })
        
        return attrs


class ProjectPlaceCreateSerializer(serializers.Serializer):
    """Serializer for creating a place with external_id"""
    external_id = serializers.CharField(max_length=255)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_external_id(self, value):
        """Validate external_id through Art Institute API"""
        if not ArtInstituteAPIService.validate_place(value):
            raise serializers.ValidationError(
                f"Place with external_id '{value}' does not exist in Art Institute API"
            )
        return value
