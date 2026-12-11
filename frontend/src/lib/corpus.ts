/**
 * Acceso al corpus desde las páginas de Astro (solo en tiempo de compilación).
 *
 *   ---
 *   import { getCorpus } from '../lib/corpus';
 *   const { providencias } = getCorpus();
 *   ---
 */
import { cargarCorpus } from './corpus-loader.ts';
import type { Corpus, Providencia, Rama } from './tipos.ts';

export type * from './tipos.ts';

export function getCorpus(): Corpus {
  return cargarCorpus();
}

export function providencia(id: string): Providencia {
  const p = getCorpus().providencias.find((x) => x.id === id);
  if (!p) throw new Error(`No existe la providencia ${id} en el corpus`);
  return p;
}

/** Cuántas providencias cumplen una condición. */
export function contar(pred: (p: Providencia) => boolean): number {
  return getCorpus().providencias.filter(pred).length;
}

export function resumen() {
  const { providencias } = getCorpus();
  const nacionales = providencias.filter((p) => p.ambito === 'nacional').length;
  const porRama: Record<Rama, number> = { A: 0, B: 0 };
  const porAnio = new Map<number, number>();
  for (const p of providencias) {
    porRama[p.rama]++;
    const anio = Number(p.fecha.slice(0, 4));
    porAnio.set(anio, (porAnio.get(anio) ?? 0) + 1);
  }
  return {
    total: providencias.length,
    nacionales,
    extranjeras: providencias.length - nacionales,
    porRama,
    porAnio: [...porAnio.entries()].sort(([a], [b]) => a - b),
  };
}
