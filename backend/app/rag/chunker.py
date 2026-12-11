"""Convierte corpus/ en fragmentos para el RAG.

| Fragmento            | id                         |
| -------------------- | -------------------------- |
| una providencia      | prov-N                     |
| una norma            | norma-…                    |
| un hito              | hito-…                     |
| una cita del juego   | juego-N                    |
| los escalones        | escalones                  |
| datos de la línea    | linea                      |
| sección de textos/   | texto-<archivo>-<n>        |

Cada fragmento lleva un `texto` autocontenido (se entiende sin los demás),
que es lo que se vectoriza y lo que ve el modelo.
"""
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

MAX_PALABRAS = 400

RESPUESTAS_JUEGO = {
    "existe": "la cita existe y dice eso",
    "inventada": "la cita no existe: es inventada",
    "alterada": "la fuente existe, pero no dice eso (contenido alterado)",
}


@dataclass(frozen=True)
class Fragmento:
    id: str
    titulo: str
    tipo: str
    texto: str

    def dict(self) -> dict:
        return asdict(self)


def _leer(dir_: Path, archivo: str):
    return json.loads((dir_ / archivo).read_text(encoding="utf-8"))


def _fecha(iso: str) -> str:
    a, m, d = iso.split("-")
    return f"{d}/{m}/{a}"


def _palabras(t: str) -> int:
    return len(t.split())


def _partir(texto: str, max_palabras: int = MAX_PALABRAS) -> list[str]:
    """Parte un texto largo por párrafos (y, si hace falta, por oraciones)."""
    if _palabras(texto) <= max_palabras:
        return [texto]
    unidades: list[str] = []
    for parrafo in re.split(r"\n\s*\n", texto):
        if _palabras(parrafo) <= max_palabras:
            unidades.append(parrafo)
        else:
            unidades.extend(re.split(r"(?<=[.;])\s+", parrafo))
    partes, actual = [], ""
    for u in unidades:
        if actual and _palabras(actual) + _palabras(u) > max_palabras:
            partes.append(actual.strip())
            actual = ""
        actual += ("\n\n" if actual else "") + u
    if actual.strip():
        partes.append(actual.strip())
    return partes


def _secciones_md(contenido: str) -> list[tuple[str, str]]:
    """Corta un Markdown por sus títulos (# y ##). Devuelve (título, cuerpo)."""
    secciones: list[tuple[str, str]] = []
    titulo, cuerpo = "", []
    for linea in contenido.splitlines():
        m = re.match(r"^#{1,2}\s+(.*)", linea)
        if m:
            if "".join(cuerpo).strip():
                secciones.append((titulo, "\n".join(cuerpo).strip()))
            titulo, cuerpo = m.group(1).strip(), []
        else:
            cuerpo.append(linea)
    if "".join(cuerpo).strip():
        secciones.append((titulo, "\n".join(cuerpo).strip()))
    return secciones


def construir_fragmentos(corpus_dir: Path) -> list[Fragmento]:
    linea = _leer(corpus_dir, "linea.json")
    providencias = _leer(corpus_dir, "providencias.json")
    normas = _leer(corpus_dir, "normas.json")
    hitos = _leer(corpus_dir, "hitos.json")
    escalones = _leer(corpus_dir, "escalones.json")
    juego = _leer(corpus_dir, "juego.json")
    nombre_prov = {p["id"]: p["nombre"] for p in providencias}
    ramas = linea["ramas"]

    frags: list[Fragmento] = []

    # Datos generales de la línea
    frags.append(Fragmento(
        id="linea",
        titulo=linea["titulo_corto"],
        tipo="linea",
        texto=(
            f"Línea jurisprudencial «{linea['titulo']}». Autores: {' y '.join(linea['autores'])}. "
            f"Docente: {linea['docente']}. {linea['asignatura']}, {linea['programa']}, {linea['universidad']}, {linea['fecha']}. "
            f"Método: {linea['metodo']}. Periodo estudiado: de {linea['periodo']['desde']} a {linea['periodo']['hasta']}. "
            f"Nicho citacional: {len(providencias)} providencias, "
            f"{sum(p['ambito'] == 'nacional' for p in providencias)} nacionales y "
            f"{sum(p['ambito'] == 'extranjera' for p in providencias)} de otros países. "
            f"Punto arquimédico: {nombre_prov[linea['punto_arquimedico']]}. "
            f"Problema jurídico: {linea['problema_juridico']} "
            f"{linea['polos']['A']['titulo']}: {linea['polos']['A']['texto']} "
            f"{linea['polos']['B']['titulo']}: {linea['polos']['B']['texto']} "
            f"Respuesta actual de la línea: polo {linea['respuesta_actual']}. "
            f"{ramas['A']['titulo']}: {ramas['A']['descripcion']} {ramas['B']['titulo']}: {ramas['B']['descripcion']}"
        ),
    ))

    for p in providencias:
        rama = ramas[p["rama"]]
        partes = [
            f"{p['nombre']} ({p['detalle']}).",
            f"Corporación: {p['corporacion']}.",
            f"Radicado o cita: {p['radicado']}." if p["radicado"] else "",
            f"Fecha: {_fecha(p['fecha'])}. País: {p['pais']}. {rama['titulo']}.",
            f"Posición en la línea: {p['posicion']}." + (" Es sentencia dominante." if p["dominante"] else ""),
            f"Hechos: {p['hechos']}",
            f"Decisión y regla: {p['regla']}",
        ]
        frags.append(Fragmento(id=p["id"], titulo=p["nombre"], tipo="providencia", texto=" ".join(x for x in partes if x)))

    for n in normas:
        frags.append(Fragmento(
            id=n["id"], titulo=n["nombre"], tipo="norma",
            texto=f"{n['nombre']}. Se aplica a: {n['aplica_a']}. Qué dice: {n['que_dice']}",
        ))

    for h in hitos:
        sentencias = ", ".join(nombre_prov[i] for i in h["providencias"]) or "ninguna"
        frags.append(Fragmento(
            id=h["id"], titulo=h["titulo"], tipo="hito",
            texto=f"Sentencia hito de tipo {h['tipo']}: {h['titulo']}. {h['texto']} Providencias: {sentencias}.",
        ))

    frags.append(Fragmento(
        id="escalones", titulo="Severidad de las sanciones en otros países", tipo="escalones",
        texto="Escalones de severidad en otros países, de la sanción más leve a la más severa (orden de elaboración propia): "
        + "; ".join(f"{e['orden']}. {e['nivel']}: {e['casos']}" for e in escalones)
        + ". Todos los países responsabilizan al humano; cambia la severidad.",
    ))

    for g in juego:
        frags.append(Fragmento(
            id=g["id"], titulo=f"Juego: {g['cita']}", tipo="juego",
            texto=(
                f"Cita del juego «¿Real o inventada?»: {g['cita']}. Contexto: {g['contexto']} "
                f"Respuesta correcta: {RESPUESTAS_JUEGO[g['respuesta']]}. Explicación: {g['explicacion']}"
            ),
        ))

    for archivo in sorted((corpus_dir / "textos").glob("*.md")):
        crudo = archivo.read_text(encoding="utf-8").replace("\r\n", "\n")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", crudo, re.S)
        meta = dict(l.split(":", 1) for l in m.group(1).splitlines() if ":" in l) if m else {}
        cuerpo = m.group(2) if m else crudo
        base = meta.get("id", f"texto-{archivo.stem}").strip()
        titulo_doc = meta.get("titulo", archivo.stem).strip()
        k = 0
        for titulo_sec, texto_sec in _secciones_md(cuerpo):
            # Secciones marcadas como pendientes (p. ej. el error del PDF en Zhang v. Chen) no se indexan.
            if re.search(r"^_Pendiente", texto_sec, re.M):
                continue
            # "> Providencia: [prov-N]" → nombre de la providencia (el modelo solo debe citar ids recuperados).
            texto_sec = re.sub(
                r"^> Providencia: \[(prov-\d+)\]\s*$",
                lambda mm: f"Providencia analizada: {nombre_prov.get(mm.group(1), mm.group(1))}.",
                texto_sec,
                flags=re.M,
            )
            for parte in _partir(texto_sec):
                k += 1
                titulo = titulo_sec if titulo_sec and titulo_sec != titulo_doc else titulo_doc
                frags.append(Fragmento(
                    id=f"{base}-{k}", titulo=titulo, tipo="texto",
                    texto=f"{titulo_doc} · {titulo_sec}\n{parte}" if titulo_sec else f"{titulo_doc}\n{parte}",
                ))
    return frags
