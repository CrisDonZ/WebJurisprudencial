/**
 * Render de Observable Plot en tiempo de compilación (sin JavaScript en el
 * navegador). Plot necesita un DOM: se lo da linkedom.
 *
 * Los colores de las series dependen del tema (claro/oscuro), pero Plot los
 * escribe como atributos SVG fijos. Por eso las gráficas se dibujan con
 * colores "comodín" (COMODIN) y luego se reemplazan por variables CSS
 * (`style="fill: var(--viz-…)"`), definidas en el componente que las muestra.
 */
import * as Plot from '@observablehq/plot';
import { parseHTML } from 'linkedom';

/** Colores comodín → variable CSS del tema. No se usan para nada más. */
export const COMODIN = {
  jueces: '#010101',
  abogados: '#020202',
  colombia: '#030303',
  extranjera: '#040404',
  tinta: '#050505',
  /** Texto dentro de cada bloque (blanco o casi negro según la luminancia del bloque). */
  sobreJueces: '#060606',
  sobreAbogados: '#070707',
  sobreColombia: '#080808',
  sobreExtranjera: '#090909',
  /** Zonas de la gráfica de la línea (divergente: polo A frío · neutro · polo B cálido). */
  zonaA: '#0c0c0c',
  zonaMedia: '#0d0d0d',
  zonaB: '#0e0e0e',
  /** Color de la superficie (relleno de los puntos huecos y anillo de 2 px). */
  superficie: '#0f0f0f',
  guia: '#111111',
} as const;

/** Escala secuencial de 8 pasos (claro → oscuro = menos → más). Comodín del paso n (1–8). */
export const comodinSecuencial = (n: number) => `#5e9a0${n}`;

const VARIABLE: Record<string, string> = {
  [COMODIN.jueces]: 'var(--viz-jueces)',
  [COMODIN.abogados]: 'var(--viz-abogados)',
  [COMODIN.colombia]: 'var(--viz-colombia)',
  [COMODIN.extranjera]: 'var(--viz-extranjera)',
  [COMODIN.tinta]: 'var(--viz-tinta)',
  [COMODIN.sobreJueces]: 'var(--viz-sobre-jueces)',
  [COMODIN.sobreAbogados]: 'var(--viz-sobre-abogados)',
  [COMODIN.sobreColombia]: 'var(--viz-sobre-colombia)',
  [COMODIN.sobreExtranjera]: 'var(--viz-sobre-extranjera)',
  [COMODIN.zonaA]: 'var(--viz-zona-a)',
  [COMODIN.zonaMedia]: 'var(--viz-zona-media)',
  [COMODIN.zonaB]: 'var(--viz-zona-b)',
  [COMODIN.superficie]: 'var(--viz-superficie)',
  [COMODIN.guia]: 'var(--viz-guia)',
  ...Object.fromEntries(Array.from({ length: 8 }, (_, i) => [comodinSecuencial(i + 1), `var(--viz-seq-${i + 1})`])),
};

/** Dibuja una gráfica de Plot y devuelve el SVG como texto. */
export function svgPlot(opciones: Plot.PlotOptions): string {
  const { document } = parseHTML('<!doctype html><html><body></body></html>');
  const figura = Plot.plot({
    ...opciones,
    // Plot acepta un `document` propio para renderizar fuera del navegador.
    document: document as unknown as Document,
    style: { fontFamily: "'IBM Plex Sans', system-ui, sans-serif", fontSize: '12px', background: 'transparent', overflow: 'visible' },
  }) as unknown as Element;

  for (const el of figura.querySelectorAll('[fill], [stroke]')) {
    for (const attr of ['fill', 'stroke'] as const) {
      const valor = el.getAttribute(attr)?.toLowerCase();
      const variable = valor ? VARIABLE[valor] : undefined;
      if (!variable) continue;
      el.removeAttribute(attr);
      const previo = el.getAttribute('style');
      el.setAttribute('style', `${previo ? `${previo};` : ''}${attr}:${variable}`);
    }
  }
  // Plot etiqueta sus grupos internos ("rule", "bar", "x-axis tick"…). En un <g>
  // sin rol ese aria-label no está permitido y no aporta nada: se deja solo el
  // nombre de la gráfica completa (en el <svg>).
  for (const g of figura.querySelectorAll('g[aria-label]')) g.removeAttribute('aria-label');
  if (!figura.getAttribute('role')) figura.setAttribute('role', 'img');
  // Escalable: el ancho lo pone el contenedor; la proporción la da el viewBox.
  figura.removeAttribute('width');
  figura.removeAttribute('height');
  return figura.outerHTML;
}
