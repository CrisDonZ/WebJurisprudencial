"""Configuración del backend: todo sale de variables de entorno (o de backend/.env)."""
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from typing import Annotated

RAIZ_BACKEND = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=RAIZ_BACKEND / ".env", env_file_encoding="utf-8", extra="ignore")

    # Gemini (los nombres de modelo van en variables: Google los retira sin mucho aviso)
    gemini_api_key: SecretStr = SecretStr("")
    #: Principal: flash-lite (≈1–2 s por respuesta). Respaldo: 3.5-flash (≈10 s; solo si el principal da 429).
    #: Medido con scripts/medir_latencia.py; la fase 4 exige responder en menos de 8 s.
    gemini_model: str = "gemini-3.1-flash-lite"
    gemini_fallback_model: str = "gemini-3.5-flash"
    gemini_embed_model: str = "gemini-embedding-001"
    #: Dimensión de los embeddings (gemini-embedding-001 admite recortarlos; 768 basta para ~70 fragmentos).
    embed_dim: int = 768
    #: Tiempo máximo por llamada a Gemini, en segundos.
    llm_timeout: float = 15.0

    # Recuperación
    top_k: int = 6
    #: Calibrado con scripts/calibrar_umbral.py (fuera del tema ≤ 0.57; dentro ≥ 0.636).
    min_score: float = 0.60

    # API
    allowed_origins: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["http://localhost:4321"])
    rate_limit: str = "10/minute"
    #: Proxies de confianza delante de la API (saltos). 0 = ninguno (local, Docker): el límite usa la
    #: IP del socket e ignora X-Forwarded-For. En Render, 1: se usa la última entrada de X-Forwarded-For,
    #: la que añade su proxy. Nunca la primera, que la escribe el cliente (SEG-01).
    proxies_de_confianza: int = Field(default=0, ge=0, le=5)
    #: Respuestas guardadas en memoria (preguntas repetidas, como las sugeridas, no gastan cupo).
    cache_size: int = 128

    # Rutas
    corpus_dir: Path = RAIZ_BACKEND.parent / "corpus"
    index_path: Path = RAIZ_BACKEND / "data" / "index.json"

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def _separar_origenes(cls, v: object) -> object:
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
