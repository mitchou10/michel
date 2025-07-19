from fastapi import APIRouter

from api.general.routes.matomo import router as matomo_router

api_router = APIRouter()

api_router.include_router(matomo_router)


@api_router.get("/health")
async def health_check():
    """Health check endpoint to verify the API is running."""
    return {
        "status": "healthy",
        "service": "Backend API",
        "version": "1.0.0",
    }


@api_router.get("/")
async def root():
    """Endpoint to return root information API."""
    return {
        "message": "API Backend",
        "endpoints": {
            "health": "/api/health",
            "matomo": "/api/matomo/",
            "docs": "/docs",
            "redoc": "/redoc",
        },
    }
