/// <reference types="astro/client" />

interface ImportMetaEnv {
  /** URL de la API de FastAPI (fase 4). Ej.: https://qfr-api.onrender.com */
  readonly PUBLIC_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
