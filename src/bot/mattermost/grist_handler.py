import logging
from typing import Optional
import aiohttp

from ..grist.client import GristClient

logger = logging.getLogger(__name__)

class GristHandler:
  def __init__(self, grist_client: Optional[GristClient] = None):
    self.grist_client = grist_client

  async def handle_help(self, bot, channel_id: str):
    if not self.grist_client:
      # await bot.send_message(channel_id, "❌ Service Grist non configuré.")
      logger.error(f"{channel_id} ❌ Service Grist non configuré.")
      return
    
    help_text = """🗃️ **Commandes Grist disponibles:**

- `/grist` - Affiche cette aide
- `/grist tables` - Liste toutes les tables
- `/grist records <table_id> [limit]` - Affiche les enregistrements d'une table
- `/grist add <table_id> <field1>=<value1> <field2>=<value2>...` - Ajoute un enregistrement
- `/grist update <table_id> <record_id> <field1>=<value1>...` - Met à jour un enregistrement
- `/grist delete <table_id> <record_id>` - Supprime un enregistrement

**Exemples:**
- `/grist records Tasks 5` - Affiche 5 enregistrements de la table Tasks
- `/grist add Tasks title="Ma tâche" status="En cours"` - Ajoute une tâche
- `/grist update Tasks 123 status="Terminé"` - Met à jour la tâche 123"""

    await bot.send_message(channel_id, help_text)
    logger.info(f"{channel_id} {help_text}")

  async def handle_tables(self, bot, channel_id: str):
    """Get et show Grist tables"""
    if not self.grist_client:
      logger.error(f"{channel_id} ❌ Service Grist non configuré.")
      return
    
    try:
      tables = await self.grist_client.get_tables(bot.session)
      response_text = self.grist_client.format_tables_message(tables)
      await bot.send_message(channel_id, response_text)
    except Exception as e:
      logger.error(f"Erreur lors de la récupération des tables: {e}")
      await bot.send_message(channel_id, "❌ Erreur lors de la récupération des tables")