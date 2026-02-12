from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from app.projects.models import Project
from app.places.models import ProjectPlace
from unittest.mock import patch

User = get_user_model()


class ProjectViewSetTestCase(TestCase):
    """Tests for ProjectViewSet with JWT authentication"""
    
    def setUp(self):
        """Set up test client and user with JWT token"""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        # Get JWT token
        refresh = RefreshToken.for_user(self.user)
        self.token = str(refresh.access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        
        self.project_data = {
            'name': 'Test Project',
            'description': 'Test Description',
            'start_date': '2024-01-01'
        }

    @patch('app.places.services.ArtInstituteAPIService.validate_place')
    def test_create_project_with_places(self, mock_validate):
        """Test creating project with places"""
        mock_validate.return_value = True
        
        data = {
            **self.project_data,
            'places_data': [
                {'external_id': '123', 'notes': 'Note 1'},
                {'external_id': '456', 'notes': 'Note 2'}
            ]
        }
        
        url = reverse('project-list')
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Project.objects.count(), 1)
        self.assertEqual(ProjectPlace.objects.count(), 2)
        
        project = Project.objects.first()
        self.assertEqual(project.name, 'Test Project')
        self.assertFalse(project.is_completed)

    @patch('app.places.services.ArtInstituteAPIService.validate_place')
    def test_create_project_without_places(self, mock_validate):
        """Test creating project without places"""
        url = reverse('project-list')
        response = self.client.post(url, self.project_data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Project.objects.count(), 1)
        self.assertEqual(ProjectPlace.objects.count(), 0)

    def test_list_projects(self):
        """Test getting list of projects"""
        Project.objects.create(**self.project_data)
        
        url = reverse('project-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_retrieve_project(self):
        """Test getting a single project"""
        project = Project.objects.create(**self.project_data)
        
        url = reverse('project-detail', kwargs={'pk': project.pk})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Test Project')

    def test_update_project(self):
        """Test updating project"""
        project = Project.objects.create(**self.project_data)
        
        url = reverse('project-detail', kwargs={'pk': project.pk})
        data = {'name': 'Updated Project'}
        response = self.client.patch(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        project.refresh_from_db()
        self.assertEqual(project.name, 'Updated Project')

    @patch('app.places.services.ArtInstituteAPIService.validate_place')
    def test_delete_project_without_visited_places(self, mock_validate):
        """Test deleting project without visited places"""
        mock_validate.return_value = True
        
        project = Project.objects.create(**self.project_data)
        ProjectPlace.objects.create(
            project=project,
            external_id='123',
            is_visited=False
        )
        
        url = reverse('project-detail', kwargs={'pk': project.pk})
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Project.objects.count(), 0)

    @patch('app.places.services.ArtInstituteAPIService.validate_place')
    def test_cannot_delete_project_with_visited_places(self, mock_validate):
        """Test that project cannot be deleted with visited places"""
        mock_validate.return_value = True
        
        project = Project.objects.create(**self.project_data)
        ProjectPlace.objects.create(
            project=project,
            external_id='123',
            is_visited=True
        )
        
        url = reverse('project-detail', kwargs={'pk': project.pk})
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Project.objects.count(), 1)

    def test_requires_authentication(self):
        """Test that endpoints require authentication"""
        self.client.credentials()  # Remove token
        
        url = reverse('project-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
