from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from services.rag.api import __description__, __version__
from services.rag.api import __name__ as name
from services.rag.api.routes.documents import document_router
from services.rag.api.routes.health import health_router
from services.rag.api.routes.knowledge import knowledge_router

app = FastAPI(
    title=name,
    description=__description__,
    version=__version__,
)
Instrumentator().instrument(app).expose(app)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/v1")
app.include_router(knowledge_router, prefix="/v1")
app.include_router(document_router, prefix="/v1")
