# backend/ — API de Michi Jurídica (fase 3)

FastAPI + RAG sobre `../corpus/` con Gemini (capa gratuita).

## Cómo correrlo

```bash
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env            # y pon tu GEMINI_API_KEY (nunca en .env.example)

python -m app.rag.ingest          # corpus → data/index.json (solo si cambió el corpus)
uvicorn app.main:app --reload     # http://localhost:8000/api/health
```

## Pruebas

```bash
pytest              # unitarias (no gastan cupo): chunker, códigos, umbral, validador, API, índice al día
pytest -m banco     # banco de 22 preguntas contra Gemini real (~2 min, gasta cupo)
```

## Estructura

```text
app/
├─ main.py           # rutas, CORS, límite de peticiones, errores 429/503
├─ config.py         # variables de entorno
├─ schemas.py        # ChatRequest, ChatResponse, SalidaModelo
├─ llm/
│  ├─ base.py        # LLMClient (interfaz): cambiar de proveedor = otra clase aquí
│  └─ gemini.py      # GeminiClient: embeddings + generación JSON + modelo de respaldo
└─ rag/
   ├─ chunker.py     # corpus → 90 fragmentos (prov-N, norma-…, hito-…, juego-N, texto-…)
   ├─ ingest.py      # fragmentos → embeddings → data/index.json (reutiliza los que no cambiaron)
   ├─ indice.py      # carga el índice en memoria
   ├─ codigos.py     # extrae AC739-2026, T-323, Ley 1123, art. 33…
   ├─ retriever.py   # top-k por coseno + búsqueda exacta de códigos + umbral
   ├─ prompt.py      # instrucción del sistema y armado del prompt
   ├─ validator.py   # descarta respuestas con fuentes o códigos que no están en el contexto
   └─ servicio.py    # flujo completo + caché
data/index.json      # se genera con la ingesta; se versiona (no tiene secretos)
scripts/             # calibrar_umbral.py, medir_latencia.py
tests/               # unitarias + banco/
```

## Flujo de una pregunta

1. **Caché** de preguntas repetidas (las sugeridas no gastan cupo después de la primera vez).
2. **Recuperación:** embedding de la pregunta (`RETRIEVAL_QUERY`) → 6 fragmentos más parecidos. Si la pregunta trae un código (`AC739-2026`) que está en el corpus, ese fragmento va primero.
3. **Umbral:** si nada supera `MIN_SCORE` y no hubo código exacto → "Eso no está en la línea" **sin llamar al modelo**.
4. **Generación:** temperatura 0, salida JSON `{respuesta, fuentes_usadas, sin_informacion}`. En el prompt los fragmentos se etiquetan `[F1]…[F6]` y después se traducen a los ids reales (con ids largos el modelo los abreviaba e inventaba). La pregunta va entre `<pregunta>` como dato.
5. **Validador:** se descarta la respuesta si cita una fuente no recuperada, si no cita nada o si menciona un código (sentencia, radicado, ley, artículo) que no está en el contexto.

## Decisiones tomadas en la fase 3 (cambian lo que decía la documentación)

| Tema | Documentación | Ahora | Por qué |
| --- | --- | --- | --- |
| Modelo principal | `gemini-3.5-flash` | `gemini-3.1-flash-lite` | 3.5-flash tarda 10–12 s por respuesta; flash-lite, ~1,5 s (`scripts/medir_latencia.py`). La fase 4 exige < 8 s. 3.5-flash queda de respaldo. |
| `MIN_SCORE` | 0,55 | **0,60** | Preguntas fuera del tema llegan a 0,57; las de la línea parten de 0,636 (`scripts/calibrar_umbral.py`). |
| Fragmentos | ~58 | 90 | Se agregaron las secciones del PDF (marco teórico, análisis por sentencia), los escalones y los datos generales de la línea. |
| Embeddings | — | 768 dimensiones, normalizados | Suficiente para 90 fragmentos; índice de ~0,8 MB. |

**Límite de la capa gratuita:** Gemini cuenta *cada texto* de un lote de embeddings como una petición (100 por minuto). La ingesta manda lotes de 80 y espera un minuto entre lotes.

## IP del cliente y límite de peticiones

El límite (`RATE_LIMIT`, 10 por minuto) se cuenta por IP. La IP la decide `app/red.py` según `PROXIES_DE_CONFIANZA`, nunca el cliente:

| Dónde | `PROXIES_DE_CONFIANZA` | IP que se usa |
| --- | --- | --- |
| Local (`uvicorn`) y Docker | `0` (por defecto) | La del socket. `X-Forwarded-For` se ignora. |
| Render | `1` | La **última** entrada de `X-Forwarded-For`, la que añade el proxy de Render. La primera la escribe el cliente y se descarta. |
| N proxies encadenados | `N` | La N-ésima entrada contando desde la derecha. |

Si la entrada elegida falta o no es una IP válida, se usa la del socket. La imagen arranca uvicorn con `--no-proxy-headers` para que no reescriba la IP antes. En local, `uvicorn app.main:app --reload` escucha solo en `127.0.0.1`; aun así, uvicorn por defecto confía en `X-Forwarded-For` cuando la petición viene de `127.0.0.1`. Para probar el límite en local como en producción, añade `--no-proxy-headers`. Pruebas: `tests/test_ip_cliente.py`.

## Producción

Publicada en Render: https://webjurisprudencial.onrender.com/api/health. `ALLOWED_ORIGINS` debe incluir el dominio del sitio (`https://webjurisprudencial.pages.dev`) y `PROXIES_DE_CONFIANZA` debe ser `1`. El resto de la configuración está en el [README principal](../README.md#despliegue-fase-5).
