from datetime import datetime, timedelta
from typing import Dict, Any, List
from .models import MatomoStats, MatomoSiteInfo

class MatomoFormatter:
    """Service de formatage des données Matomo"""
    
    @staticmethod
    def format_basic_stats(stats: MatomoStats, date: str, site_info: MatomoSiteInfo) -> str:
        """Formatage basique des statistiques"""
        date_display = MatomoFormatter._format_date_display(date)
        avg_time = MatomoFormatter._format_duration(stats.avg_time_on_site)
        
        return f"""📊 **Statistiques Matomo - {date_display}**

🏷️ **Site :** {site_info.name}
🔗 **URL :** {site_info.url}

🔹 **Visites :** {stats.visits:,}
👥 **Visiteurs uniques :** {stats.unique_visitors:,}
📄 **Pages vues :** {stats.page_views:,}
⏱️ **Temps moyen :** {avg_time}
📈 **Taux de rebond :** {stats.bounce_rate}"""
    
    @staticmethod
    def format_enriched_stats(enriched_data: Dict[str, Any], date: str, site_info: MatomoSiteInfo) -> str:
        """Formatage enrichi avec tableaux"""
        stats = enriched_data["stats"]
        basic_stats = MatomoFormatter.format_basic_stats(stats, date, site_info)
        
        # Tableaux
        pages_table = MatomoFormatter._create_pages_table(enriched_data["top_pages"])
        devices_table = MatomoFormatter._create_devices_table(enriched_data["devices"])
        countries_table = MatomoFormatter._create_countries_table(enriched_data["countries"])
        
        return f"""{basic_stats}

**Pages populaires**

{pages_table}

**Appareils**

{devices_table}

**Pays principaux**

{countries_table}"""
    
    @staticmethod
    def format_sites_list(sites: List[MatomoSiteInfo]) -> str:
        """Formate la liste des sites"""
        if not sites:
            return "❌ Aucun site Matomo disponible."
        
        msg = "🌐 **Sites Matomo disponibles :**\n"
        for site in sites:
            msg += f"- **{site.name}** (id: `{site.id}`) - {site.url}\n"
        msg += "\nEnvoyez `/matomo <id>` pour voir les stats d'un site."
        return msg
    
    @staticmethod
    def _create_pages_table(pages: List[Dict[str, Any]]) -> str:
        """Crée le tableau des pages"""
        if not pages:
            return "Aucune donnée"
        
        table = "| Page | Vues |\n|------|------|\n"
        for page in pages:
            table += f"| {page.get('label', '-')} | {page.get('nb_hits', 0)} |\n"
        return table
    
    @staticmethod
    def _create_devices_table(devices: Dict[str, int]) -> str:
        """Crée le tableau des appareils"""
        filtered = {k: v for k, v in devices.items() if v > 0}
        if not filtered:
            return "Aucune donnée"
        
        table = "| Appareil | Visites |\n|----------|----------|\n"
        for device, visits in filtered.items():
            table += f"| {device} | {visits} |\n"
        return table
    
    @staticmethod
    def _create_countries_table(countries: List[Dict[str, Any]]) -> str:
        """Crée le tableau des pays"""
        if not countries:
            return "Aucune donnée"
        
        table = "| Pays | Visites |\n|------|----------|\n"
        for country in countries:
            table += f"| {country.get('label', '-')} | {country.get('nb_visits', 0)} |\n"
        return table
    
    @staticmethod
    def _format_date_display(date: str) -> str:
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
            except ValueError:
                return date
    
    @staticmethod
    def _format_duration(seconds: int) -> str:
        """Convertit les secondes en format lisible"""
        if seconds == 0:
            return "0 seconde"
        
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        parts = []
        if hours > 0:
            parts.append(f"{hours}h")
        if minutes > 0:
            parts.append(f"{minutes}min")
        if seconds > 0 or not parts:
            parts.append(f"{seconds}s")
        
        return " ".join(parts)