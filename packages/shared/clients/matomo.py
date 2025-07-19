import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List

import requests
from services.bots.mattermost.config import MATOMO_SITE_ID, MATOMO_SITE_URL

logger = logging.getLogger(__name__)


class MatomoClient:
    """
    Client pour interagir avec l'API Matomo.
    """

    def __init__(self, matomo_url: str = None, site_id: str = None):
        self.matomo_url = (matomo_url or MATOMO_SITE_URL or "").rstrip("/")
        self.site_id = site_id or MATOMO_SITE_ID or ""

        if not self.matomo_url:
            logger.error("Configuration Matomo incomplète. Vérifiez MATOMO_SITE_URL")
            raise ValueError("Configuration Matomo manquante")

    @classmethod
    def from_env(cls):
        """Méthode de classe pour créer une instance depuis les variables d'environnement"""  # noqa: E501
        return cls()

    def is_configured(self) -> bool:
        """Vérifie si le client Matomo est correctement configuré"""
        return bool(self.matomo_url and self.site_id)

    def _make_request(
        self, method: str, params: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Fonction utilitaire pour faire des requêtes à l'API Matomo."""
        if not self.is_configured():
            logger.error("Client Matomo non configuré")
            return {}

        if params is None:
            params = {}

        # Paramètres standards pour chaque requête
        default_params = {
            "module": "API",
            "format": "json",
            "method": method,
        }

        all_params = {**default_params, **params}

        try:
            api_url = f"{self.matomo_url}/index.php"
            logger.info(f"Appel API Matomo: {api_url} avec méthode {method}")

            response = requests.get(api_url, params=all_params)
            response.raise_for_status()

            data = response.json()

            # Gestion des erreurs Matomo
            if isinstance(data, dict) and data.get("result") == "error":
                logger.error(f"Erreur API Matomo: {data.get('message')}")
                return {}

            logger.info(f"Données Matomo récupérées avec succès pour {method}")
            return data

        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur de communication avec l'API Matomo : {e}")
            return {}
        except Exception as e:
            logger.error(f"Erreur lors de l'appel API Matomo: {e}")
            return {}

    def get_sites(self) -> List[Dict[str, Any]]:
        """Récupère la liste de tous les sites gérés par Matomo."""
        data = self._make_request(method="SitesManager.getSitesWithAtLeastViewAccess")
        return data if isinstance(data, list) else []

    def get_stats(self, date: str = "today") -> Dict[str, Any]:
        """Récupère les statistiques Matomo pour une date ou une période donnée"""
        if not self.is_configured():
            logger.error("Client Matomo non configuré")
            return {}

        # Détection de la période
        if date in ("today", "yesterday") or self._is_valid_date(date):
            period = "day"
            date_param = date
        elif date in ("week", "month"):
            period = date
            date_param = "today"
        else:
            logger.error(f"Période/date non reconnue : {date}")
            return {}

        params = {
            "idSite": self.site_id,
            "period": period,
            "date": date_param,
        }

        data = self._make_request(method="VisitsSummary.get", params=params)

        # Si data est un dict de jours pour une période, on agrège
        if isinstance(data, dict) and all(isinstance(v, dict) for v in data.values()):
            data = self._aggregate_period_stats(data)

        return data

    def get_visits_summary(self, site_id: str = None) -> Dict[str, Any]:
        """Récupère les statistiques du jour pour un site donné."""
        site_id = site_id or self.site_id
        params = {
            "idSite": site_id,
            "period": "day",
            "date": "today",
        }
        return self._make_request(method="VisitsSummary.get", params=params)

    def get_current_site_info(self) -> Dict[str, Any]:
        """Récupère les infos du site courant (nom, url)"""
        sites = self.get_sites()
        for site in sites:
            if str(site.get("idsite")) == str(self.site_id):
                return site
        return {}

    def get_top_pages(
        self, date: str = "today", limit: int = 3
    ) -> List[Dict[str, Any]]:
        """Récupère les pages les plus visitées pour une journée"""
        params = {
            "idSite": self.site_id,
            "period": "day",
            "date": date,
            "filter_limit": limit,
        }
        data = self._make_request(method="Actions.getPageUrls", params=params)
        if isinstance(data, list):
            return data[:limit]
        return []

    def get_device_types(self, date: str = "today") -> Dict[str, int]:
        """Récupère la répartition des types d'appareils"""
        params = {
            "idSite": self.site_id,
            "period": "day",
            "date": date,
        }
        data = self._make_request(method="DevicesDetection.getType", params=params)
        if isinstance(data, list):
            return {d["label"]: d["nb_visits"] for d in data}
        return {}

    def get_top_countries(
        self, date: str = "today", limit: int = 3
    ) -> List[Dict[str, Any]]:
        """Récupère les principaux pays visiteurs pour une journée"""
        params = {
            "idSite": self.site_id,
            "period": "day",
            "date": date,
            "filter_limit": limit,
        }
        data = self._make_request(method="UserCountry.getCountry", params=params)
        if isinstance(data, list):
            return data[:limit]
        return []

    def format_stats_message(
        self,
        data: Dict[str, Any],
        date: str,
        site_name: str = None,
        site_url: str = None,
    ) -> str:
        """Formate les statistiques Matomo pour l'affichage"""
        if not data:
            return "❌ Aucune donnée disponible pour cette date"

        try:
            date_display = self._format_date_display(date)

            visits = data.get("nb_visits", 0)
            unique_visitors = data.get("nb_uniq_visitors", 0)
            page_views = data.get("nb_actions", 0)
            bounce_rate = data.get("bounce_rate", "0%")
            avg_time = data.get("avg_time_on_site", 0)
            avg_time_formatted = self._format_duration(avg_time)

            # Utilise les infos du site si fournies, sinon fallback
            site_name = site_name or "Nom inconnu"
            site_url = site_url or self.matomo_url

            message = f"""📊 **Statistiques Matomo - {date_display}**

🏷️ **Site :** {site_name}
🔗 **URL :** {site_url}

🔹 **Visites :** {visits:,}
👥 **Visiteurs uniques :** {unique_visitors:,}
📄 **Pages vues :** {page_views:,}
⏱️ **Temps moyen :** {avg_time_formatted}
📈 **Taux de rebond :** {bounce_rate}
"""
            return message
        except Exception as e:
            logger.error(f"Erreur lors du formatage des données Matomo: {e}")
            return "❌ Erreur lors du formatage des données"

    def format_stats_message_enriched(
        self, date: str, site_name: str = None, site_url: str = None
    ) -> str:
        """Formate les statistiques Matomo enrichies pour l'affichage en tableaux Markdown"""  # noqa: E501
        data = self.get_stats(date)
        if not data:
            return "❌ Aucune donnée disponible pour cette date"

        date_display = self._format_date_display(date)
        visits = data.get("nb_visits", 0)
        unique_visitors = data.get("nb_uniq_visitors", 0)
        page_views = data.get("nb_actions", 0)
        bounce_rate = data.get("bounce_rate", "0%")
        avg_time = data.get("avg_time_on_site", 0)
        avg_time_formatted = self._format_duration(avg_time)
        site_name = site_name or "Nom inconnu"
        site_url = site_url or self.matomo_url

        # Récupère les données enrichies
        top_pages = self.get_top_pages(date)
        devices = self.get_device_types(date)
        countries = self.get_top_countries(date)

        # Tableau Markdown pour les pages populaires
        if top_pages:
            pages_md = "| Page | Vues |\n|------|------|\n"
            for p in top_pages:
                pages_md += f"| {p.get('label', '-')} | {p.get('nb_hits', 0)} |\n"
        else:
            pages_md = "Aucune"

        # Tableau Markdown pour les appareils
        if devices:
            filtered_devices = {k: v for k, v in devices.items() if v != 0}
            if filtered_devices:
                devices_md = "| Appareil | Visites |\n|----------|---------|\n"
                for k, v in filtered_devices.items():
                    devices_md += f"| {k} | {v} |\n"
            else:
                devices_md = "Aucune donnée"
        else:
            devices_md = "Aucune donnée"

        # Tableau Markdown pour les pays
        if countries:
            countries_md = "| Pays | Visites |\n|------|---------|\n"
            for c in countries:
                countries_md += f"| {c.get('label', '-')} | {c.get('nb_visits', 0)} |\n"
        else:
            countries_md = "Aucune donnée"

        message = (
            f"📊 **Statistiques Matomo - {date_display}**\n"
            f"🏷️ **Site :** {site_name}\n"
            f"🔗 **URL :** {site_url}\n\n"
            f"**Général**\n\n"
            f"- 🔹 **Visites :** {visits:,}\n"
            f"- 👥 **Visiteurs uniques :** {unique_visitors:,}\n"
            f"- 📄 **Pages vues :** {page_views:,}\n"
            f"- ⏱️ **Temps moyen :** {avg_time_formatted}\n"
            f"- 📈 **Taux de rebond :** {bounce_rate}\n\n"
            f"**Pages populaires**\n\n"
            f"{pages_md}\n"
            f"\n**Appareils**\n\n"
            f"{devices_md}\n"
            f"\n**Pays principaux**\n\n"
            f"{countries_md}\n"
        )
        return message

    def format_sites_message(self, sites: List[Dict[str, Any]]) -> str:
        """Formate la liste des sites pour affichage"""
        if not sites:
            return "❌ Aucun site Matomo disponible."
        msg = "🌐 **Sites Matomo disponibles :**\n"
        for site in sites:
            msg += f"- **{site.get('name')}** (id: `{site.get('idsite')}`) - {site.get('main_url')}\n"  # noqa: E501
        msg += "\nEnvoyez `/matomo <id>` pour voir les stats d'un site."
        return msg

    @staticmethod
    def get_help_message() -> str:
        """Retourne le message d'aide pour les commandes Matomo"""
        return """📊 **Commandes Matomo disponibles :**
- `/matomo stats` ou `/matomo today` - Statistiques d'aujourd'hui
- `/matomo yesterday` - Statistiques d'hier
- `/matomo date:YYYY-MM-DD` - Statistiques d'une date spécifique
- `/matomo help` - Afficher cette aide

**Exemples :**
- `/matomo stats`
- `/matomo date:2024-12-15`"""

    def _format_date_display(self, date: str) -> str:
        """Formate la date pour l'affichage"""
        if date == "today":
            return f"Aujourd'hui ({datetime.now().strftime('%d/%m/%Y')})"
        elif date == "yesterday":
            yesterday = datetime.now() - timedelta(days=1)
            return f"Hier ({yesterday.strftime('%d/%m/%Y')})"
        else:
            try:
                date_obj = datetime.strptime(date, "%Y-%m-%d")
                return date_obj.strftime("%d/%m/%Y")
            except Exception:
                return date

    def _format_duration(self, seconds: int) -> str:
        """Convertit les secondes en format lisible"""
        if seconds == 0:
            return "0 seconde"

        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        seconds = seconds % 60

        parts = []
        if hours > 0:
            parts.append(f"{hours}h")
        if minutes > 0:
            parts.append(f"{minutes}min")
        if seconds > 0 or not parts:
            parts.append(f"{seconds}s")

        return " ".join(parts)

    def _aggregate_period_stats(
        self, data: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Agréger les stats sur une période (ex: week, month)"""
        if not data:
            return {}

        agg = {
            "nb_visits": 0,
            "nb_uniq_visitors": 0,
            "nb_actions": 0,
            "bounce_rate": [],
            "avg_time_on_site": [],
        }

        for day in data.values():
            agg["nb_visits"] += int(day.get("nb_visits", 0))
            agg["nb_uniq_visitors"] += int(day.get("nb_uniq_visitors", 0))
            agg["nb_actions"] += int(day.get("nb_actions", 0))
            if "bounce_rate" in day:
                try:
                    agg["bounce_rate"].append(
                        float(str(day["bounce_rate"]).replace("%", ""))
                    )
                except Exception:
                    pass
            if "avg_time_on_site" in day:
                agg["avg_time_on_site"].append(int(day["avg_time_on_site"]))

        # Moyenne pour bounce_rate et avg_time_on_site
        agg["bounce_rate"] = (
            f"{round(sum(agg['bounce_rate']) / len(agg['bounce_rate']), 1)}%"
            if agg["bounce_rate"]
            else "0%"
        )
        agg["avg_time_on_site"] = (
            int(sum(agg["avg_time_on_site"]) / len(agg["avg_time_on_site"]))
            if agg["avg_time_on_site"]
            else 0
        )

        return agg

    def _is_valid_date(self, date_str: str) -> bool:
        """Vérifie si la chaîne est une date au format YYYY-MM-DD"""
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            return True
        except Exception:
            return False
