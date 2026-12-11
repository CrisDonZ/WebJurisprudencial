/**
 * Valida corpus/ sin compilar el sitio.
 *   npm run corpus:validar
 * Sale con código 1 si hay errores (sirve para CI).
 */
import { validarCorpus, resolverDirCorpus } from '../src/lib/corpus-loader.ts';

const { corpus, errores, dir } = validarCorpus(resolverDirCorpus());

if (!corpus) {
  console.error(`✗ El corpus en ${dir} tiene ${errores.length} error(es):`);
  for (const e of errores) console.error(`  - ${e}`);
  process.exit(1);
}

console.log(`✓ Corpus válido (${dir})`);
const filas: [string, number][] = [
  ['providencias', corpus.providencias.length],
  ['normas', corpus.normas.length],
  ['hitos', corpus.hitos.length],
  ['escalones', corpus.escalones.length],
  ['juego', corpus.juego.length],
  ['referencias', corpus.referencias.length],
  ['preguntas sugeridas', corpus.sugeridas.length],
  ['textos', corpus.textos.length],
];
for (const [nombre, n] of filas) console.log(`  ${nombre.padEnd(20)} ${n}`);
