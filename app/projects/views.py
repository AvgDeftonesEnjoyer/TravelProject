from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from drf_spectacular.utils import extend_schema, extend_schema_view

from app.projects.models import Project
from app.projects.serializers import ProjectSerializer
from app.projects.auth_serializers import UserRegistrationSerializer
from app.projects.validators import validate_project_deletion, update_project_completion_status


@extend_schema_view(
    list=extend_schema(
        summary="List all projects",
        description="Get a paginated list of travel projects. Supports filtering by completion status and start date, searching by name/description, and sorting.",
        tags=["Projects"],
    ),
    create=extend_schema(
        summary="Create a new project",
        description="Create a new travel project. You can create a project without places and add them later, or optionally include places_data array to add places immediately. Maximum 10 places per project.",
        tags=["Projects"],
    ),
    retrieve=extend_schema(
        summary="Get project details",
        description="Retrieve detailed information about a specific project, including all associated places.",
        tags=["Projects"],
    ),
    update=extend_schema(
        summary="Update project (full)",
        description="Perform a full update of a project. All fields must be provided.",
        tags=["Projects"],
    ),
    partial_update=extend_schema(
        summary="Update project (partial)",
        description="Perform a partial update of a project. Only provided fields will be updated.",
        tags=["Projects"],
    ),
    destroy=extend_schema(
        summary="Delete project",
        description="Delete a project. **Note:** Project cannot be deleted if any place is marked as visited.",
        tags=["Projects"],
    ),
)
class ProjectViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing travel projects
    
    list: Get list of projects with pagination and filtering
    create: Create new project (can include array of places)
    retrieve: Get project details
    update: Full update of project
    partial_update: Partial update of project
    destroy: Delete project (not allowed if any places are visited)
    """
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]

    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_completed', 'start_date']
    search_fields = ['name', 'description']
    ordering_fields = ['created_at', 'updated_at', 'start_date']
    ordering = ['-created_at']

    def destroy(self, request, *args, **kwargs):
        """Delete project with check for visited places"""
        project = self.get_object()
        
        try:
            validate_project_deletion(project)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return super().destroy(request, *args, **kwargs)


from rest_framework.views import APIView


@extend_schema(
    summary="Register new user",
    description="Create a new user account. After registration, use /api/token/ to obtain JWT tokens.",
    tags=["Authentication"],
    request=UserRegistrationSerializer,
    responses={201: UserRegistrationSerializer}
)
class UserRegistrationView(APIView):
    """View for user registration"""
    permission_classes = [AllowAny]

    def post(self, request):
        """Register a new user"""
        serializer = UserRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        return Response(
            {
                'message': 'User created successfully',
                'username': user.username,
                'email': user.email
            },
            status=status.HTTP_201_CREATED
        )
