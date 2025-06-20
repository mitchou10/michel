import logging
import os
from typing import Dict, List, Optional

import aiohttp

logger = logging.getLogger(__name__)


class GristClient:
    def __init__(self, base_url: str, api_key: str, doc_id: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.doc_id = doc_id
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    @classmethod
    def from_env(cls):
        base_url = os.getenv("GRIST_URL")
        api_key = os.getenv("GRIST_API_KEY")
        doc_id = os.getenv("GRIST_DOC_ID")

        if not all([base_url, api_key, doc_id]):
            raise ValueError("Variables d'environnement Grist manquantes")

        return cls(base_url, api_key, doc_id)

    async def get_tables(self, session: aiohttp.ClientSession) -> List[Dict]:
        url = f"{self.base_url}/api/docs/{self.doc_id}/tables"

        try:
            async with session.get(url, headers=self.headers) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get("tables", [])
                else:
                    logger.error(f"Erreur API Grist: {response.status}")
                    return []

        except Exception as e:
            logger.erro(f"Erreur lors de la récupération des tables: {e}")
            return []

    def format_tables_message(self, tables: List[Dict]) -> str:
        """Formate la liste des tables pour Mattermost"""
        if not tables:
            return "❌ Aucune table trouvée"

        message = "📋 **Tables disponibles:**\n"

        logger.info(tables)

        for table in tables:
            table_id = table.get("id", "Sans ID")
            fields = table.get("fields", {})
            table_ref = fields.get("tableRef", "Sans tableRef")
            message += f"• `{table_id}` — tableRef : {table_ref}\n"
        return message

    async def get_records(
        self, session: aiohttp.ClientSession, table_id: str, limit: Optional[int] = None
    ) -> List[Dict]:
        """Récupère les enregistrements d'une table"""
        url = f"{self.base_url}/api/docs/{self.doc_id}/tables/{table_id}/records"

        params = {"sort": "-id"}

        if limit:
            params["limit"] = limit

        try:
            async with session.get(
                url, headers=self.headers, params=params
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(data)
                    return data.get("records", [])
                else:
                    logger.error(f"Erreur API Grist: {response.status}")
                    return []

        except Exception as e:
            logger.error(f"Erreur lors de la récupération des enregistrements: {e}")
            return []

    def format_records_message(self, records: List[Dict], table_id: str) -> str:
        """Formate les enregistrements pour Mattermost sous forme de tableau Markdown"""
        if not records:
            return f"❌ Aucun enregistrement trouvé dans la table `{table_id}`"

        columns = [
            ("id", "ID"),
            ("reco_0_to_10", "NPS"),
            ("fonctionnalite_mirai_1_to_7", "Fonctionnalité"),
            ("facilite_utilisation_1_to_7", "Facilité"),
            ("experience", "Expérience"),
            ("communaute", "Communauté"),
            ("SCORE_UMUX", "UMUX"),
            ("categ_nps", "NPS Cat."),
            ("categ_umux", "UMUX Cat."),
            ("date_insert_", "Date"),
        ]

        header = "| " + " | ".join(col[1] for col in columns) + " |\n"
        separator = "|" + "|".join(["---"] * len(columns)) + "|\n"

        def clean(val):
            if isinstance(val, str):
                return val.replace("\n", " ").replace("\r", " ").strip()
            return val if val is not None else ""

        rows = ""
        for record in records[:10]:
            fields = record.get("fields", {})
            row = (
                "| "
                + " | ".join(
                    str(clean(record.get(col[0], fields.get(col[0], ""))))
                    for col in columns
                )
                + " |\n"
            )
            rows += row

        message = f"📊 **Enregistrements de la table `{table_id}`:**\n\n"
        message += header + separator + rows

        if len(records) > 10:
            message += f"\n... et {len(records) - 10} autres enregistrements\n"

        return message
