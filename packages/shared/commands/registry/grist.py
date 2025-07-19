from __future__ import annotations

import asyncio
from typing import Any, Dict, Optional

from commands.base import BaseCommand

from shared.clients.grist.client import GristClient

# ───────────────────────────── /grist ───────────────────────────── #


class GristCommand(BaseCommand):
    """
    /grist
    /grist tables
    /grist records <table_id> [limit]
    """

    def __init__(self, grist_client: GristClient, separator: str = "/") -> None:
        super().__init__("grist", separator=separator)
        self.grist_client = grist_client

        # Texte d'intro pour le --help racine
        self.parser.description = """
        🗃️ **Commandes Grist disponibles:**
            - `/grist` - Affiche cette aide
            - `/grist tables` - Liste toutes les tables
            - `/grist records <table_id> [limit]` - Affiche les enregistrements d'une table 🚧  # noqa: E501

            **Exemples:** 🚧
            - `/grist records Tasks 5` - Affiche 5 enregistrements de la table Tasks"""  # noqa: E501

        sub = self.parser.add_subparsers(dest="action")

        # /grist tables
        sub.add_parser("tables", help="Liste toutes les tables")

        # /grist records <table_id> [limit]
        rec = sub.add_parser("records", help="Affiche les enregistrements d'une table")
        rec.add_argument("table_id")
        rec.add_argument("limit", type=int, nargs="?", default=None)

    # ---------------------------------------------------------------- #
    # Logique métier (simulée)                                         #
    # ---------------------------------------------------------------- #
    def handle(self, params: Dict[str, Any]) -> str:
        action: Optional[str] = params.get("action")

        if action is None:
            # Pas de sous-commande → on affiche l’aide principale
            return self.parser.format_help()

        if action == "tables":
            tables = asyncio.run(self.grist_client.get_tables())
            response_text = self.grist_client.format_tables_message(tables)
            return response_text

        if action == "records":
            table_id = params["table_id"]
            limit = params.get("limit")
            limit_val = int(limit) if limit else 10
            records = asyncio.run(self.grist_client.get_records(table_id, limit_val))
            response_text = self.grist_client.format_records_message(records, table_id)
            return response_text

        # Action inconnue (devrait être impossible si argparse est bien fait)
        return f"Action inconnue : {action!r}"


# ─────────────────────────── Démo rapide ────────────────────────── #

if __name__ == "__main__":
    import logging
    import os

    from src.clients.grist.client import GristClient

    logger = logging.getLogger(__name__)
    ALLOWED_CHANNELS = ["sacados"]
    grist_client: GristClient = GristClient(
        base_url=os.environ["GRIST_URL"],
        api_key=os.environ["GRIST_API_KEY"],
        doc_id=os.environ["GRIST_DOC_ID"],
    )
    cmd = GristCommand(grist_client=grist_client)  # supporte /grist...
    bang = GristCommand(
        grist_client=grist_client, separator="!"
    )  # ... ou !grist si tu veux

    for raw in [
        "/grist",
        "/grist --help",
        "/grist tables",
        "/grist records Notes 5",
        "!grist tables",
    ]:
        print(f"\n$ {raw}")
        dispatcher = cmd if raw.startswith("/") else bang
        print(dispatcher(raw))
