from dataclasses import dataclass
from typing import Dict, Any, List
import os
from services.bots.mattermost.config import MATOMO_SITE_URL, MATOMO_SITE_ID

@dataclass
class MatomoConfig:
    """Configuration pour le client Matomo"""
    url: str
    site_id: str
    
    @classmethod
    def from_env(cls) -> 'MatomoConfig':
        url = (os.getenv('MATOMO_SITE_URL') or MATOMO_SITE_URL or "").rstrip("/")
        site_id = os.getenv('MATOMO_SITE_ID') or MATOMO_SITE_ID or ""
        
        if not url:
            raise ValueError("Configuration Matomo manquante: MATOMO_SITE_URL requis")
        
        return cls(url=url, site_id=site_id)

@dataclass
class MatomoStats:
    """Modèle pour les statistiques Matomo"""
    visits: int = 0
    unique_visitors: int = 0
    page_views: int = 0
    bounce_rate: str = "0%"
    avg_time_on_site: int = 0
    
    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> 'MatomoStats':
        return cls(
            visits=data.get("nb_visits", 0),
            unique_visitors=data.get("nb_uniq_visitors", 0),
            page_views=data.get("nb_actions", 0),
            bounce_rate=data.get("bounce_rate", "0%"),
            avg_time_on_site=data.get("avg_time_on_site", 0)
        )

@dataclass
class MatomoSiteInfo:
    """Informations sur un site Matomo"""
    id: str
    name: str
    url: str
    
    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> 'MatomoSiteInfo':
        return cls(
            id=str(data.get("idsite", "")),
            name=data.get("name", ""),
            url=data.get("main_url", "")
        )