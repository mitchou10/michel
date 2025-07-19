from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional, List, Dict, Any
from datetime import datetime, date

from shared.clients.matomo.models import (
    MatomoSiteInfo,
)

from shared.clients.matomo.client import MatomoClient

import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/matomo", tags=["Matomo"])

@router.get("/sites", response_model=List[MatomoSiteInfo])
async def get_sites():
    """Websites list matomo endpoint."""
    try:
        matomo_client = MatomoClient()
        async with matomo_client:
            return await matomo_client.get_sites_list()
    except Exception as e:
        logger.error(f"Error fetching sites: {e}")
        raise HTTPException(status_code=500, detail="Error fetching sites Matomo")