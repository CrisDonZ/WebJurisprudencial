"""Recuperación: los k fragmentos más parecidos + búsqueda exacta de códigos + umbral."""
from dataclasses import dataclass

import numpy as np

from .chunker import Fragmento
from .codigos import codigos_de_busqueda
from .indice import Indice

#: Máximo de fragmentos que entran por coincidencia exacta de código.
MAX_EXACTOS = 3


@dataclass
class Recuperacion:
    fragmentos: list[Fragmento]
    puntajes: list[float]
    #: Similitud del fragmento más parecido (sin contar los exactos).
    mejor_puntaje: float
    #: La pregunta trae un código (AC739-2026…) que aparece en el corpus.
    codigo_exacto: bool
    #: Hay algo parecido: si es False se responde "fuera de alcance" sin llamar al modelo.
    dentro_de_alcance: bool

    @property
    def ids(self) -> set[str]:
        return {f.id for f in self.fragmentos}


def recuperar(indice: Indice, vector_pregunta: np.ndarray, texto_pregunta: str, top_k: int, min_score: float) -> Recuperacion:
    puntajes = indice.vectores @ vector_pregunta.astype(np.float32)
    orden = np.argsort(-puntajes)
    mejor = float(puntajes[orden[0]]) if len(orden) else 0.0

    codigos = codigos_de_busqueda(texto_pregunta)
    exactos: list[int] = []
    if codigos:
        # Fragmentos que contienen el código, del más parecido al menos parecido.
        exactos = [int(i) for i in orden if codigos & indice.codigos[i]][:MAX_EXACTOS]

    elegidos = exactos + [int(i) for i in orden if int(i) not in exactos]
    elegidos = elegidos[: max(top_k, len(exactos))]

    return Recuperacion(
        fragmentos=[indice.fragmentos[i] for i in elegidos],
        puntajes=[1.0 if i in exactos else float(puntajes[i]) for i in elegidos],
        mejor_puntaje=mejor,
        codigo_exacto=bool(exactos),
        dentro_de_alcance=bool(exactos) or mejor >= min_score,
    )
