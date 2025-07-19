import logging
from typing import Any, Dict

from commands.base import BaseCommand

from shared.clients.matomo import MatomoClient

logger = logging.getLogger(__name__)


class MatomoCommand(BaseCommand):
    def __init__(self, **kwargs) -> None:
        super().__init__("matomo", **kwargs)
        self.client = MatomoClient()
        self.parser.description = (
            "📊 Commande pour interroger l'API Matomo.\n\n"
            "Utilisation:\n"
            "  /matomo             - Lister les sites disponibles\n"
            "  /matomo <id_site>   - Afficher les stats du jour pour un site"
        )
        self.parser.add_argument(
            "site_id", nargs="?", default=None, help="L'ID du site Matomo à interroger."
        )

    def handle(self, p: Dict[str, Any]) -> str:
        logger.debug(f"MatomoCommand.handle invoked with params: {p}")
        """Exécute la logique de la commande."""
        site_id = p.get("site_id")

        if site_id:
            # Récupérer et formater les statistiques d'un site
            try:
                stats = self.client.get_visits_summary(site_id)
                logger.debug(f"Matomo stats raw data: {stats}")
                no_stats = f"😕 Aucune statistique trouvée pour le site `{site_id}` pour aujourd'hui."  # noqa: E501
                if not stats:
                    return no_stats

                response = f"### 📈 Statistiques du jour pour le site `{site_id}`\n"
                response += f"- **Visites :** {stats.get('nb_visits', 'N/A')}\n"
                response += f"- **Visiteurs uniques :** {stats.get('nb_uniq_visitors', 'N/A')}\n"  # noqa: E501
                response += f"- **Pages vues :** {stats.get('nb_pageviews', 'N/A')}\n"
                response += (
                    f"- **Taux de rebond :** {stats.get('bounce_rate', 'N/A')}\n"
                )
                response += f"- **Durée moyenne des visites :** {stats.get('avg_time_on_site_readable', 'N/A')}\n"  # noqa: E501
                return response
            except Exception as e:
                return f"❌ Erreur lors de la récupération des statistiques : {e}"
        else:
            # Lister tous les sites
            try:
                sites = self.client.get_sites()
                if not sites:
                    return "Aucun site n'est configuré dans Matomo."

                response = "###Sites Matomo disponibles\nUtilisez `/matomo <id>` pour voir les statistiques.\n\n"  # noqa: E501
                for site in sites:
                    response += f"- **{site['name']}** (ID: `{site['idsite']}`)\n"
                return response
            except Exception as e:
                return f"❌ Erreur lors de la récupération de la liste des sites : {e}"
