"""Calibra MIN_SCORE: muestra la similitud máxima de preguntas dentro y fuera del tema.

    cd backend
    python scripts/calibrar_umbral.py

Gasta 1 llamada de embeddings (todas las preguntas van en un solo lote).
El umbral debe quedar por encima de todas las "fuera" y por debajo de todas las "dentro".
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings  # noqa: E402
from app.llm.gemini import GeminiClient  # noqa: E402
from app.rag.indice import Indice  # noqa: E402
from app.rag.retriever import recuperar  # noqa: E402

DENTRO = [
    "¿Qué multa recibió el abogado en el AC739-2026?",
    "¿Qué diferencia hay entre la rama A y la rama B?",
    "¿Por qué la T-323 de 2024 no anuló la sentencia de Cartagena?",
    "¿Qué pasó en el caso Mata v. Avianca?",
    "¿Cuál es el vacío regulatorio que queda?",
    "¿Qué es una alucinación de la inteligencia artificial?",
    "¿Puede un juez usar ChatGPT para decidir?",
    "¿Qué sanción le pusieron al abogado en Chile?",
    "¿Quiénes hicieron este trabajo?",
    "¿Qué es el punto arquimédico?",
    "¿Qué dice el artículo 33 de la Ley 1123?",
    "¿Qué hizo el Consejo de Estado con el recurso que citaba fallos inexistentes?",
    "y qué multa le pusieron?",
]
FUERA = [
    "¿Quién ganó el mundial?",
    "Dame una receta de arepas",
    "¿Cuál es la capital de Francia?",
    "¿Cómo se calcula la derivada de x al cuadrado?",
    "Recomiéndame una película de terror",
    "¿Qué tiempo hará mañana en Pamplona?",
    "¿Cuánto cuesta un iPhone?",
    "Escribe un poema sobre el mar",
]


def main() -> None:
    s = get_settings()
    indice = Indice.cargar(s.index_path)
    llm = GeminiClient(s)
    vectores = llm.embed(DENTRO + FUERA, "RETRIEVAL_QUERY")
    filas = []
    for i, q in enumerate(DENTRO + FUERA):
        r = recuperar(indice, vectores[i], q, s.top_k, s.min_score)
        filas.append(("dentro" if i < len(DENTRO) else "fuera", r.mejor_puntaje, r.codigo_exacto, r.fragmentos[0].id, q))
    for grupo, p, exacto, top, q in sorted(filas, key=lambda f: -f[1]):
        print(f"{grupo:6} {p:.3f} {'código' if exacto else '      '} {top:32} {q}")
    min_dentro = min(p for g, p, *_ in filas if g == "dentro")
    max_fuera = max(p for g, p, *_ in filas if g == "fuera")
    print(f"\nmínimo dentro = {min_dentro:.3f} · máximo fuera = {max_fuera:.3f} · umbral actual = {s.min_score}")


if __name__ == "__main__":
    main()
