// @ts-check
import { defineConfig } from 'astro/config';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';

const CORPUS_DIR = resolve(process.env.CORPUS_DIR ?? fileURLToPath(new URL('../corpus', import.meta.url)));

/**
 * En `astro dev`, recarga el navegador cuando cambia algo en ../corpus
 * (Vite no vigila carpetas fuera de frontend/).
 * @returns {import('vite').Plugin}
 */
function recargarConCorpus() {
  return {
    name: 'qfr:recargar-con-corpus',
    configureServer(server) {
      server.watcher.add(CORPUS_DIR);
      server.watcher.on('change', (archivo) => {
        if (resolve(archivo).startsWith(CORPUS_DIR)) server.ws.send({ type: 'full-reload' });
      });
    },
  };
}

// https://docs.astro.build/en/reference/configuration-reference/
export default defineConfig({
  // URL pública del sitio (fase 5). Ej.: https://quien-firma-responde.pages.dev
  site: process.env.SITE_URL || undefined,
  // Subcarpeta si se publica en GitHub Pages (ej.: /quien-firma-responde). En Cloudflare Pages: "/".
  base: process.env.BASE_PATH || '/',
  output: 'static',
  trailingSlash: 'ignore',
  build: { format: 'directory' },
  vite: {
    plugins: [recargarConCorpus()],
    build: {
      // Los <script> de los componentes van siempre a /_astro/*.js, nunca en línea en el HTML:
      // así la CSP (nginx.conf y public/_headers) los permite con 'self' y no necesita un hash
      // que cambie con cada edición. El resto de recursos sigue la regla por defecto de Vite.
      assetsInlineLimit: (archivo) => (archivo.endsWith('.js') ? false : undefined),
    },
  },
});
