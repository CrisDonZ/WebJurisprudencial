"""Cliente de Gemini (capa gratuita).

- Embeddings con gemini-embedding-001, recortados a `embed_dim` y normalizados.
- Generación con temperatura 0 y salida JSON estructurada (SalidaModelo).
- Si el modelo principal responde 429 (cupo) o 5xx/tiempo de espera, se prueba el de respaldo.
"""
import json
import logging
import time

import numpy as np
from google import genai
from google.genai import errors, types

from ..config import Settings
from ..schemas import SalidaModelo
from .base import LLMNoDisponible, TipoEmbedding, normalizar

log = logging.getLogger("qfr.llm")

#: Errores que justifican probar el modelo de respaldo.
_REINTENTABLES = {408, 429, 500, 502, 503, 504}
#: La capa gratuita cuenta CADA texto del lote como una petición (límite: 100 por minuto).
#: Por eso los lotes son de 80 y entre lote y lote se espera un minuto.
_LOTE_EMBEDDINGS = 80
_ESPERA_ENTRE_LOTES = 61


class GeminiClient:
    def __init__(self, settings: Settings):
        clave = settings.gemini_api_key.get_secret_value()
        if not clave:
            raise RuntimeError("Falta GEMINI_API_KEY (ponla en backend/.env).")
        self._cliente = genai.Client(
            api_key=clave,
            http_options=types.HttpOptions(timeout=int(settings.llm_timeout * 1000)),
        )
        self._modelos = [settings.gemini_model, settings.gemini_fallback_model]
        self._modelo_embed = settings.gemini_embed_model
        self._dim = settings.embed_dim

    # ---------- Embeddings ----------
    def embed(self, textos: list[str], tipo: TipoEmbedding) -> np.ndarray:
        vectores: list[list[float]] = []
        for i in range(0, len(textos), _LOTE_EMBEDDINGS):
            if i:
                log.info("esperando %s s por el límite de embeddings de la capa gratuita…", _ESPERA_ENTRE_LOTES)
                time.sleep(_ESPERA_ENTRE_LOTES)
            lote = textos[i : i + _LOTE_EMBEDDINGS]
            try:
                r = self._cliente.models.embed_content(
                    model=self._modelo_embed,
                    contents=lote,
                    config=types.EmbedContentConfig(task_type=tipo, output_dimensionality=self._dim),
                )
            except errors.APIError as e:
                log.warning("embeddings fallaron: código %s", getattr(e, "code", "?"))
                raise LLMNoDisponible("No se pudieron calcular los embeddings.") from e
            vectores.extend(emb.values for emb in r.embeddings)
        # Con dimensión recortada Gemini no normaliza: se normaliza aquí.
        return normalizar(np.asarray(vectores, dtype=np.float32))

    # ---------- Generación ----------
    def generar(self, sistema: str, prompt: str) -> SalidaModelo:
        config = types.GenerateContentConfig(
            system_instruction=sistema,
            temperature=0,
            response_mime_type="application/json",
            response_schema=SalidaModelo,
            # Sin herramientas: el modelo no debe llamar funciones.
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        ultimo: Exception | None = None
        for modelo in self._modelos:
            try:
                r = self._cliente.models.generate_content(model=modelo, contents=prompt, config=config)
                if isinstance(r.parsed, SalidaModelo):
                    return r.parsed
                return SalidaModelo.model_validate(json.loads(r.text or "{}"))
            except errors.APIError as e:
                ultimo = e
                codigo = getattr(e, "code", None)
                log.warning("modelo %s falló con código %s", modelo, codigo)
                if codigo not in _REINTENTABLES:
                    break
            except (ValueError, json.JSONDecodeError) as e:
                # JSON inválido: se intenta con el siguiente modelo.
                ultimo = e
                log.warning("modelo %s devolvió JSON inválido", modelo)
            except Exception as e:  # tiempo de espera, red
                ultimo = e
                log.warning("modelo %s no respondió: %s", modelo, type(e).__name__)
        raise LLMNoDisponible("El modelo no está disponible en este momento.") from ultimo
