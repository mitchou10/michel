from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from rag.api.routes.health import health_router
from rag.api.routes.knowledge import knowledge_router
from rag.api.routes.documents import document_router
from rag.api.routes.metadatas import metatadata_router
from rag.api.routes.query import query_router

app = FastAPI()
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
app.include_router(metatadata_router, prefix="/v1")
app.include_router(query_router, prefix="/v1")
