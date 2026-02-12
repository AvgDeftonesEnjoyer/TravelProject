from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view

from app.places.models import ProjectPlace
from app.places.serializers import ProjectPlaceSerializer, ProjectPlaceCreateSerializer
from app.places.validators import validate_place_limit, validate_unique_place
from app.places.services import ArtInstituteAPIService
from app.projects.models import Project
from app.projects.validators import update_project_completion_status


@extend_schema(
    summary="Search artworks in Art Institute API",
    description="Search for artworks in Art Institute of Chicago API to find external_id for places. This endpoint does not require a project - use it to discover artworks before adding them to any project.",
    tags=["Places"],
    parameters=[
        {
            "name": "query",
            "in": "query",
            "description": "Search query (title, artist, etc.)",
            "required": False,
            "schema": {"type": "string"}
        },
        {
            "name": "limit",
            "in": "query",
            "description": "Number of results (default: 10, max: 100)",
            "required": False,
            "schema": {"type": "integer", "default": 10, "maximum": 100}
        }
    ]
)
class SearchArtworksView(APIView):
    """View for searching artworks in Art Institute API"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Search artworks in Art Institute API"""
        query = request.query_params.get('query', '')
        limit = int(request.query_params.get('limit', 10))
        
        results = ArtInstituteAPIService.search_artworks(query=query, limit=limit)
        
        if results is None:
            return Response(
                {'error': 'Failed to search artworks'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        return Response(results, status=status.HTTP_200_OK)


@extend_schema_view(
    list=extend_schema(
        summary="List places in project",
        description="Get all places associated with a specific project.",
        tags=["Places"],
    ),
    create=extend_schema(
        summary="Add place to project",
        description="Add a new place to a project. The external_id must exist in Art Institute of Chicago API. Maximum 10 places per project. Each external_id can only be used once per project.",
        tags=["Places"],
    ),
    retrieve=extend_schema(
        summary="Get place details",
        description="Retrieve detailed information about a specific place in a project.",
        tags=["Places"],
    ),
    update=extend_schema(
        summary="Update place (full)",
        description="Perform a full update of a place. All fields must be provided.",
        tags=["Places"],
    ),
    partial_update=extend_schema(
        summary="Update place (partial)",
        description="Perform a partial update of a place. Commonly used to update notes or mark as visited.",
        tags=["Places"],
    ),
    destroy=extend_schema(
        summary="Delete place",
        description="Remove a place from a project. Project completion status will be automatically updated.",
        tags=["Places"],
    ),
)
class ProjectPlaceViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing places in projects
    
    list: Get list of places for a specific project
    create: Add place to project with API validation
    retrieve: Get place details
    update: Full update of place
    partial_update: Partial update (notes, visit status)
    destroy: Delete place
    """
    serializer_class = ProjectPlaceSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'pk'

    def get_queryset(self):
        """Get places for a specific project"""
        project_id = self.kwargs.get('project_pk')
        if project_id:
            return ProjectPlace.objects.filter(project_id=project_id)
        return ProjectPlace.objects.none()

    def get_serializer_context(self):
        """Add project to serializer context"""
        context = super().get_serializer_context()
        project_id = self.kwargs.get('project_pk')
        context['project'] = get_object_or_404(Project, pk=project_id)
        return context

    def create(self, request, *args, **kwargs):
        """Create place with validation"""
        project_id = self.kwargs.get('project_pk')
        project = get_object_or_404(Project, pk=project_id)
        
        # Check place limit
        try:
            validate_place_limit(project)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate through serializer
        serializer = ProjectPlaceCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        external_id = serializer.validated_data['external_id']
        
        # Check uniqueness
        try:
            validate_unique_place(project, external_id)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create place
        place = ProjectPlace.objects.create(
            project=project,
            external_id=external_id,
            notes=serializer.validated_data.get('notes', '')
        )
        
        # Update project completion status
        update_project_completion_status(project)
        
        response_serializer = ProjectPlaceSerializer(place)
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )

    def update(self, request, *args, **kwargs):
        """Update place"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        project = instance.project
        
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        # Update project completion status
        update_project_completion_status(project)
        
        return Response(serializer.data)

    def partial_update(self, request, *args, **kwargs):
        """Partial update of place"""
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """Delete place"""
        instance = self.get_object()
        project = instance.project
        
        self.perform_destroy(instance)
        
        # Update project completion status
        update_project_completion_status(project)
        
        return Response(status=status.HTTP_204_NO_CONTENT)
