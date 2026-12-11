# corpus/ — única fuente de verdad

Aquí viven todos los datos de la línea jurisprudencial. **Si un dato se corrige, se corrige aquí y en ningún otro lugar.**

- El sitio (Astro) lee estos archivos al compilar y pinta las páginas con ellos.
- El backend (FastAPI, fase 3) los leerá para armar el índice del RAG de Michi Jurídica.

## Archivos

| Archivo | Qué tiene | Esquema |
| --- | --- | --- |
| `linea.json` | Título, autores, problema jurídico, polos y ramas | `schemas/linea.schema.json` |
| `providencias.json` | Las 22 decisiones del nicho citacional | `schemas/providencias.schema.json` |
| `normas.json` | Las 7 normas del marco normativo | `schemas/normas.schema.json` |
| `hitos.json` | Fundadora, consolidadoras, reconceptualizadora y ruptura | `schemas/hitos.schema.json` |
| `escalones.json` | Severidad de las sanciones en otros países | `schemas/escalones.schema.json` |
| `juego.json` | Las 10 citas de "¿Real o inventada?" | `schemas/juego.schema.json` |
| `referencias.json` | Las 29 referencias APA | `schemas/referencias.schema.json` |
| `preguntas-sugeridas.json` | Preguntas de ejemplo para Michi Jurídica | `schemas/preguntas-sugeridas.schema.json` |
| `textos/*.md` | Secciones del trabajo escrito (PDF): problema, método, marco teórico, análisis por sentencia, ramas y conclusiones | — |
| `CAMBIOS.md` | Registro de cada dato que difiere del HTML original | — |

## Identificadores

Cada registro tiene un `id` estable que **no se debe cambiar**: lo usan los enlaces del sitio (`/sentencias#prov-19`) y será lo que el chat devuelva como fuente.

| Prefijo | Ejemplo |
| --- | --- |
| `prov-` | `prov-19` (Auto AC739-2026) |
| `norma-` | `norma-cgp` |
| `hito-` | `hito-fundadora` |
| `escalon-` | `escalon-multa` |
| `juego-` | `juego-3` |
| `ref-` | `ref-14` |

Los archivos de `textos/` llevan un encabezado YAML con `id`, `titulo` y `fuente`. En los análisis por sentencia, cada sección `##` empieza con `> Providencia: [prov-N]` para enlazarla con su ficha.

## Cómo editar

1. Cambia el JSON o el `.md`.
2. Valida: `cd frontend && npm run corpus:validar`.
   Revisa los esquemas, que los `id` no se repitan, que todas las referencias cruzadas existan y que los conteos sigan siendo 22 / 7 / 4 / 10 / 29.
3. Si el dato ya no coincide con el HTML original o con el PDF, anótalo en `CAMBIOS.md`.

`npm run build` también valida el corpus: si algo está mal, el sitio no compila.

VS Code autocompleta y marca errores en los JSON gracias a `.vscode/settings.json`.
