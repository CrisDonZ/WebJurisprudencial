"""Extracción de códigos jurídicos de un texto.

Se usa en dos lugares:
- Recuperación: los embeddings confunden códigos como "AC739-2026" o
  "STP21973-2025"; si la pregunta trae uno que aparece en un fragmento, ese
  fragmento va primero.
- Validador: todo código que aparezca en la respuesta debe aparecer también en
  el contexto que se le dio al modelo.

Los códigos se normalizan (mayúsculas, sin espacios, guiones unificados) para
que "AC 739-2026", "ac739-2026" y "AC739‑2026" sean el mismo.
"""
import re

_GUIONES = re.compile(r"[‐‑‒–—−]")

_PATRONES: list[tuple[str, re.Pattern[str]]] = [
    # Providencias de la Corte Suprema y similares: AC739-2026, STP21973-2025, SP414-2023, STC13560-2023
    ("prov", re.compile(r"\b(AC|AP|AT|ATP|SC|SL|SP|STC|STL|STP)\s?(\d{2,6})\s?-\s?(\d{4})\b", re.I)),
    # Corte Constitucional: T-323 de 2024, T-384/19, SU-123, C-456 de 2020
    ("cc", re.compile(r"\b(T|C|SU)\s?-\s?(\d{2,4})(?:\s*(?:de|/)\s*\d{2,4})?\b")),
    # Leyes y decretos: Ley 1123 de 2007, Decreto 806 de 2020
    ("ley", re.compile(r"\b(Ley|Decreto(?:\s+Legislativo)?)\s+(\d{1,4})\b", re.I)),
    # Acuerdos del Consejo Superior: PCSJA24-12243
    ("acuerdo", re.compile(r"\b(PCSJA)\s?(\d{2})\s?-\s?(\d{3,6})\b", re.I)),
    # Radicados: 2022-00459-01, 11001-03-26-000-2026-00056-00
    ("rad", re.compile(r"\b\d{2,5}(?:-\d{2,5}){2,}\b")),
    # Rol chileno: 23.322-2025
    ("rol", re.compile(r"\b\d{1,3}\.\d{3}-\d{4}\b")),
    # Artículos: art. 33, artículo 79, Art. 95
    ("art", re.compile(r"\bart(?:[íi]culo|s?\.)\s*(\d{1,4})", re.I)),
]


def _norm(t: str) -> str:
    return re.sub(r"\s+", "", _GUIONES.sub("-", t)).upper()


def extraer_codigos(texto: str) -> set[str]:
    """Devuelve el conjunto de códigos normalizados que aparecen en el texto."""
    texto = _GUIONES.sub("-", texto)
    codigos: set[str] = set()
    for tipo, patron in _PATRONES:
        for m in patron.finditer(texto):
            if tipo == "prov":
                codigos.add(_norm(f"{m.group(1)}{m.group(2)}-{m.group(3)}"))
            elif tipo == "cc":
                codigos.add(_norm(f"{m.group(1)}-{m.group(2)}"))
            elif tipo == "ley":
                palabra = "DECRETO" if m.group(1).lower().startswith("decreto") else "LEY"
                codigos.add(f"{palabra}{m.group(2)}")
            elif tipo == "acuerdo":
                codigos.add(_norm(f"PCSJA{m.group(2)}-{m.group(3)}"))
            elif tipo == "art":
                codigos.add(f"ART{m.group(1)}")
            else:
                codigos.add(_norm(m.group(0)))
    # Un radicado largo contiene a sus versiones cortas ("2022-00459-01" dentro de "13001-41-05-004-2022-00459-01").
    largos = [c for c in codigos if c.count("-") >= 3]
    for largo in largos:
        partes = largo.split("-")
        for i in range(len(partes) - 2):
            codigos.add("-".join(partes[i:]))
    return codigos


#: Códigos que identifican una fuente concreta (sirven para la búsqueda exacta).
#: Los artículos sueltos ("art. 33") son demasiado genéricos para eso.
def codigos_de_busqueda(texto: str) -> set[str]:
    return {c for c in extraer_codigos(texto) if not c.startswith("ART")}
