from rest_framework import serializers
from app.projects.models import Project
from app.places.models import ProjectPlace
from app.places.serializers import ProjectPlaceCreateSerializer
from app.places.services import ArtInstituteAPIService


class ProjectPlaceNestedSerializer(serializers.ModelSerializer):
    """Nested serializer for places when creating/retrieving project"""
    
    class Meta:
        model = ProjectPlace
        fields = ['id', 'external_id', 'notes', 'is_visited', 
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProjectSerializer(serializers.ModelSerializer):
    """Serializer for Project with support for creating with places"""
    places = ProjectPlaceNestedSerializer(many=True, read_only=True)
    places_data = serializers.ListField(
        child=ProjectPlaceCreateSerializer(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = Project
        fields = ['id', 'name', 'description', 'start_date', 'is_completed',
                  'places', 'places_data', 'created_at', 'updated_at']
        read_only_fields = ['id', 'is_completed', 'created_at', 'updated_at']

    def validate_places_data(self, value):
        """Validate array of places"""
        if value is None:
            return value
        
        if len(value) > 10:
            raise serializers.ValidationError(
                "A project can contain maximum 10 places"
            )
        
        # Check uniqueness of external_id in array
        external_ids = [place['external_id'] for place in value]
        if len(external_ids) != len(set(external_ids)):
            raise serializers.ValidationError(
                "Duplicate external_id found in places array"
            )
        
        return value

    def create(self, validated_data):
        """Create project with optional places"""
        places_data = validated_data.pop('places_data', [])
        
        project = Project.objects.create(**validated_data)
        
        # Create places if provided
        if places_data:
            for place_data in places_data:
                ProjectPlace.objects.create(
                    project=project,
                    external_id=place_data['external_id'],
                    notes=place_data.get('notes', '')
                )
        
        # Update completion status
        project.refresh_from_db()
        return project

    def update(self, instance, validated_data):
        """Update project (places are not updated through this serializer)"""
        places_data = validated_data.pop('places_data', None)
        
        # Update project fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        return instance
