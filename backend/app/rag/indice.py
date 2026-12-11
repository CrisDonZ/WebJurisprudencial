"""Índice de vectores en memoria (data/index.json).

El corpus tiene ~90 fragmentos: no hace falta base de datos vectorial; la
búsqueda es una similitud de coseno con NumPy.
"""
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .chunker import Fragmento
from .codigos import codigos_de_busqueda


@dataclass
class Indice:
    fragmentos: list[Fragmento]
    #: Matriz (n, dim) con vectores de norma 1.
    vectores: np.ndarray
    modelo: str = ""

    def __post_init__(self) -> None:
        self.por_id = {f.id: f for f in self.fragmentos}
        self.codigos = [codigos_de_busqueda(f.texto) for f in self.fragmentos]

    def __len__(self) -> int:
        return len(self.fragmentos)

    @classmethod
    def cargar(cls, ruta: Path) -> "Indice":
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        frags = [Fragmento(id=f["id"], titulo=f["titulo"], tipo=f["tipo"], texto=f["texto"]) for f in datos["fragmentos"]]
        vectores = np.asarray([f["vector"] for f in datos["fragmentos"]], dtype=np.float32)
        return cls(frags, vectores, datos.get("modelo", ""))
