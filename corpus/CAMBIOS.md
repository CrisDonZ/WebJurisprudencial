# Registro de cambios del corpus

Criterio de la fase 1: **ningún dato distinto del HTML original sin anotarlo aquí.**
El HTML original está en `docs/original/index.html`; el PDF de la línea es "Linea Jurisprudencial APA.pdf" (no está en el repositorio).

## 2026-12-10 · Migración inicial (fase 1)

### Qué se copió sin cambios

Todos los textos se copiaron **literalmente** del script del HTML con `scripts/migracion/extraer-corpus-html.mjs`:

| Archivo | Arreglo del HTML | Registros |
| --- | --- | --- |
| `providencias.json` | `P` | 22 |
| `normas.json` | `N` | 7 |
| `hitos.json` | `H` | 4 |
| `escalones.json` | `S` | 8 |
| `juego.json` | `G` | 10 |
| `referencias.json` | `R` | 29 |
| `preguntas-sugeridas.json` | `QS` | 6 |

### Campos nuevos que no estaban en el HTML

| Archivo | Campo | De dónde sale |
| --- | --- | --- |
| todos | `id` (`prov-19`, `norma-cgp`, `ref-14`…) | Nuevo. Identificador estable para enlaces y para las fuentes del chat. `prov-N` conserva el número `n` del HTML. |
| `providencias.json` | `corporacion`, `radicado` | Referencias APA del mismo HTML (arreglo `R`). Para Mata v. Avianca, la corporación usa el nombre del PDF (cap. 1.2). Sincelejo, Cali y Juzgado 21 Penal no tienen referencia APA: Sincelejo toma el radicado del HTML; Cali y Juzgado 21 quedan con `radicado: null`. |
| `providencias.json` | `pais` | Mapa `PL` del HTML. Cambia "EE. UU." por "Estados Unidos" (el sitio muestra el valor del JSON). |
| `providencias.json` | `fecha` | La misma fecha del HTML en formato ISO (`30/01/2023` → `2023-01-30`). |
| `providencias.json` | `referencia` | Enlace a `referencias.json`. Nuevo. |
| `normas.json` | `referencia` | Enlace a `referencias.json`. Nuevo. |
| `hitos.json` | `tipo`, `providencias` | Nuevo. Sale del texto de cada hito y del cap. 2 del PDF. |
| `escalones.json` | `orden`, `providencias` | Nuevo. Sale del texto `casos` de cada escalón. |
| `juego.json` | `respuesta` | El número 0/1/2 del HTML pasa a `existe` / `inventada` / `alterada`. |
| `juego.json` | `relacionados` | Nuevo. Providencias o normas de las que sale cada explicación. |
| `referencias.json` | `url` (8 referencias) | **Del PDF**, no del HTML: T-323, Chile, STC17832, AC739, Dahl et al., Sheppard, Magdalena y Pereira. |
| `linea.json` | archivo completo | Título, autores, docente, problema jurídico y polos: estaban sueltos en el HTML (portada, pie de página, bloque 1 de "La línea" y el prompt del chat). |
| `textos/*.md` | archivos completos | **Del PDF.** El sitio original no tenía estos textos (responde la pregunta abierta 3 de la documentación: sí, el PDF trae marco teórico y análisis por sentencia). |

### Diferencias entre el HTML y el PDF que se dejaron como están

1. **Rama de la T-323 de 2024.** El PDF (Tabla 1) la ubica en las ramas "A y B"; el HTML la cuenta en la rama A con la nota "La T-323 aplica a ambas ramas; aquí se cuenta en la A". Se conserva `rama: "A"` y la nota.
2. **Numeración.** El PDF numera primero las 13 nacionales y luego las 9 extranjeras; el HTML numera por fecha. Se conserva la del HTML (`prov-19` = AC739-2026).
3. **Referencias.** Las del PDF son más largas (incluyen sala, radicado completo y URL). Se conserva el texto del HTML y solo se agrega `url`.

### Problemas encontrados en el PDF (pendientes para las autoras y los autores)

- [ ] **Zhang v. Chen (cap. 1.2, p. 31).** El texto de esta sección repite por error el de Park v. Kim (Segundo Circuito, 30 de enero de 2024). No se pasó a `textos/providencias-extranjeras.md`; en su lugar hay una nota de pendiente. La ficha corta de `providencias.json` (`prov-6`) sí es correcta.
- [ ] **Errores de redacción del PDF** que se copiaron tal cual en `textos/` (no se corrigieron para no cambiar el trabajo): p. ej. "arts. 79 y 81 CGP 9)" en `ramas.md`, "sentencias anulares" en `problema.md`, "Tribunal Supremo de Justicia, AC739" en `alucinaciones.md`. En `textos/` solo se corrigieron artefactos de extracción del PDF (guiones y espacios perdidos al cortar líneas, como `AC7392026` → `AC739-2026`).
