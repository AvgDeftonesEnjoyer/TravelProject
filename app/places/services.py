import requests
from django.core.cache import cache
from typing import Optional, Dict
from django.conf import settings


class ArtInstituteAPIService:
    """
    Service for working with Art Institute of Chicago API
    """
    BASE_URL = "https://api.artic.edu/api/v1"
    TIMEOUT = 10
    CACHE_TIMEOUT = 3600  # 1 hour

    @classmethod
    def _get_cache_key(cls, external_id: str) -> str:
        """Generate cache key for external_id"""
        return f"art_institute_place_{external_id}"

    @classmethod
    def validate_place(cls, external_id: str) -> bool:
        """
        Validate place existence in Art Institute API
        
        Args:
            external_id: Place ID from API
            
        Returns:
            True if place exists, False otherwise
        """
        try:
            cache_key = cls._get_cache_key(external_id)
            cached_result = cache.get(cache_key)
            
            if cached_result is not None:
                return cached_result
            
            url = f"{cls.BASE_URL}/artworks/{external_id}"
            response = requests.get(url, timeout=cls.TIMEOUT)
            
            is_valid = response.status_code == 200
            cache.set(cache_key, is_valid, cls.CACHE_TIMEOUT)
            
            return is_valid
        except requests.RequestException:
            return False

    @classmethod
    def get_place_details(cls, external_id: str) -> Optional[Dict]:
        """
        Get place details from Art Institute API
        
        Args:
            external_id: Place ID from API
            
        Returns:
            Dictionary with place details or None if not found
        """
        try:
            cache_key = f"{cls._get_cache_key(external_id)}_details"
            cached_result = cache.get(cache_key)
            
            if cached_result is not None:
                return cached_result
            
            url = f"{cls.BASE_URL}/artworks/{external_id}"
            response = requests.get(url, timeout=cls.TIMEOUT)
            
            if response.status_code == 200:
                data = response.json()
                cache.set(cache_key, data, cls.CACHE_TIMEOUT)
                return data
            
            return None
        except requests.RequestException:
            return None

    @classmethod
    def search_artworks(cls, query: str = "", limit: int = 10) -> Optional[Dict]:
        """
        Search artworks in Art Institute API
        
        Args:
            query: Search query (title, artist, etc.)
            limit: Number of results to return (default: 10, max: 100)
            
        Returns:
            Dictionary with search results or None if error
        """
        try:
            cache_key = f"art_institute_search_{query}_{limit}"
            cached_result = cache.get(cache_key)
            
            if cached_result is not None:
                return cached_result
            
            url = f"{cls.BASE_URL}/artworks/search"
            params = {
                "q": query,
                "limit": min(limit, 100),
                "fields": "id,title,artist_display,date_display,image_id"
            }
            
            response = requests.get(url, params=params, timeout=cls.TIMEOUT)
            
            if response.status_code == 200:
                data = response.json()
                cache.set(cache_key, data, cls.CACHE_TIMEOUT // 2)  # Shorter cache for search
                return data
            
            return None
        except requests.RequestException:
            return None
