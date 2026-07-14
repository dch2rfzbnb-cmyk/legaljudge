import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.evaluate import router as evaluate_router
from api.result import router as result_router
from api.history import router as history_router
from api.chat import router as chat_router
from config import get_settings
from db.postgres import init_pool, close_pool
from db.clickhouse import init_clickhouse
from services.embedder import Embedder
from services.cache import Cache

settings = get_settings()
logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting LegalJudge...")
    await init_pool()
    await init_clickhouse()
    await Cache.connect()
    Embedder.get_instance()  # warm up model
    yield
    logger.info("Shutting down...")
    await close_pool()
    await Cache.disconnect()


app = FastAPI(
    title="LegalJudge",
    description="LLM-as-a-judge для юридических документов и диалогов агентов",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(evaluate_router, prefix="/evaluate", tags=["evaluate"])
app.include_router(result_router, prefix="/result", tags=["result"])
app.include_router(history_router, prefix="/history", tags=["history"])
app.include_router(chat_router, prefix="/chat", tags=["chat"])


@app.get("/health")
async def health():
    return {"status": "ok"}
