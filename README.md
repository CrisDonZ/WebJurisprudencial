# Quien firma, responde

[![CI](https://github.com/CrisDonZ/WebJurisprudencial/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/CrisDonZ/WebJurisprudencial/actions/workflows/ci.yml)

Sitio de la línea jurisprudencial **"La responsabilidad procesal y disciplinaria frente al uso indebido de la inteligencia artificial en el marco del derecho colombiano en despachos judiciales"**. La hicieron Danna Michelle Hernández Cerinza y Juan David Flórez Vera para Consultorio Jurídico II en la Universidad de Pamplona.

**En línea:** [webjurisprudencial.pages.dev](https://webjurisprudencial.pages.dev) (sitio) · [API de Michi Jurídica](https://webjurisprudencial.onrender.com/api/health) (estado)

La documentación completa (arquitectura, decisiones y criterios de aceptación) está en [Documentación del proyecto](<Documentación del proyecto — Quien firma, responde (Astro + FastAPI + RAG).md>).

## Estado

| Fase | Entregable | Estado |
| --- | --- | --- |
| 1. Corpus | `corpus/` con JSON, esquemas y `textos/` | ✅ Hecha |
| 2. Sitio Astro | 6 páginas en `frontend/` | ✅ Hecha |
| 3. RAG y API | `backend/` (FastAPI + Gemini) | ✅ Hecha (ver `backend/README.md`) |
| 4. Chat conectado | `MichiChat` llamando a la API | ✅ Hecha |
| 5. Despliegue | Cloudflare Pages (sitio) + Render (API) | ✅ Publicado: cada push a `main` actualiza los dos. Pruebas automáticas en GitHub Actions |
| 6. Pulido | Rediseño visual | ✅ Hecho |
| | Cartilla en Astro, streaming | Opcional |

Pendientes de seguridad y calidad: [auditoría del 10 de diciembre de 2026](docs/auditorias/2026-12-10-auditoria.md). Ya están resueltos SEG-01 (en el código), SEG-02 e INFO-01.

## Estructura

```text
.
├─ corpus/                  # Única fuente de verdad (ver corpus/README.md)
│  ├─ *.json                # linea, providencias, normas, hitos, escalones, juego, referencias, preguntas-sugeridas
│  ├─ schemas/              # JSON Schema de cada archivo
│  ├─ textos/               # Secciones del trabajo escrito (PDF) en Markdown
│  └─ CAMBIOS.md            # Todo dato que difiere del HTML original
├─ frontend/                # Astro (salida estática) · Dockerfile + nginx.conf
│  ├─ public/recursos/cartilla.html   # Cartilla original, sin cambios
│  ├─ public/img/        # Fotos del sitio (autores y licencias en CREDITOS.md)
│  ├─ public/_headers    # Cabeceras de seguridad para Cloudflare Pages
│  ├─ nginx/             # Las mismas cabeceras para Docker
│  ├─ scripts/validar-corpus.ts
│  └─ src/
│     ├─ components/        # Header, NavPrincipal, Footer, PageHead, Personajes, Icono, GraficaLinea, GraficasSentencias, EscalonesSeveridad, TarjetaSentencia, Juego, MichiChat
│     ├─ data/sitio.ts      # Menú y capítulos de la cartilla (interfaz, no contenido)
│     ├─ layouts/Base.astro
│     ├─ lib/               # corpus-loader (lee y valida ../corpus), tipos, filtros, formato
│     ├─ pages/             # index, linea, sentencias, cartilla, juego, michi, 404
│     └─ styles/global.css
├─ backend/                 # FastAPI + RAG (fase 3) · Dockerfile
├─ .github/workflows/ci.yml # Pruebas automáticas (GitHub Actions)
├─ docs/auditorias/         # Informes de QA y seguridad
├─ docs/original/           # HTML original (referencia para revisar las fases 1 y 2)
├─ docker-compose.yml       # api (:8000) + web (:8080)
└─ scripts/migracion/       # Script único que extrajo el corpus del HTML original
```

## Con Docker (recomendado)

Requisitos: Docker Desktop y `backend/.env` con tu `GEMINI_API_KEY` (copia de `backend/.env.example`).

```bash
docker compose up --build -d     # construye y arranca todo
#   sitio → http://localhost:8080      API → http://localhost:8000/api/health
docker compose logs -f api       # ver registros de la API
docker compose down              # detener
```

| Servicio | Imagen | Qué hace |
| --- | --- | --- |
| `api` | `backend/Dockerfile` (Python 3.12 + FastAPI) | Michi Jurídica. Trae el índice ya generado (`backend/data/index.json`): arrancar no gasta cupo. La clave entra por variable de entorno, nunca va dentro de la imagen. |
| `web` | `frontend/Dockerfile` (Node 24 → nginx) | Valida el corpus, compila el sitio y lo sirve con nginx. `PUBLIC_API_URL` se fija al construir. |

Las dos imágenes se construyen desde la **raíz** del repositorio porque ambas necesitan `corpus/`. Si cambias el corpus, corre la ingesta (`python -m app.rag.ingest`) y vuelve a hacer `docker compose up --build`.

### Cabeceras de seguridad del sitio

nginx (`frontend/nginx.conf` + `frontend/nginx/*.conf`) y Cloudflare Pages (`frontend/public/_headers`) envían las mismas cabeceras: `Content-Security-Policy`, `X-Frame-Options`, `Permissions-Policy` (sin cámara, micrófono, ubicación, etc.), `X-Content-Type-Options`, `Referrer-Policy` y `Cross-Origin-Opener-Policy` (Cloudflare añade HSTS). La CSP solo permite lo que el sitio usa:

| Directiva | Valor | Por qué |
| --- | --- | --- |
| `script-src` | `'self'` + un hash | Los scripts de los componentes salen siempre a `/_astro/*.js` (`assetsInlineLimit` en `astro.config.mjs`). El único en línea es el de `Base.astro` que añade la clase `js`; va con su `sha256`. |
| `style-src` | `'self' 'unsafe-inline'` + Google Fonts | Astro mete `<style>` en línea y hay atributos `style=` (gráficas de Observable Plot, variables `--i`). Los hashes no cubren atributos `style=`. |
| `font-src` | `https://fonts.gstatic.com` | Archivo, IBM Plex Sans (y Chakra Petch en el juego). |
| `connect-src` | origen de `PUBLIC_API_URL` | La API de Michi. En Docker, `frontend/Dockerfile` lo pone al construir; en Cloudflare, `npm run build` en `dist/_headers`. |
| `frame-ancestors` | `'none'` (y `X-Frame-Options: DENY`) | Nadie puede enmarcar el sitio. |

`/recursos/cartilla.html` tiene su propia CSP: `default-src 'none'`, el hash de su script, estilos en línea, Google Fonts y `frame-ancestors 'self'` (`X-Frame-Options: SAMEORIGIN`), porque `/cartilla` la muestra en un `<iframe>`.

Si cambias un script en línea (el de `Base.astro` o el de la cartilla), `npm run build` falla y dice el hash nuevo que hay que poner en `frontend/nginx/*.conf` y en `frontend/public/_headers` (`frontend/scripts/csp.ts`).

### Despliegue (fase 5)

| Parte | Servicio | URL |
| --- | --- | --- |
| Sitio | Cloudflare Pages | https://webjurisprudencial.pages.dev |
| API | Render (Docker, plan gratuito) | https://webjurisprudencial.onrender.com |

GitHub Actions ([`ci.yml`](.github/workflows/ci.yml)) corre las pruebas en cada pull request y en cada push a `main`: `pytest` en `backend/`, y validación del corpus, tipos y compilación en `frontend/`. No usa claves ni gasta cupo de Gemini. **Un push directo a `main` se publica aunque el CI falle**, porque Cloudflare y Render no lo esperan: sube los cambios en una rama, abre un pull request y fusiónalo cuando el CI esté en verde. El plan gratuito de Render apaga la API cuando no se usa y la primera pregunta tarda; antes de una presentación, abre `/api/health` unos minutos antes.

Configuración de cada servicio, por si hay que recrearlo:

- **API → Render** (Web Service con Docker): repositorio = este, *Dockerfile path* = `backend/Dockerfile`, *Docker build context* = `.` (raíz). Variables: `GEMINI_API_KEY` (secreta), `ALLOWED_ORIGINS=https://webjurisprudencial.pages.dev`; el resto tiene valores por defecto. Render asigna `$PORT` y la imagen ya lo usa. **Pon `PROXIES_DE_CONFIANZA=1`**: Render tiene un proxy delante que añade la IP real del visitante al *final* de `X-Forwarded-For`, y la API usa esa entrada (nunca la primera, que la escribe el cliente) para el límite de 10 preguntas/minuto. Con el valor por defecto (`0`, el de local y Docker) se usa la IP del socket y se ignora `X-Forwarded-For`; en Render eso haría que todos los visitantes compartieran un solo límite. uvicorn arranca con `--no-proxy-headers` para no reescribir la IP antes de que la app decida. *Health check path*: `/api/health`.
- **Sitio → Cloudflare Pages** (o cualquier hosting estático): comando `cd frontend && npm ci && npm run build`, carpeta `frontend/dist`, variables `PUBLIC_API_URL=https://webjurisprudencial.onrender.com` y `SITE_URL=https://webjurisprudencial.pages.dev`. Las cabeceras de seguridad (CSP, etc.) salen de `frontend/public/_headers`; `npm run build` cambia ahí el marcador `__API_ORIGIN__` por el origen de `PUBLIC_API_URL` (el `connect-src` de la CSP). Si publicas `dist/` sin ese comando, reemplaza `__API_ORIGIN__` en `dist/_headers` a mano por `https://webjurisprudencial.onrender.com` (sin ruta ni barra final), o Michi no podrá conectarse. Alternativa: desplegar `frontend/Dockerfile` como otro servicio Docker pasando `--build-arg PUBLIC_API_URL=…`.

## Sin Docker

Requisitos: Node.js 22.12 o superior (probado con Node 24).

```bash
cd frontend
npm install
npm run dev              # http://localhost:4321
npm run corpus:validar   # valida corpus/ (esquemas, ids, referencias cruzadas, conteos)
npm run check            # tipos de TypeScript / Astro
npm run build            # genera frontend/dist/ (también valida el corpus)
npm run preview          # sirve dist/ para revisarlo
```

Variables opcionales al compilar:

| Variable | Para qué |
| --- | --- |
| `SITE_URL` | URL pública (enlaces canónicos e imagen de vista previa al compartir; sin ella no salen). Ej.: `https://webjurisprudencial.pages.dev` |
| `BASE_PATH` | Subcarpeta si se publica en GitHub Pages. Ej.: `/quien-firma-responde` |
| `CORPUS_DIR` | Ruta a otra carpeta de corpus (por defecto `../corpus`) |
| `PUBLIC_API_URL` | URL de la API de Michi Jurídica. En `npm run dev`, si no se pone, usa `http://localhost:8000`. En `npm run build` es obligatoria (sin ella el chat dice que no está conectado). Para probar en local: `frontend/.env` con `PUBLIC_API_URL=http://localhost:8000`. |

### Sitio + chat en local

Dos terminales:

```bash
# 1) API (ver backend/README.md para instalarla)
cd backend && .venv\Scripts\activate && uvicorn app.main:app --reload    # http://localhost:8000

# 2) Sitio
cd frontend && npm run dev                                               # http://localhost:4321/michi
```

La API solo acepta peticiones desde los orígenes de `ALLOWED_ORIGINS` (por defecto `http://localhost:4321`).

## Reglas del proyecto

- **Los datos solo se editan en `corpus/`.** Las páginas los leen al compilar; no hay copias en el código.
- Los `id` del corpus (`prov-19`, `norma-cgp`…) son estables: los usan los enlaces y las fuentes del chat.
- Cada fase termina en un PR que se revisa contra sus criterios de aceptación (ver la documentación).
