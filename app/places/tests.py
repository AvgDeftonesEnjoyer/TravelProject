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


class ProjectPlaceViewSetTestCase(TestCase):
    """Tests for ProjectPlaceViewSet with JWT authentication"""
    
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
        
        self.project = Project.objects.create(
            name='Test Project',
            description='Test Description'
        )

    @patch('app.places.services.ArtInstituteAPIService.validate_place')
    def test_create_place(self, mock_validate):
        """Test creating a place"""
        mock_validate.return_value = True
        
        url = reverse('project-place-list', kwargs={'project_pk': self.project.pk})
        data = {
            'external_id': '123',
            'notes': 'Test notes'
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ProjectPlace.objects.count(), 1)
        
        place = ProjectPlace.objects.first()
        self.assertEqual(place.external_id, '123')
        self.assertEqual(place.notes, 'Test notes')
        self.assertFalse(place.is_visited)

    @patch('app.places.services.ArtInstituteAPIService.validate_place')
    def test_cannot_create_duplicate_place(self, mock_validate):
        """Test that duplicate place cannot be created"""
        mock_validate.return_value = True
        
        ProjectPlace.objects.create(
            project=self.project,
            external_id='123'
        )
        
        url = reverse('project-place-list', kwargs={'project_pk': self.project.pk})
        data = {'external_id': '123'}
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ProjectPlace.objects.count(), 1)

    @patch('app.places.services.ArtInstituteAPIService.validate_place')
    def test_cannot_exceed_place_limit(self, mock_validate):
        """Test that place limit cannot be exceeded"""
        mock_validate.return_value = True
        
        # Create 10 places
        for i in range(10):
            ProjectPlace.objects.create(
                project=self.project,
                external_id=str(i)
            )
        
        url = reverse('project-place-list', kwargs={'project_pk': self.project.pk})
        data = {'external_id': '11'}
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ProjectPlace.objects.count(), 10)

    @patch('app.places.services.ArtInstituteAPIService.validate_place')
    def test_update_place_notes(self, mock_validate):
        """Test updating place notes"""
        mock_validate.return_value = True
        
        place = ProjectPlace.objects.create(
            project=self.project,
            external_id='123',
            notes='Old notes'
        )
        
        url = reverse('project-place-detail', kwargs={
            'project_pk': self.project.pk,
            'pk': place.pk
        })
        data = {'notes': 'New notes'}
        
        response = self.client.patch(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        place.refresh_from_db()
        self.assertEqual(place.notes, 'New notes')

    @patch('app.places.services.ArtInstituteAPIService.validate_place')
    def test_mark_place_as_visited(self, mock_validate):
        """Test marking place as visited"""
        mock_validate.return_value = True
        
        place = ProjectPlace.objects.create(
            project=self.project,
            external_id='123',
            is_visited=False
        )
        
        url = reverse('project-place-detail', kwargs={
            'project_pk': self.project.pk,
            'pk': place.pk
        })
        data = {'is_visited': True}
        
        response = self.client.patch(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        place.refresh_from_db()
        self.assertTrue(place.is_visited)

    @patch('app.places.services.ArtInstituteAPIService.validate_place')
    def test_project_completion_when_all_places_visited(self, mock_validate):
        """Test automatic project completion when all places are visited"""
        mock_validate.return_value = True
        
        place1 = ProjectPlace.objects.create(
            project=self.project,
            external_id='123',
            is_visited=False
        )
        place2 = ProjectPlace.objects.create(
            project=self.project,
            external_id='456',
            is_visited=False
        )
        
        # Mark first place as visited
        url = reverse('project-place-detail', kwargs={
            'project_pk': self.project.pk,
            'pk': place1.pk
        })
        self.client.patch(url, {'is_visited': True}, format='json')
        
        self.project.refresh_from_db()
        self.assertFalse(self.project.is_completed)
        
        # Mark second place as visited
        url = reverse('project-place-detail', kwargs={
            'project_pk': self.project.pk,
            'pk': place2.pk
        })
        self.client.patch(url, {'is_visited': True}, format='json')
        
        self.project.refresh_from_db()
        self.assertTrue(self.project.is_completed)

    @patch('app.places.services.ArtInstituteAPIService.validate_place')
    def test_invalid_external_id(self, mock_validate):
        """Test validation of non-existent external_id"""
        mock_validate.return_value = False
        
        url = reverse('project-place-list', kwargs={'project_pk': self.project.pk})
        data = {'external_id': 'invalid'}
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ProjectPlace.objects.count(), 0)

    def test_requires_authentication(self):
        """Test that endpoints require authentication"""
        self.client.credentials()  # Remove token
        
        url = reverse('project-place-list', kwargs={'project_pk': self.project.pk})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
