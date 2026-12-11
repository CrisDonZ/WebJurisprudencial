"""Piezas compartidas por las pruebas unitarias (sin llamar a Gemini)."""
import hashlib
import re
from collections.abc import Callable

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.llm.base import LLMNoDisponible, normalizar
from app.main import crear_app
from app.rag.chunker import construir_fragmentos
from app.rag.indice import Indice
from app.schemas import SalidaModelo

DIM = 512


def _tokens(t: str) -> list[str]:
    return re.findall(r"\w{3,}", t.lower())


class LLMFalso:
    """Embeddings deterministas (bolsa de palabras con hashing) y respuestas programables."""

    def __init__(self) -> None:
        self.llamadas_generar = 0
        self.llamadas_embed = 0
        #: Función que decide la salida del modelo a partir del prompt.
        self.responder: Callable[[str], SalidaModelo] = self._por_defecto
        self.fallar = False

    def embed(self, textos: list[str], tipo: str) -> np.ndarray:
        self.llamadas_embed += 1
        m = np.zeros((len(textos), DIM), dtype=np.float32)
        for i, t in enumerate(textos):
            for tok in _tokens(t):
                h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
                m[i, h % DIM] += 1.0
        return normalizar(m)

    def generar(self, sistema: str, prompt: str) -> SalidaModelo:
        self.llamadas_generar += 1
        if self.fallar:
            raise LLMNoDisponible("caído")
        return self.responder(prompt)

    @staticmethod
    def _por_defecto(prompt: str) -> SalidaModelo:
        # Cita el primer fragmento del contexto, como haría un modelo obediente.
        return SalidaModelo(respuesta="Según la línea [F1].", fuentes_usadas=["F1"], sin_informacion=False)


@pytest.fixture(scope="session")
def settings() -> Settings:
    # Con embeddings falsos (bolsa de palabras) el umbral real no aplica: se usa uno bajo.
    return Settings(gemini_api_key="falsa", min_score=0.2, rate_limit="10/minute")


@pytest.fixture(scope="session")
def fragmentos(settings):
    return construir_fragmentos(settings.corpus_dir)


@pytest.fixture(scope="session")
def indice(fragmentos) -> Indice:
    llm = LLMFalso()
    vectores = llm.embed([f"{f.titulo}\n{f.texto}" for f in fragmentos], "RETRIEVAL_DOCUMENT")
    return Indice(fragmentos, vectores)


@pytest.fixture
def llm() -> LLMFalso:
    return LLMFalso()


@pytest.fixture
def cliente(settings, llm, indice):
    app = crear_app(settings, llm=llm, indice=indice)
    with TestClient(app) as c:
        yield c
