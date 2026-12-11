"""Flujo de una pregunta:

1. Caché: una pregunta repetida (p. ej. las sugeridas) no gasta cupo.
2. Recuperación: embedding de la pregunta → 6 fragmentos + búsqueda exacta de códigos.
3. Umbral: si nada se parece y no hubo código exacto → "fuera de alcance" SIN llamar al modelo.
4. Generación: temperatura 0, JSON, modelo de respaldo si hay 429.
5. Validador: si algo no cuadra, se descarta la respuesta y se devuelve un mensaje seguro.
"""
import logging
import re
import time
from collections import OrderedDict

from ..config import Settings
from ..llm.base import LLMClient
from ..schemas import ChatRequest, ChatResponse, Fuente, SalidaModelo
from .chunker import Fragmento
from .indice import Indice
from .prompt import armar_prompt, etiqueta, sistema
from .retriever import recuperar
from .validator import validar

log = logging.getLogger("qfr.chat")

FUERA_DE_ALCANCE = (
    "Eso no está en la línea jurisprudencial, así que no puedo responderlo. "
    "Puedes preguntarme, por ejemplo, qué sanción recibió el abogado en el Auto AC739-2026 "
    "o qué diferencia hay entre la rama A y la rama B."
)
RESPUESTA_SEGURA = (
    "No pude darte una respuesta que pueda verificar con las fuentes de la línea. "
    "Intenta preguntarlo de otra forma o revisa la sección Sentencias."
)
#: Si la pregunta es corta y hay un turno anterior, se buscan juntos ("¿y qué multa le pusieron?").
_PALABRAS_SEGUIMIENTO = 12


_ETIQUETA = re.compile(r"\bF\d{1,2}\b")
_CORCHETES = re.compile(r"\[([^\[\]]{1,200})\]")


def _traducir(salida: SalidaModelo, fragmentos: list[Fragmento]) -> SalidaModelo:
    """Etiquetas del prompt (F1, F2…) → ids reales del corpus.

    Una etiqueta que no estaba en el contexto (p. ej. F9) queda tal cual y el
    validador la rechaza. "[F1, F2]" se reescribe como "[prov-19][juego-5]".
    """
    mapa = {etiqueta(i): f.id for i, f in enumerate(fragmentos)}

    def grupo(m: re.Match[str]) -> str:
        partes = [p for p in re.split(r"\s*[,;]\s*", m.group(1).strip()) if p]
        if not all(_ETIQUETA.fullmatch(p) for p in partes):
            return m.group(0)  # corchetes que no son citas: se dejan igual
        return "".join(f"[{mapa.get(p, p)}]" for p in partes)

    texto = _CORCHETES.sub(grupo, salida.respuesta)
    fuentes = [mapa.get(f.strip(" []"), f.strip(" []")) for f in salida.fuentes_usadas]
    return SalidaModelo(respuesta=texto, fuentes_usadas=fuentes, sin_informacion=salida.sin_informacion)


def _clave(texto: str) -> str:
    return re.sub(r"[^\w]+", " ", texto.lower()).strip()


class Michi:
    def __init__(self, settings: Settings, llm: LLMClient, indice: Indice):
        self.s = settings
        self.llm = llm
        self.indice = indice
        self._cache: OrderedDict[tuple[str, str], ChatResponse] = OrderedDict()
        #: Métricas sin contenido de preguntas (no se guardan preguntas).
        self.metricas = {"preguntas": 0, "cache": 0, "fuera_de_alcance": 0, "descartadas": 0, "errores_modelo": 0}

    def responder(self, req: ChatRequest) -> ChatResponse:
        inicio = time.perf_counter()
        self.metricas["preguntas"] += 1
        anterior = next((t.texto for t in reversed(req.historial) if t.rol == "user"), None)

        clave = (_clave(req.pregunta), req.modo)
        if not anterior and clave in self._cache:
            self.metricas["cache"] += 1
            self._cache.move_to_end(clave)
            return self._cache[clave]

        consulta = req.pregunta
        if anterior and len(req.pregunta.split()) <= _PALABRAS_SEGUIMIENTO:
            consulta = f"{anterior} {req.pregunta}"

        vector = self.llm.embed([consulta], "RETRIEVAL_QUERY")[0]
        rec = recuperar(self.indice, vector, consulta, self.s.top_k, self.s.min_score)

        if not rec.dentro_de_alcance:
            self.metricas["fuera_de_alcance"] += 1
            r = ChatResponse(respuesta=FUERA_DE_ALCANCE, fuentes=[], dentro_de_alcance=False)
            return self._guardar(clave, r, anterior, inicio)

        salida = _traducir(self.llm.generar(sistema(req.modo), armar_prompt(req.pregunta, rec.fragmentos, anterior)), rec.fragmentos)
        veredicto = validar(salida, rec.fragmentos)
        if not veredicto.ok:
            self.metricas["descartadas"] += 1
            log.warning("respuesta descartada: %s", veredicto.motivo)
            r = ChatResponse(respuesta=RESPUESTA_SEGURA, fuentes=[], dentro_de_alcance=True)
            # Las descartadas no van a la caché: otra vez podría salir bien.
            log.info("pregunta respondida en %.2f s", time.perf_counter() - inicio)
            return r

        if salida.sin_informacion:
            r = ChatResponse(respuesta=salida.respuesta.strip() or FUERA_DE_ALCANCE, fuentes=[], dentro_de_alcance=False)
            return self._guardar(clave, r, anterior, inicio)

        fuentes: list[Fuente] = []
        for fid in dict.fromkeys(salida.fuentes_usadas):
            f = self.indice.por_id[fid]
            fuentes.append(Fuente(id=f.id, titulo=f.titulo, tipo=f.tipo))
        r = ChatResponse(respuesta=salida.respuesta.strip(), fuentes=fuentes, dentro_de_alcance=True)
        return self._guardar(clave, r, anterior, inicio)

    def _guardar(self, clave: tuple[str, str], r: ChatResponse, anterior: str | None, inicio: float) -> ChatResponse:
        if not anterior:
            self._cache[clave] = r
            while len(self._cache) > self.s.cache_size:
                self._cache.popitem(last=False)
        log.info("pregunta respondida en %.2f s", time.perf_counter() - inicio)
        return r
