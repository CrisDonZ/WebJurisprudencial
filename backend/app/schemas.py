"""Contrato de la API (ver la sección "Contrato de la API" de la documentación)."""
from typing import Literal

from pydantic import BaseModel, Field


class Turno(BaseModel):
    rol: Literal["user", "assistant"]
    texto: str = Field(max_length=2000)


class ChatRequest(BaseModel):
    pregunta: str = Field(min_length=1, max_length=600)
    modo: Literal["normal", "facil"] = "normal"
    historial: list[Turno] = Field(default_factory=list, max_length=6)


class Fuente(BaseModel):
    id: str
    titulo: str
    tipo: str


class ChatResponse(BaseModel):
    respuesta: str
    fuentes: list[Fuente]
    dentro_de_alcance: bool


class Health(BaseModel):
    ok: bool
    fragmentos: int


class SalidaModelo(BaseModel):
    """Salida estructurada que se le exige al modelo (JSON con este esquema)."""

    respuesta: str
    fuentes_usadas: list[str]
    sin_informacion: bool
