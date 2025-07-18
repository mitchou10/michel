import requests
import logging
from typing import Dict, Any
from .models import MatomoConfig

logger = logging.getLogger(__name__)

class MatomoAPIClient:
    """Client API Matomo - Responsable uniquement des appels HTTP"""
    
    def __init__(self, config: MatomoConfig):
        self.config = config
    
    def call_api(self, method: str, **params) -> Dict[str, Any]:
        """Appel générique à l'API Matomo"""
        if not self.config.site_id:
            logger.error("Site ID Matomo manquant")
            return {}
        
        api_params = {
            "module": "API",
            "format": "json",
            "method": method,
            "idSite": self.config.site_id,
            **params
        }
        
        try:
            response = requests.get(f"{self.config.url}/index.php", params=api_params)
            response.raise_for_status()
            
            data = response.json()
            if isinstance(data, dict) and data.get("result") == "error":
                logger.error(f"Erreur API Matomo: {data.get('message')}")
                return {}
            
            return data
        except requests.RequestException as e:
            logger.error(f"Erreur API Matomo: {e}")
            return {}
    
    def get_sites(self) -> Dict[str, Any]:
        """Récupère tous les sites"""
        return self.call_api("SitesManager.getSitesWithAtLeastViewAccess")
    
    def get_visits_summary(self, period: str, date: str) -> Dict[str, Any]:
        """Récupère le résumé des visites"""
        return self.call_api("VisitsSummary.get", period=period, date=date)
    
    def get_page_urls(self, period: str, date: str, limit: int) -> Dict[str, Any]:
        """Récupère les URLs des pages"""
        return self.call_api("Actions.getPageUrls", period=period, date=date, filter_limit=limit)
    
    def get_device_types(self, period: str, date: str) -> Dict[str, Any]:
        """Récupère les types d'appareils"""
        return self.call_api("DevicesDetection.getType", period=period, date=date)
    
    def get_countries(self, period: str, date: str, limit: int) -> Dict[str, Any]:
        """Récupère les pays"""
        return self.call_api("UserCountry.getCountry", period=period, date=date, filter_limit=limit)