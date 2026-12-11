"""Mide la latencia de generación con distintos niveles de razonamiento ("thinking").

    cd backend
    python scripts/medir_latencia.py

Gasta 1 embedding + (niveles × modelos) generaciones.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from google.genai import types  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.llm.gemini import GeminiClient  # noqa: E402
from app.rag.indice import Indice  # noqa: E402
from app.rag.prompt import armar_prompt, sistema  # noqa: E402
from app.rag.retriever import recuperar  # noqa: E402
from app.schemas import SalidaModelo  # noqa: E402

PREGUNTA = "¿Qué diferencia hay entre la rama A y la rama B?"


def main() -> None:
    s = get_settings()
    llm = GeminiClient(s)
    idx = Indice.cargar(s.index_path)
    rec = recuperar(idx, llm.embed([PREGUNTA], "RETRIEVAL_QUERY")[0], PREGUNTA, s.top_k, s.min_score)
    prompt = armar_prompt(PREGUNTA, rec.fragmentos)
    for modelo in (s.gemini_model, s.gemini_fallback_model):
        for nivel in (None, "MINIMAL", "LOW"):
            config = types.GenerateContentConfig(
                system_instruction=sistema("normal"), temperature=0,
                response_mime_type="application/json", response_schema=SalidaModelo,
                thinking_config=types.ThinkingConfig(thinking_level=nivel) if nivel else None,
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            )
            t = time.perf_counter()
            try:
                r = llm._cliente.models.generate_content(model=modelo, contents=prompt, config=config)
                palabras = len((r.parsed.respuesta if r.parsed else r.text or "").split())
                print(f"{modelo:24} {str(nivel):8} {time.perf_counter() - t:5.1f} s  {palabras} palabras")
            except Exception as e:  # noqa: BLE001
                print(f"{modelo:24} {str(nivel):8} ERROR {type(e).__name__}: {str(e)[:120]}")


if __name__ == "__main__":
    main()
