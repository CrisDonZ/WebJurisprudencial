# Sitio estático (Astro) servido con nginx. Se construye desde la RAÍZ del repositorio (necesita corpus/):
#   docker build -f frontend/Dockerfile --build-arg PUBLIC_API_URL=http://localhost:8000 -t qfr-web .
#   docker run -p 8080:80 qfr-web
# PUBLIC_API_URL queda escrita en el HTML al compilar: si cambia la URL de la API, hay que reconstruir.

# ---------- 1. Compilar ----------
FROM node:24-alpine AS compilar
WORKDIR /srv/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY corpus/ /srv/corpus/
COPY frontend/ ./

ARG PUBLIC_API_URL=""
ARG SITE_URL=""
ARG BASE_PATH="/"
ENV PUBLIC_API_URL=${PUBLIC_API_URL} SITE_URL=${SITE_URL} BASE_PATH=${BASE_PATH}

# Valida el corpus y compila (si el corpus está mal, la imagen no se construye).
RUN npm run corpus:validar && npm run build

# ---------- 2. Servir ----------
FROM nginx:1.27-alpine
ARG PUBLIC_API_URL=""
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY frontend/nginx/ /etc/nginx/snippets/
# connect-src de la CSP = origen de PUBLIC_API_URL (esquema://host:puerto, sin ruta). Sin API, vacío.
RUN origen="$(printf '%s' "$PUBLIC_API_URL" | sed -E 's#^(https?://[^/]+).*#\1#')" \
 && { [ -n "$origen" ] || origen="'none'"; } \
 && sed -i "s#__API_ORIGIN__#${origen}#" /etc/nginx/snippets/cabeceras-sitio.conf \
 && nginx -t
COPY --from=compilar /srv/frontend/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1
