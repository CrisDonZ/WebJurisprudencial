/**
 * Lee y valida ../corpus. Corre solo en Node (al compilar o desde
 * scripts/validar-corpus.ts); nunca llega al navegador.
 *
 * Usa solo sintaxis de TypeScript "borrable" para que Node pueda ejecutarlo
 * directamente (sin enums, namespaces ni parameter properties).
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import type { Corpus, Texto } from './tipos.ts';

/** Conteos exigidos por los criterios de aceptación de la fase 1. */
export const CONTEOS_ESPERADOS = {
  providencias: 22,
  normas: 7,
  hitos: 4,
  juego: 10,
  referencias: 29,
} as const;

/** Archivo JSON → clave en Corpus. */
const ARCHIVOS = {
  linea: 'linea.json',
  providencias: 'providencias.json',
  normas: 'normas.json',
  hitos: 'hitos.json',
  escalones: 'escalones.json',
  juego: 'juego.json',
  referencias: 'referencias.json',
  sugeridas: 'preguntas-sugeridas.json',
} as const;

type ClaveJson = keyof typeof ARCHIVOS;

export interface ResultadoValidacion {
  corpus: Corpus | null;
  errores: string[];
  dir: string;
}

export class CorpusInvalido extends Error {
  errores: string[];
  constructor(dir: string, errores: string[]) {
    super(`El corpus en ${dir} no es válido:\n  - ${errores.join('\n  - ')}`);
    this.name = 'CorpusInvalido';
    this.errores = errores;
  }
}

/** Busca la carpeta corpus/: CORPUS_DIR, ../corpus (desde frontend/) o ./corpus (desde la raíz). */
export function resolverDirCorpus(): string {
  const candidatos = [
    process.env.CORPUS_DIR,
    resolve(process.cwd(), '../corpus'),
    resolve(process.cwd(), 'corpus'),
  ].filter((c): c is string => Boolean(c));
  const dir = candidatos.find((c) => existsSync(join(c, 'providencias.json')));
  if (!dir) {
    throw new Error(`No encontré la carpeta corpus/. Probé: ${candidatos.join(', ')}. Usa la variable CORPUS_DIR.`);
  }
  return dir;
}

function leerJson(ruta: string): unknown {
  return JSON.parse(readFileSync(ruta, 'utf8'));
}

/** Lee textos/*.md con su encabezado YAML sencillo (clave: valor). */
function leerTextos(dir: string, errores: string[]): Texto[] {
  const carpeta = join(dir, 'textos');
  if (!existsSync(carpeta)) return [];
  return readdirSync(carpeta)
    .filter((f) => f.endsWith('.md'))
    .sort()
    .map((archivo) => {
      const crudo = readFileSync(join(carpeta, archivo), 'utf8').replace(/\r\n/g, '\n');
      const m = crudo.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
      if (!m) {
        errores.push(`textos/${archivo}: falta el encabezado YAML (--- id/titulo/fuente ---)`);
        return { id: archivo, titulo: archivo, fuente: '', archivo, contenido: crudo };
      }
      const meta: Record<string, string> = {};
      for (const linea of m[1].split('\n')) {
        const i = linea.indexOf(':');
        if (i > 0) meta[linea.slice(0, i).trim()] = linea.slice(i + 1).trim();
      }
      for (const campo of ['id', 'titulo', 'fuente']) {
        if (!meta[campo]) errores.push(`textos/${archivo}: falta "${campo}" en el encabezado`);
      }
      return { id: meta.id ?? archivo, titulo: meta.titulo ?? archivo, fuente: meta.fuente ?? '', archivo, contenido: m[2].trim() };
    });
}

/** Valida esquemas, conteos, ids únicos y referencias cruzadas. No lanza excepciones. */
export function validarCorpus(dir: string = resolverDirCorpus()): ResultadoValidacion {
  const errores: string[] = [];
  const ajv = new Ajv2020({ allErrors: true, strict: true });
  addFormats(ajv);

  const dirEsquemas = join(dir, 'schemas');
  ajv.addSchema(leerJson(join(dirEsquemas, '_comun.schema.json')) as object);

  const datos: Partial<Record<ClaveJson, unknown>> = {};
  for (const [clave, archivo] of Object.entries(ARCHIVOS) as [ClaveJson, string][]) {
    const ruta = join(dir, archivo);
    if (!existsSync(ruta)) {
      errores.push(`Falta ${archivo}`);
      continue;
    }
    let valor: unknown;
    try {
      valor = leerJson(ruta);
    } catch (e) {
      errores.push(`${archivo}: JSON mal formado (${(e as Error).message})`);
      continue;
    }
    const esquema = leerJson(join(dirEsquemas, archivo.replace('.json', '.schema.json'))) as object;
    const validar = ajv.compile(esquema);
    if (!validar(valor)) {
      for (const err of validar.errors ?? []) {
        errores.push(`${archivo}${err.instancePath || ''}: ${err.message}${err.params && 'allowedValues' in err.params ? ` (${(err.params.allowedValues as unknown[]).join(', ')})` : ''}`);
      }
    }
    datos[clave] = valor;
  }
  const textos = leerTextos(dir, errores);
  if (errores.length) return { corpus: null, errores, dir };

  const corpus = { ...datos, textos } as Corpus;

  // Conteos de la fase 1.
  for (const [clave, esperado] of Object.entries(CONTEOS_ESPERADOS) as [keyof typeof CONTEOS_ESPERADOS, number][]) {
    const real = corpus[clave].length;
    if (real !== esperado) errores.push(`${ARCHIVOS[clave]}: se esperaban ${esperado} registros y hay ${real} (si es a propósito, actualiza CONTEOS_ESPERADOS)`);
  }

  // Ids únicos en todo el corpus.
  const ids = new Map<string, string>();
  const registrar = (id: string, origen: string) => {
    if (ids.has(id)) errores.push(`id repetido "${id}" en ${origen} y ${ids.get(id)}`);
    else ids.set(id, origen);
  };
  for (const clave of ['providencias', 'normas', 'hitos', 'escalones', 'juego', 'referencias', 'sugeridas'] as const) {
    for (const r of corpus[clave]) registrar(r.id, ARCHIVOS[clave]);
  }
  for (const t of corpus.textos) registrar(t.id, `textos/${t.archivo}`);

  // Coherencia interna de providencias.
  for (const p of corpus.providencias) {
    if (p.id !== `prov-${p.n}`) errores.push(`providencias.json: ${p.id} debería llamarse prov-${p.n}`);
    if ((p.ambito === 'nacional') !== (p.pais === 'Colombia')) errores.push(`providencias.json: ${p.id} tiene ámbito "${p.ambito}" y país "${p.pais}"`);
  }
  const fechas = corpus.providencias.map((p) => p.fecha);
  if (fechas.some((f, i) => i > 0 && f < fechas[i - 1])) errores.push('providencias.json: las providencias deben ir en orden cronológico');

  // Referencias cruzadas.
  const existe = (id: string) => ids.has(id);
  const exigir = (id: string | null, origen: string, prefijo?: string) => {
    if (id === null) return;
    if (!existe(id)) errores.push(`${origen}: "${id}" no existe en el corpus`);
    else if (prefijo && !id.startsWith(prefijo)) errores.push(`${origen}: "${id}" debería empezar por ${prefijo}`);
  };
  for (const p of corpus.providencias) exigir(p.referencia, `providencias.json ${p.id}.referencia`, 'ref-');
  for (const n of corpus.normas) exigir(n.referencia, `normas.json ${n.id}.referencia`, 'ref-');
  for (const h of corpus.hitos) h.providencias.forEach((id) => exigir(id, `hitos.json ${h.id}`, 'prov-'));
  for (const e of corpus.escalones) e.providencias.forEach((id) => exigir(id, `escalones.json ${e.id}`, 'prov-'));
  for (const g of corpus.juego) g.relacionados.forEach((id) => exigir(id, `juego.json ${g.id}`));
  exigir(corpus.linea.punto_arquimedico, 'linea.json punto_arquimedico', 'prov-');
  corpus.escalones.forEach((e, i) => {
    if (e.orden !== i + 1) errores.push(`escalones.json: ${e.id} tiene orden ${e.orden} y está en la posición ${i + 1}`);
  });
  for (const t of corpus.textos) {
    for (const [, id] of t.contenido.matchAll(/\[((?:prov|norma|ref)-[a-z0-9-]+)\]/g)) {
      exigir(id, `textos/${t.archivo}`);
    }
  }

  return { corpus: errores.length ? null : corpus, errores, dir };
}

const cache = new Map<string, Corpus>();

/**
 * Devuelve el corpus validado o lanza CorpusInvalido (así el build falla).
 * Solo se guarda en caché al compilar; en `astro dev` se relee en cada
 * petición para que los cambios en corpus/ se vean al recargar.
 */
export function cargarCorpus(dir: string = resolverDirCorpus()): Corpus {
  const usarCache = process.env.NODE_ENV === 'production';
  const enCache = usarCache ? cache.get(dir) : undefined;
  if (enCache) return enCache;
  const { corpus, errores } = validarCorpus(dir);
  if (!corpus) throw new CorpusInvalido(dir, errores);
  if (usarCache) cache.set(dir, corpus);
  return corpus;
}
