import os
from mmpy_bot import Plugin, Message
from mmpy_bot import listen_to
from services.clients.grist.client import GristClient
import logging


logger = logging.getLogger(__name__)
ALLOWED_CHANNELS = ["sacados"]
grist_client: GristClient = GristClient(
    base_url=os.environ["GRIST_URL"],
    api_key=os.environ["GRIST_API_KEY"],
    doc_id=os.environ["GRIST_DOC_ID"],
)


class GristBotPlugin(Plugin):
    @listen_to(
        r"^/grist(?:\s+(tables|records)(?:\s+(\w+))?(?:\s+(\d+))?)?\s*$",
        allowed_channels=ALLOWED_CHANNELS,
    )
    async def handle_grist_command(
        self, message: Message, command=None, table_id=None, limit=None
    ):
        if command is None:
            # Cas: /grist
            help_text = """🗃️ **Commandes Grist disponibles:**

- `/grist` - Affiche cette aide
- `/grist tables` - Liste toutes les tables
- `/grist records <table_id> [limit]` - Affiche les enregistrements d'une table 🚧

**Exemples:** 🚧
- `/grist records Tasks 5` - Affiche 5 enregistrements de la table Tasks"""
            return self.driver.reply_to(message, help_text)

        elif command == "tables":
            # Cas: /grist tables
            try:
                tables = await grist_client.get_tables()
                response_text = grist_client.format_tables_message(tables)
                return self.driver.reply_to(message, response_text)
            except Exception as e:
                logger.error(f"Erreur lors de la récupération des tables: {e}")

                return self.driver.reply_to(
                    message, "❌ Erreur lors de la récupération des tables"
                )

        elif command == "records" and table_id:
            limit_val = int(limit) if limit else 10
            records = await grist_client.get_records(table_id, limit_val)
            response_text = grist_client.format_records_message(records, table_id)
            return self.driver.reply_to(message, response_text)

        else:
            return self.driver.reply_to(
                message, "❌ Commande Grist invalide ou incomplète."
            )
