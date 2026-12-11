"""Ingesta: corpus/ → fragmentos → embeddings → data/index.json.

    cd backend
    python -m app.rag.ingest

Se corre cada vez que cambia el corpus. Reutiliza los vectores de los
fragmentos que no cambiaron (para no gastar cupo de Gemini).
"""
import hashlib
import json
import logging
import sys
from datetime import datetime, timezone

from ..config import Settings, get_settings
from ..llm.base import LLMClient
from .chunker import construir_fragmentos

log = logging.getLogger("qfr.ingest")


def _huella(settings: Settings, titulo: str, texto: str) -> str:
    base = f"{settings.gemini_embed_model}|{settings.embed_dim}|{titulo}|{texto}"
    return hashlib.sha1(base.encode("utf-8")).hexdigest()


def ingerir(settings: Settings, llm: LLMClient) -> dict:
    frags = construir_fragmentos(settings.corpus_dir)

    previos: dict[str, list[float]] = {}
    if settings.index_path.exists():
        try:
            for f in json.loads(settings.index_path.read_text(encoding="utf-8"))["fragmentos"]:
                previos[f["huella"]] = f["vector"]
        except (KeyError, json.JSONDecodeError):
            previos = {}

    huellas = [_huella(settings, f.titulo, f.texto) for f in frags]
    faltan = [i for i, h in enumerate(huellas) if h not in previos]
    if faltan:
        # El título va dentro del texto: mejora la recuperación de documentos.
        textos = [f"{frags[i].titulo}\n{frags[i].texto}" for i in faltan]
        nuevos = llm.embed(textos, "RETRIEVAL_DOCUMENT")
        for i, v in zip(faltan, nuevos):
            previos[huellas[i]] = [round(float(x), 6) for x in v]

    salida = {
        "modelo": settings.gemini_embed_model,
        "dim": settings.embed_dim,
        "creado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fragmentos": [{**f.dict(), "huella": h, "vector": previos[h]} for f, h in zip(frags, huellas)],
    }
    settings.index_path.parent.mkdir(parents=True, exist_ok=True)
    settings.index_path.write_text(json.dumps(salida, ensure_ascii=False), encoding="utf-8")
    return {"fragmentos": len(frags), "nuevos": len(faltan), "reutilizados": len(frags) - len(faltan)}


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    from ..llm.gemini import GeminiClient

    settings = get_settings()
    r = ingerir(settings, GeminiClient(settings))
    print(f"Índice escrito en {settings.index_path}: {r['fragmentos']} fragmentos "
          f"({r['nuevos']} con embeddings nuevos, {r['reutilizados']} reutilizados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
