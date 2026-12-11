"""Validador posterior: la última capa contra la invención.

Una respuesta se descarta si:
- cita en "fuentes_usadas" o en el texto ([id]) un fragmento que no se recuperó;
- no cita ninguna fuente aunque dice tener información;
- menciona un código (sentencia, radicado, ley, artículo…) que no aparece en el
  contexto que se le dio al modelo.
"""
import re
from dataclasses import dataclass

from ..schemas import SalidaModelo
from .chunker import Fragmento
from .codigos import extraer_codigos

#: Grupos entre corchetes ("[prov-19]" o "[juego-2, prov-14]") e ids dentro de ellos.
_CORCHETES = re.compile(r"\[([^\[\]]{1,200})\]")
#: Ids del corpus y etiquetas sin traducir (F9 = una etiqueta que no estaba en el contexto).
_ID = re.compile(r"^(?:[a-z]+(?:-[a-z0-9]+)+|linea|escalones|F\d{1,2})$")


@dataclass
class Veredicto:
    ok: bool
    motivo: str = ""


def ids_citados(texto: str) -> set[str]:
    ids: set[str] = set()
    for grupo in _CORCHETES.findall(texto):
        for parte in re.split(r"[,;\s]+", grupo.strip()):
            if _ID.match(parte):
                ids.add(parte)
    return ids


def validar(salida: SalidaModelo, recuperados: list[Fragmento]) -> Veredicto:
    ids_validos = {f.id for f in recuperados}

    ajenos = (set(salida.fuentes_usadas) | ids_citados(salida.respuesta)) - ids_validos
    if ajenos:
        return Veredicto(False, f"cita fuentes no recuperadas: {sorted(ajenos)}")

    if not salida.sin_informacion and not salida.fuentes_usadas:
        return Veredicto(False, "dice tener información pero no cita fuentes")

    codigos_contexto: set[str] = set()
    for f in recuperados:
        codigos_contexto |= extraer_codigos(f.texto)
    inventados = extraer_codigos(salida.respuesta) - codigos_contexto
    if inventados:
        return Veredicto(False, f"menciona códigos que no están en el contexto: {sorted(inventados)}")

    return Veredicto(True)
