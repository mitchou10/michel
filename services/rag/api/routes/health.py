import datetime

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from services.database.schemas.api.health import Health, HealtStatus
from services.rag.api import __name__, __version__

health_router = APIRouter(tags=["Health"])
up_time = datetime.datetime.now().isoformat()


@health_router.get("/health", response_model=Health)
async def healthcheck():
    dependencies = []
    status = HealtStatus.HEALTHY.value
    status_code = 200
    global_health = Health(
        name=__name__,
        version=__version__,
        up_time=up_time,
        extras={},
        status=status,
        dependencies=dependencies,
    )

    return JSONResponse(content=global_health.model_dump(), status_code=status_code)
