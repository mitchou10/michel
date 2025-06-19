import io
import logging
import os
from datetime import datetime, timedelta

import aiohttp
import matplotlib.pyplot as plt
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class MatomoClient:
    def __init__(self, matomo_url: str = None, site_id: str = None):
        self.matomo_url = (matomo_url or os.getenv("MATOMO_SITE_URL", "")).rstrip("/")
        self.site_id = site_id or os.getenv("MATOMO_SITE_ID", "")

        if not self.matomo_url or not self.site_id:
            logger.error(
                "Configuration Matomo incomplète. Vérifiez MATOMO_SITE_URL et "
                "MATOMO_SITE_ID"
            )
            raise ValueError("Configuration Matomo manquante")

    @classmethod
    def from_env(cls):
        """
        Méthode de classe pour créer une instance depuis les variables d'environnement
        """
        return cls()

    def is_configured(self) -> bool:
        """Vérifie si le client Matomo est correctement configuré"""
        return bool(self.matomo_url and self.site_id)

    async def get_stats(
        self, session: aiohttp.ClientSession, date: str = "today"
    ) -> dict:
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

        try:
            api_url = f"{self.matomo_url}/index.php"
            params = {
                "module": "API",
                "method": "VisitsSummary.get",
                "idSite": self.site_id,
                "period": period,
                "date": date_param,
                "format": "json",
            }

            logger.info(
                f"Appel API Matomo: {api_url} avec period={period}, date={date_param}"
            )

            async with session.get(api_url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(data)
                    # Gestion des erreurs Matomo
                    if isinstance(data, dict) and data.get("result") == "error":
                        logger.error(f"Erreur API Matomo: {data.get('message')}")
                        return {}
                    logger.info(f"Données Matomo récupérées avec succès pour {date}")
                    return data
                else:
                    logger.error(f"Erreur API Matomo: {response.status}")
                    return {}

        except Exception as e:
            logger.error(f"Erreur lors de l'appel API Matomo: {e}")
            return {}

    async def get_sites(self, session: aiohttp.ClientSession) -> list:
        """Récupère la liste des sites Matomo accessibles"""
        if not self.matomo_url:
            logger.error("URL Matomo non configurée")
            return []
        try:
            api_url = f"{self.matomo_url}/index.php"
            params = {
                "module": "API",
                "method": "SitesManager.getSitesWithAtLeastViewAccess",
                "format": "json",
            }
            logger.info(f"Appel API Matomo pour la liste des sites: {api_url}")
            async with session.get(api_url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data
                else:
                    logger.error(f"Erreur API Matomo (sites): {response.status}")
                    return []
        except Exception as e:
            logger.error(f"Erreur lors de l'appel API Matomo (sites): {e}")
            return []

    async def get_current_site_info(self, session: aiohttp.ClientSession) -> dict:
        """Récupère les infos du site courant (nom, url)"""
        sites = await self.get_sites(session)
        for site in sites:
            if str(site.get("idsite")) == str(self.site_id):
                return site
        return {}

    async def get_top_pages(
        self, session: aiohttp.ClientSession, date: str = "today", limit: int = 3
    ) -> list:
        """Récupère les pages les plus visitées pour une journée"""
        api_url = f"{self.matomo_url}/index.php"
        params = {
            "module": "API",
            "method": "Actions.getPageUrls",
            "idSite": self.site_id,
            "period": "day",
            "date": date,
            "format": "json",
            "filter_limit": limit,
        }
        async with session.get(api_url, params=params) as response:
            if response.status == 200:
                data = await response.json()
                if isinstance(data, list):
                    return data[:limit]
            return []

    async def get_device_types(
        self, session: aiohttp.ClientSession, date: str = "today"
    ) -> dict:
        """Récupère la répartition des types d'appareils"""
        api_url = f"{self.matomo_url}/index.php"
        params = {
            "module": "API",
            "method": "DevicesDetection.getType",
            "idSite": self.site_id,
            "period": "day",
            "date": date,
            "format": "json",
        }
        async with session.get(api_url, params=params) as response:
            if response.status == 200:
                data = await response.json()
                return {d["label"]: d["nb_visits"] for d in data}
            return {}

    async def get_top_countries(
        self, session: aiohttp.ClientSession, date: str = "today", limit: int = 3
    ) -> list:
        """Récupère les principaux pays visiteurs pour une journée"""
        api_url = f"{self.matomo_url}/index.php"
        params = {
            "module": "API",
            "method": "UserCountry.getCountry",
            "idSite": self.site_id,
            "period": "day",
            "date": date,
            "format": "json",
            "filter_limit": limit,
        }
        async with session.get(api_url, params=params) as response:
            if response.status == 200:
                data = await response.json()
                if isinstance(data, list):
                    return data[:limit]
            return []

    def format_stats_message(
        self, data: dict, date: str, site_name: str = None, site_url: str = None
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

    async def format_stats_message_enriched(
        self, session, date: str, site_name: str = None, site_url: str = None
    ) -> str:
        """
        Formate les statistiques Matomo enrichies pour l'affichage en tableaux Markdown
        """
        data = await self.get_stats(session, date)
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
        top_pages = await self.get_top_pages(session, date)
        devices = await self.get_device_types(session, date)
        countries = await self.get_top_countries(session, date)

        # Tableau Markdown pour les pages populaires
        if top_pages:
            pages_md = "| Page | Vues |\n|------|------|\n"
            for p in top_pages:
                pages_md += f"| {p.get('label', '-')} | {p.get('nb_hits', 0)} |\n"
        else:
            pages_md = "Aucune"

        # Tableau Markdown pour les appareils (on filtre ceux à 0)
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

    def format_sites_message(self, sites: list) -> str:
        """Formate la liste des sites pour affichage"""
        if not sites:
            return "❌ Aucun site Matomo disponible."
        msg = "🌐 **Sites Matomo disponibles :**\n"
        for site in sites:
            msg += (
                f"- **{site.get('name')}** (id: `{site.get('idsite')}`) - ** "
                f"{site.get('main_url')}\n"
            )
        msg += "\nEnvoyez `/matomo <id>` pour voir les stats d’un site."
        return msg

    async def generate_visits_chart(self, session, period="week"):
        """Génère un graphique du nombre de visites sur la période"""
        api_url = f"{self.matomo_url}/index.php"
        params = {
            "module": "API",
            "method": "VisitsSummary.get",
            "idSite": self.site_id,
            "period": period,
            "date": "last12",  # ou 'last7' pour une semaine
            "format": "json",
        }
        async with session.get(api_url, params=params) as response:
            data = await response.json()
            dates = list(data.keys())
            visits = [data[d]["nb_visits"] for d in dates]

        plt.figure(figsize=(6, 3))
        plt.plot(dates, visits, marker="o")
        plt.title("Visites sur la période")
        plt.xlabel("Date")
        plt.ylabel("Visites")
        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format="png")
        plt.close()
        buf.seek(0)
        return buf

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

    def _aggregate_period_stats(self, data: dict) -> dict:
        """Agréger les stats sur une période (ex: week, month)"""
        if not data:
            return {}
        if isinstance(data, dict) and all(isinstance(v, dict) for v in data.values()):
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
        return data

    async def get_week_stats(self, session: aiohttp.ClientSession):
        """
        Récupère les statistiques Matomo pour une semaine et
        affiche la structure dans les logs
        """
        api_url = f"{self.matomo_url}/index.php"
        params = {
            "module": "API",
            "method": "VisitsSummary.get",
            "idSite": self.site_id,
            "period": "week",
            "date": "today",
            "format": "json",
        }
        logger.info(f"Appel API Matomo: {api_url} avec params={params}")
        async with session.get(api_url, params=params) as response:
            data = await response.json()
            logger.info(f"Structure des données Matomo (semaine): {data}")
            return data

    def _is_valid_date(self, date_str: str) -> bool:
        """Vérifie si la chaîne est une date au format YYYY-MM-DD"""
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            return True
        except Exception:
            return False

    def format_stats_period_table(self, data: dict, period: str) -> str:
        """
        Affiche les données brutes Matomo pour une période (week, month)
        sous forme de tableau Markdown.
        """
        if not data or not isinstance(data, dict):
            return "❌ Aucune donnée disponible pour cette période."

        # Cas 1 : dictionnaire de dictionnaires (plusieurs dates)
        if all(isinstance(v, dict) for v in data.values()):
            columns = list(next(iter(data.values())).keys())
            table = "| Date | " + " | ".join(columns) + " |\n"
            table += "|------" + "|".join(["------" for _ in columns]) + "|\n"
            for date_key, values in data.items():
                row = [str(values.get(col, "")) for col in columns]
                table += f"| {date_key} | " + " | ".join(row) + " |\n"
            return table

        # Cas 2 : dictionnaire plat (une seule période)
        columns = list(data.keys())
        table = "| " + " | ".join(columns) + " |\n"
        table += "|" + "|".join(["------" for _ in columns]) + "|\n"
        row = [str(data.get(col, "")) for col in columns]
        table += "| " + " | ".join(row) + " |\n"
        return table

    def format_period_stats_message(
        self, data: dict, period: str, site_name: str = None, site_url: str = None
    ) -> str:
        """
        Formate les statistiques Matomo pour une période (week, month)
        comme pour une journée.
        """
        if not data:
            return "❌ Aucune donnée disponible pour cette période."

        # Si data est un dict de jours, on agrège
        if isinstance(data, dict) and all(isinstance(v, dict) for v in data.values()):
            data = self._aggregate_period_stats(data)

        # Utilise le même affichage que pour une journée
        return self.format_stats_message(data, period, site_name, site_url)
