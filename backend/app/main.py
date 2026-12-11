"""API de Michi Jurídica.

    cd backend
    uvicorn app.main:app --reload

POST /api/chat    → ChatResponse   (422 entrada inválida · 429 demasiadas preguntas · 503 modelo no disponible)
GET  /api/health  → {"ok": true, "fragmentos": N}
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded

from .config import Settings, get_settings
from .llm.base import LLMClient, LLMNoDisponible
from .rag.indice import Indice
from .rag.servicio import Michi
from .red import ip_cliente
from .schemas import ChatRequest, ChatResponse, Health

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
# El SDK registra cada petición HTTP; no hace falta en los registros del servicio.
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("qfr.api")


def crear_app(settings: Settings | None = None, llm: LLMClient | None = None, indice: Indice | None = None) -> FastAPI:
    """Fábrica de la app. Las pruebas inyectan un LLM falso y un índice propio."""
    s = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        idx = indice or Indice.cargar(s.index_path)
        if llm is not None:
            cliente = llm
        else:
            from .llm.gemini import GeminiClient

            cliente = GeminiClient(s)
        app.state.michi = Michi(s, cliente, idx)
        log.info("índice cargado: %s fragmentos", len(idx))
        yield

    app = FastAPI(title="Michi Jurídica", version="0.3.0", lifespan=lifespan)
    # Un limitador por app (por IP). La IP no la elige el cliente: ver app/red.py y PROXIES_DE_CONFIANZA.
    limiter = Limiter(key_func=lambda request: ip_cliente(request, s.proxies_de_confianza))
    app.state.limiter = limiter

    app.add_middleware(
        CORSMiddleware,
        allow_origins=s.allowed_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(RateLimitExceeded)
    async def _demasiadas(request: Request, exc: RateLimitExceeded):
        return JSONResponse(status_code=429, content={"detail": "Muchas preguntas seguidas. Espera un momento."})

    @app.exception_handler(LLMNoDisponible)
    async def _no_disponible(request: Request, exc: LLMNoDisponible):
        app.state.michi.metricas["errores_modelo"] += 1
        return JSONResponse(status_code=503, content={"detail": "Michi Jurídica no está disponible en este momento. Intenta de nuevo."})

    @app.get("/api/health", response_model=Health)
    def health(request: Request) -> Health:
        return Health(ok=True, fragmentos=len(request.app.state.michi.indice))

    @app.post("/api/chat", response_model=ChatResponse)
    @limiter.limit(s.rate_limit)
    def chat(request: Request, cuerpo: ChatRequest) -> ChatResponse:
        return request.app.state.michi.responder(cuerpo)

    return app


app = crear_app()
