import httpx
import logging
import asyncio
from typing import Optional, Dict, Any, List, Union
from urllib.parse import urljoin, urlencode
from .models import MatomoSiteInfo, MatomoVisitData, MatomoGoalData, MatomoReportResponse

import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class MatomoClient:
    def __init__(self, base_url: str, site_id: int = 1):
        self.base_url = base_url.rstrip('/')
        self.site_id = site_id
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.aclose()
    
    def _build_url(self, params: Dict[str, Any]) -> str:
        """Construit l'URL de l'API Matomo avec les paramètres"""
        base_params = {
            'module': 'API',
            'format': 'json',
        }
        base_params.update(params)
        
        query_string = urlencode(base_params)
        return f"{self.base_url}/index.php?{query_string}"
    
    async def _make_request(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Effectue une requête vers l'API Matomo"""
        url = self._build_url(params)
        
        try:
            response = await self.session.get(url)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Erreur HTTP lors de la requête Matomo: {e}")
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la requête Matomo: {e}")
            raise
    
    # Méthodes pour les sites
    async def get_sites_list(self) -> List[MatomoSiteInfo]:
        """Récupère la liste des sites"""
        params = {
            'method': 'SitesManager.getSitesWithAtLeastViewAccess'
        }
        data = await self._make_request(params)
        return [MatomoSiteInfo(**site) for site in data]
    
    async def get_site_info(self, site_id: Optional[int] = None) -> MatomoSiteInfo:
        """Récupère les informations d'un site"""
        site_id = site_id or self.site_id
        params = {
            'method': 'SitesManager.getSiteFromId',
            'idSite': site_id
        }
        data = await self._make_request(params)
        return MatomoSiteInfo(**data[0])
    
    # Méthodes pour les statistiques de visite
    async def get_visits_summary(self, 
        period: str = 'day', 
        date: str = 'today',
        site_id: Optional[int] = None) -> MatomoVisitData:
        """Récupère le résumé des visites"""
        site_id = site_id or self.site_id
        params = {
            'method': 'VisitsSummary.get',
            'idSite': site_id,
            'period': period,
            'date': date
        }
        data = await self._make_request(params)
        return MatomoVisitData(**data)
    
    async def get_unique_visitors(self,
                                period: str = 'day',
                                date: str = 'today',
                                site_id: Optional[int] = None) -> int:
        """Récupère le nombre de visiteurs uniques"""
        site_id = site_id or self.site_id
        params = {
            'method': 'VisitsSummary.getUniqueVisitors',
            'idSite': site_id,
            'period': period,
            'date': date
        }
        data = await self._make_request(params)
        return data['value']
    
    # Méthodes pour les pages
    async def get_pages_report(self,
                             period: str = 'day',
                             date: str = 'today',
                             site_id: Optional[int] = None) -> MatomoReportResponse:
        """Récupère le rapport des pages"""
        site_id = site_id or self.site_id
        params = {
            'method': 'Actions.getPageUrls',
            'idSite': site_id,
            'period': period,
            'date': date
        }
        data = await self._make_request(params)
        return MatomoReportResponse(data=data)
    
    # Méthodes pour les objectifs/goals
    async def get_goals(self, site_id: Optional[int] = None) -> List[MatomoGoalData]:
        """Récupère la liste des objectifs"""
        site_id = site_id or self.site_id
        params = {
            'method': 'Goals.getGoals',
            'idSite': site_id
        }
        data = await self._make_request(params)
        return [MatomoGoalData(**goal) for goal in data]
    
    async def get_goals_overview(self,
                               period: str = 'day',
                               date: str = 'today',
                               site_id: Optional[int] = None) -> Dict[str, Any]:
        """Récupère un aperçu des conversions d'objectifs"""
        site_id = site_id or self.site_id
        params = {
            'method': 'Goals.get',
            'idSite': site_id,
            'period': period,
            'date': date,
            'idGoal': 0  # 0 pour tous les objectifs
        }
        return await self._make_request(params)
    
    # Méthodes pour les données en temps réel
    async def get_live_visitors(self,
                              last_minutes: int = 30,
                              site_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Récupère les visiteurs en temps réel"""
        site_id = site_id or self.site_id
        params = {
            'method': 'Live.getLastVisitsDetails',
            'idSite': site_id,
            'period': 'range',
            'date': f'last{last_minutes}',
            'filter_limit': 100
        }
        return await self._make_request(params)
    
    # Méthodes avancées
    async def get_custom_report(self, 
                              method: str,
                              additional_params: Optional[Dict[str, Any]] = None,
                              site_id: Optional[int] = None) -> Dict[str, Any]:
        """Méthode générique pour récupérer des rapports personnalisés"""
        site_id = site_id or self.site_id
        params = {
            'method': method,
            'idSite': site_id
        }
        if additional_params:
            params.update(additional_params)
        
        return await self._make_request(params)