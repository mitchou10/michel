from typing import Any, Dict

from fastapi import APIRouter, HTTPException

from services.matomo import MatomoService

router = APIRouter(prefix="/matomo", tags=["matomo"])
matomo_service = MatomoService()


@router.get("/stats")
async def get_stats(date: str = "today") -> Dict[str, Any]:
    """Récupère les statistiques Matomo"""
    try:
        return matomo_service.get_stats_data(date)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/enriched")
async def get_enriched_stats(date: str = "today") -> Dict[str, Any]:
    """Récupère les statistiques enrichies"""
    try:
        return matomo_service.get_enriched_stats_data(date)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sites")
async def get_sites() -> Dict[str, Any]:
    """Récupère la liste des sites"""
    try:
        return {"sites": matomo_service.get_sites_list()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
