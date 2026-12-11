# API de Michi Jurídica. Se construye desde la RAÍZ del repositorio (necesita corpus/):
#   docker build -f backend/Dockerfile -t qfr-api .
#   docker run -p 8000:8000 --env-file backend/.env qfr-api
# La clave de Gemini NUNCA va en la imagen: entra como variable de entorno al ejecutar.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000
WORKDIR /srv

COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt

COPY corpus/ corpus/
COPY backend/app/ backend/app/
# El índice (embeddings) ya viene generado: arrancar no gasta cupo de Gemini.
COPY backend/data/ backend/data/

WORKDIR /srv/backend
RUN useradd --create-home --uid 10001 michi
USER michi

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/api/health', timeout=4)"

# Render y Cloud Run asignan el puerto en $PORT.
# --no-proxy-headers: uvicorn NO reescribe la IP del cliente con X-Forwarded-For (esa cabecera la puede
# falsificar cualquiera). La app decide qué IP usar para el límite según PROXIES_DE_CONFIANZA
# (0 por defecto; 1 en Render). Ver backend/app/red.py.
ENV PROXIES_DE_CONFIANZA=0
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --no-proxy-headers"]
