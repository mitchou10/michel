import logging
from typing import Dict, List, Optional, Any
import aiohttp
import os

logger = logging.getLogger(__name__)

class GristClient:
  def __init__(self, base_url: str, api_key: str, doc_id: str):
    self.base_url = base_url.rstrip("/")
    self.api_key = api_key
    self.doc_id = doc_id
    self.headers = {
      "Authorization": f"Bearer {api_key}",
      "Content-Type": "application/json"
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
      table_id = table.get('id', 'Sans ID')
      fields = table.get('fields', {})
      table_ref = fields.get('tableRef', 'Sans tableRef')
      message += f"• `{table_id}` — tableRef : {table_ref}\n"
    return message