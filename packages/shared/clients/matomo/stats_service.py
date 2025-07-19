import logging
from datetime import datetime
from typing import Any, Dict, List, Tuple

from .api_client import MatomoAPIClient
from .models import MatomoSiteInfo, MatomoStats

logger = logging.getLogger(__name__)


class MatomoStatsService:
    """Service métier pour les statistiques Matomo"""

    def __init__(self, api_client: MatomoAPIClient):
        self.api = api_client

    def get_stats(self, date: str = "today") -> MatomoStats:
        """Récupère les statistiques pour une date donnée"""
        period, date_param = self._parse_date_period(date)
        data = self.api.get_visits_summary(period, date_param)

        if isinstance(data, dict) and self._is_period_data(data):
            data = self._aggregate_stats(data)

        return MatomoStats.from_api_response(data)

    def get_enriched_stats(self, date: str = "today") -> Dict[str, Any]:
        """Récupère les statistiques enrichies"""
        stats = self.get_stats(date)

        return {
            "stats": stats,
            "top_pages": self.get_top_pages(date),
            "devices": self.get_device_types(date),
            "countries": self.get_top_countries(date),
        }

    def get_sites(self) -> List[MatomoSiteInfo]:
        """Récupère la liste des sites"""
        data = self.api.get_sites()
        if isinstance(data, list):
            return [MatomoSiteInfo.from_api_response(site) for site in data]
        return []

    def get_current_site_info(self) -> MatomoSiteInfo:
        """Récupère les informations du site courant"""
        sites = self.get_sites()
        for site in sites:
            if site.id == self.api.config.site_id:
                return site
        return MatomoSiteInfo(id="", name="Site inconnu", url="")

    def get_top_pages(
        self, date: str = "today", limit: int = 3
    ) -> List[Dict[str, Any]]:
        """Pages les plus visitées"""
        data = self.api.get_page_urls("day", date, limit)
        return data[:limit] if isinstance(data, list) else []

    def get_device_types(self, date: str = "today") -> Dict[str, int]:
        """Répartition des types d'appareils"""
        data = self.api.get_device_types("day", date)
        return (
            {d["label"]: d["nb_visits"] for d in data} if isinstance(data, list) else {}
        )

    def get_top_countries(
        self, date: str = "today", limit: int = 3
    ) -> List[Dict[str, Any]]:
        """Principaux pays visiteurs"""
        data = self.api.get_countries("day", date, limit)
        return data[:limit] if isinstance(data, list) else []

    def _parse_date_period(self, date: str) -> Tuple[str, str]:
        """Parse la date et détermine la période"""
        if date in ("today", "yesterday"):
            return "day", date
        elif date in ("week", "month"):
            return date, "today"
        elif self._is_valid_date(date):
            return "day", date
        else:
            logger.warning(f"Date non reconnue: {date}, utilisation de 'today'")
            return "day", "today"

    def _is_period_data(self, data: Dict) -> bool:
        """Vérifie si les données sont des données de période"""
        return all(isinstance(v, dict) for v in data.values())

    def _aggregate_stats(self, data: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Agrège les statistiques sur une période"""
        totals = {"nb_visits": 0, "nb_uniq_visitors": 0, "nb_actions": 0}
        bounce_rates = []
        avg_times = []

        for day_data in data.values():
            for key in totals:
                totals[key] += int(day_data.get(key, 0))

            if bounce_rate := day_data.get("bounce_rate"):
                try:
                    bounce_rates.append(float(str(bounce_rate).replace("%", "")))
                except ValueError:
                    pass

            if avg_time := day_data.get("avg_time_on_site"):
                avg_times.append(int(avg_time))

        totals["bounce_rate"] = (
            f"{round(sum(bounce_rates) / len(bounce_rates), 1)}%"
            if bounce_rates
            else "0%"
        )
        totals["avg_time_on_site"] = (
            int(sum(avg_times) / len(avg_times)) if avg_times else 0
        )

        return totals

    @staticmethod
    def _is_valid_date(date_str: str) -> bool:
        """Valide le format de date YYYY-MM-DD"""
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            return True
        except ValueError:
            return False
