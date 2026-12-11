"""Interfaz del modelo de lenguaje. Para cambiar de proveedor se implementa
otra clase con estos dos métodos y no se toca nada más."""
from typing import Literal, Protocol

import numpy as np

from ..schemas import SalidaModelo

TipoEmbedding = Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]


class LLMNoDisponible(Exception):
    """El modelo principal y el de respaldo fallaron (cupo agotado, caída, tiempo de espera)."""


class LLMClient(Protocol):
    def embed(self, textos: list[str], tipo: TipoEmbedding) -> np.ndarray:
        """Devuelve una matriz (n, dim) con vectores normalizados (norma 1)."""
        ...

    def generar(self, sistema: str, prompt: str) -> SalidaModelo:
        """Genera la respuesta con temperatura 0 y salida JSON según SalidaModelo."""
        ...


def normalizar(m: np.ndarray) -> np.ndarray:
    normas = np.linalg.norm(m, axis=1, keepdims=True)
    normas[normas == 0] = 1.0
    return m / normas
