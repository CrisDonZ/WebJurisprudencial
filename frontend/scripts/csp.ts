/**
 * Paso posterior a `astro build` (SEG-02). Corre solo con `npm run build`.
 *
 * 1. Comprueba que cada <script> en línea de dist/ tiene su hash en la CSP de nginx
 *    (frontend/nginx/*.conf) y de Cloudflare (public/_headers). Si falta, la compilación falla y
 *    dice qué hash poner: así un cambio en un script en línea no rompe la página en silencio.
 * 2. Reemplaza el marcador __API_ORIGIN__ de dist/_headers por el origen de PUBLIC_API_URL
 *    (connect-src de la CSP en Cloudflare Pages).
 */
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const FRONTEND = join(dirname(fileURLToPath(import.meta.url)), '..');
const DIST = join(FRONTEND, 'dist');
const MARCADOR = '__API_ORIGIN__';

// Como Astro, toma PUBLIC_API_URL de frontend/.env si no viene del entorno (no sobrescribe).
try {
  process.loadEnvFile(join(FRONTEND, '.env'));
} catch {
  /* sin .env */
}

const html = (dir: string): string[] =>
  readdirSync(dir).flatMap((n) => {
    const p = join(dir, n);
    return statSync(p).isDirectory() ? html(p) : p.endsWith('.html') ? [p] : [];
  });

const leer = (p: string) => readFileSync(p, 'utf8');
const nginxSitio = leer(join(FRONTEND, 'nginx', 'cabeceras-sitio.conf'));
const nginxCartilla = leer(join(FRONTEND, 'nginx', 'cabeceras-cartilla.conf'));
const headers = leer(join(FRONTEND, 'public', '_headers'));
// En _headers, la CSP de /recursos/* va en su propio bloque, después de la general.
const [headersSitio, headersCartilla = ''] = headers.split(/^\/recursos\/\*\s*$/m);

const errores: string[] = [];
for (const archivo of html(DIST)) {
  const ruta = relative(DIST, archivo).split(sep).join('/');
  const esCartilla = ruta.startsWith('recursos/');
  const politicas: [string, string][] = esCartilla
    ? [['nginx/cabeceras-cartilla.conf', nginxCartilla], ['public/_headers (/recursos/*)', headersCartilla]]
    : [['nginx/cabeceras-sitio.conf', nginxSitio], ['public/_headers (/*)', headersSitio]];
  const contenido = leer(archivo);

  for (const m of contenido.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)) {
    const [, atributos, codigo] = m;
    if (/\bsrc\s*=/i.test(atributos) || /type\s*=\s*["']?application\/(ld\+)?json/i.test(atributos)) continue;
    const hash = `'sha256-${createHash('sha256').update(codigo).digest('base64')}'`;
    for (const [nombre, texto] of politicas) {
      if (!texto.includes(hash)) errores.push(`${ruta}: falta ${hash} en script-src de ${nombre}`);
    }
  }
  // Los manejadores en línea (onclick=…) no se pueden permitir con hashes.
  for (const m of contenido.matchAll(/<[a-z][^>]*\s(on[a-z]+)\s*=/gi)) {
    errores.push(`${ruta}: atributo ${m[1]}= en línea; la CSP lo bloquea (usa addEventListener).`);
  }
}

if (errores.length) {
  console.error(`✗ CSP: ${errores.length} problema(s):`);
  for (const e of [...new Set(errores)]) console.error(`  - ${e}`);
  process.exit(1);
}

// connect-src en Cloudflare: el origen (esquema://host:puerto) de la API.
const salida = join(DIST, '_headers');
if (existsSync(salida)) {
  const api = process.env.PUBLIC_API_URL?.trim();
  let origen = "'none'";
  if (api) {
    try {
      origen = new URL(api).origin;
    } catch {
      console.error(`✗ PUBLIC_API_URL no es una URL válida: ${api}`);
      process.exit(1);
    }
  } else {
    console.warn(`! PUBLIC_API_URL vacía: connect-src queda en 'none' en dist/_headers (Michi no podrá conectarse).`);
  }
  writeFileSync(salida, leer(salida).replaceAll(MARCADOR, origen));
  console.log(`✓ CSP: hashes al día; connect-src de dist/_headers = ${origen}`);
} else {
  console.log('✓ CSP: hashes al día');
}
