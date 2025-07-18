from typing import Dict, Any, List
from clients.matomo import MatomoClient, MatomoConfig, MatomoStats, MatomoSiteInfo

class MatomoService:
    """Service d'orchestration pour Matomo - Interface métier"""
    
    def __init__(self, config: MatomoConfig = None):
        self.client = MatomoClient(config)
    
    def get_formatted_stats(self, date: str = "today", enriched: bool = False) -> str:
        """Récupère les stats formatées"""
        if enriched:
            return self.client.format_enriched_stats_message(date)
        return self.client.format_stats_message(date)
    
    def get_stats_data(self, date: str = "today") -> Dict[str, Any]:
        """Récupère les données brutes des statistiques"""
        stats = self.client.get_stats(date)
        site_info = self.client.stats_service.get_current_site_info()
        
        return {
            "stats": {
                "visits": stats.visits,
                "unique_visitors": stats.unique_visitors,
                "page_views": stats.page_views,
                "bounce_rate": stats.bounce_rate,
                "avg_time_on_site": stats.avg_time_on_site
            },
            "site": {
                "id": site_info.id,
                "name": site_info.name,
                "url": site_info.url
            },
            "date": date
        }
    
    def get_enriched_stats_data(self, date: str = "today") -> Dict[str, Any]:
        """Récupère les données enrichies"""
        enriched_data = self.client.get_enriched_stats(date)
        site_info = self.client.stats_service.get_current_site_info()
        
        return {
            **enriched_data,
            "site": {
                "id": site_info.id,
                "name": site_info.name,
                "url": site_info.url
            },
            "date": date
        }
    
    def get_sites_list(self) -> List[Dict[str, str]]:
        """Récupère la liste des sites"""
        sites = self.client.stats_service.get_sites()
        return [
            {"id": site.id, "name": site.name, "url": site.url}
            for site in sites
        ]