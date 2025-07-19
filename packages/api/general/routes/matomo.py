import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from shared.clients.matomo import MatomoClient

from ..config import MATOMO_SITE_URL

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/matomo", tags=["Matomo"])

@router.get("/sites")
async def get_sites():
    """Websites list matomo endpoint."""
    try:
        matomo_client = MatomoClient(
            base_url=MATOMO_SITE_URL,
        )
        async with matomo_client:
            return await matomo_client.get_sites_list()
    except Exception as e:
        logger.error(f"Error fetching sites: {e}")
        raise HTTPException(status_code=500, detail="Error fetching sites Matomo")

@router.get("/site/{site_id}")
async def get_site_info(site_id: int):
    """Récupère les informations d'un site spécifique."""
    try:
        matomo_client = MatomoClient(
            base_url=MATOMO_SITE_URL,
        )
        async with matomo_client:
            return await matomo_client.get_site_info(site_id)
    except Exception as e:
        logger.error(f"Error fetching site info for site {site_id}: {e}")
        raise HTTPException(status_code=500, detail="Error fetching site info Matomo")

@router.get("/visits/summary")
async def get_visits_summary(
    period: str = Query(default="day", description="Période: day, week, month, year"),
    date: str = Query(
        default="today", description="Date: today, yesterday, 2024-01-01"
    ),
    site_id: Optional[int] = Query(default=None, description="ID du site")
):
    """Récupère le résumé des visites."""
    try:
        matomo_client = MatomoClient(
            base_url=MATOMO_SITE_URL,
            site_id=site_id
        )
        async with matomo_client:
            return await matomo_client.get_visits_summary(period, date, site_id)
    except Exception as e:
        logger.error(f"Error fetching visits summary: {e}")
        raise HTTPException(status_code=500, detail="Error fetching visits summary")

@router.get("/visits/unique")
async def get_unique_visitors(
    period: str = Query(default="day", description="Période: day, week, month, year"),
    date: str = Query(
        default="today", description="Date: today, yesterday, 2024-01-01"
    ),
    site_id: Optional[int] = Query(default=None, description="ID du site")
):
    """Récupère le nombre de visiteurs uniques."""
    try:
        matomo_client = MatomoClient(
            base_url=MATOMO_SITE_URL,
            site_id=site_id
        )
        async with matomo_client:
            unique_visitors = await matomo_client.get_unique_visitors(
                period, date, site_id
            )
            return {"unique_visitors": unique_visitors, "period": period, "date": date}
    except Exception as e:
        logger.error(f"Error fetching unique visitors: {e}")
        raise HTTPException(status_code=500, detail="Error fetching unique visitors")

@router.get("/pages/report")
async def get_pages_report(
    period: str = Query(default="day", description="Période: day, week, month, year"),
    date: str = Query(
        default="today",
        description="Date: today, yesterday, 2024-01-01"
    ),
    site_id: Optional[int] = Query(default=None, description="ID du site")
):
    """Récupère le rapport des pages les plus visitées."""
    try:
        matomo_client = MatomoClient(
            base_url=MATOMO_SITE_URL,
            site_id=site_id
        )
        async with matomo_client:
            return await matomo_client.get_pages_report(period, date, site_id)
    except Exception as e:
        logger.error(f"Error fetching pages report: {e}")
        raise HTTPException(status_code=500, detail="Error fetching pages report")

@router.get("/goals")
async def get_goals(
    site_id: Optional[int] = Query(default=None, description="ID du site")
):
    """Récupère la liste des objectifs configurés."""
    try:
        matomo_client = MatomoClient(
            base_url=MATOMO_SITE_URL,
            site_id=site_id
        )
        async with matomo_client:
            return await matomo_client.get_goals(site_id)
    except Exception as e:
        logger.error(f"Error fetching goals: {e}")
        raise HTTPException(status_code=500, detail="Error fetching goals")

@router.get("/goals/overview")
async def get_goals_overview(
    period: str = Query(default="day", description="Période: day, week, month, year"),
    date: str = Query(
        default="today",
        description="Date: today, yesterday, 2024-01-01"
    ),
    site_id: Optional[int] = Query(default=None, description="ID du site")
):
    """Récupère l'aperçu des conversions d'objectifs."""
    try:
        matomo_client = MatomoClient(
            base_url=MATOMO_SITE_URL,
            site_id=site_id
        )
        async with matomo_client:
            return await matomo_client.get_goals_overview(period, date, site_id)
    except Exception as e:
        logger.error(f"Error fetching goals overview: {e}")
        raise HTTPException(status_code=500, detail="Error fetching goals overview")

@router.get("/live/visitors")
async def get_live_visitors(
    last_minutes: int = Query(default=30, description="Nombre de minutes à analyser"),
    site_id: Optional[int] = Query(default=None, description="ID du site")
):
    """Récupère les visiteurs en temps réel."""
    try:
        matomo_client = MatomoClient(
            base_url=MATOMO_SITE_URL,
            site_id=site_id
        )
        async with matomo_client:
            visitors = await matomo_client.get_live_visitors(last_minutes, site_id)
            return {
                "visitors": visitors,
                "count": len(visitors),
                "last_minutes": last_minutes
            }
    except Exception as e:
        logger.error(f"Error fetching live visitors: {e}")
        raise HTTPException(status_code=500, detail="Error fetching live visitors")

@router.get("/custom-report")
async def get_custom_report(
    method: str = Query(..., description="Méthode API Matomo (ex: VisitsSummary.get)"),
    site_id: Optional[int] = Query(default=None, description="ID du site"),
    period: Optional[str] = Query(default=None, description="Période optionnelle"),
    date: Optional[str] = Query(default=None, description="Date optionnelle")
):
    """Endpoint générique pour récupérer des rapports personnalisés."""
    try:
        additional_params = {}
        if period:
            additional_params["period"] = period
        if date:
            additional_params["date"] = date

        matomo_client = MatomoClient(
            base_url=MATOMO_SITE_URL,
            site_id=site_id
        )
        async with matomo_client:
            return await matomo_client.get_custom_report(
                method,
                additional_params,
                site_id
            )
    except Exception as e:
        logger.error(f"Error fetching custom report: {e}")
        raise HTTPException(status_code=500, detail="Error fetching custom report")

@router.get("/dashboard")
async def get_dashboard(
    period: str = Query(
        default="day",
        description="Période: day, week, month, year"
    ),
    date: str = Query(
        default="today",
        description="Date: today, yesterday, 2024-01-01"
    ),
    site_id: Optional[int] = Query(default=None, description="ID du site")
):
    """Récupère un tableau de bord avec les principales métriques."""
    try:
        matomo_client = MatomoClient(
            base_url=MATOMO_SITE_URL,
            site_id=site_id
        )
        async with matomo_client:
            # Récupération parallèle des principales métriques
            visits_summary = await matomo_client.get_visits_summary(
                period,
                date,
                site_id
            )
            unique_visitors = await matomo_client.get_unique_visitors(
                period,
                date,
                site_id
            )
            pages_report = await matomo_client.get_pages_report(
                period,
                date,
                site_id
            )

            return {
                "period": period,
                "date": date,
                "site_id": site_id,
                "visits_summary": visits_summary,
                "unique_visitors": unique_visitors,
                "top_pages": pages_report.data[:5] if pages_report.data else []
            }
    except Exception as e:
        logger.error(f"Error fetching dashboard data: {e}")
        raise HTTPException(status_code=500, detail="Error fetching dashboard data")
