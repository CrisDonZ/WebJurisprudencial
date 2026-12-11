/** Utilidades de presentación (sirven en el servidor y en el navegador). */

/** "2023-01-30" → "30/01/2023" (como en el sitio original). */
export function fechaCorta(iso: string): string {
  const [a, m, d] = iso.split('-');
  return `${d}/${m}/${a}`;
}

/** Minúsculas y sin tildes, para que "bogota" encuentre "Bogotá". */
export function normalizar(texto: string): string {
  return texto.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
}

/** Ruta interna que respeta `base` (por si el sitio se publica en una subcarpeta). */
export function ruta(path: string): string {
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  const limpio = path.replace(/^\//, '');
  return `${base}/${limpio}`;
}

/** JSON seguro para incrustar en <script type="application/json">. */
export function jsonEnHtml(valor: unknown): string {
  return JSON.stringify(valor).replace(/</g, '\\u003c');
}
