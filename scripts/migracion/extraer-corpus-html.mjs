#!/usr/bin/env node
/**
 * Migración única (fase 1): extrae los datos que el sitio original tenía escritos
 * dentro de su JavaScript (arreglos P, N, H, S, R, G y QS) y los escribe como JSON
 * en corpus/.
 *
 * Los textos se copian tal cual del HTML; este script solo les da estructura y
 * agrega campos normalizados (id, fecha ISO, corporación, radicado, país,
 * referencia). Cualquier dato que NO esté en el HTML se anota en corpus/CAMBIOS.md.
 *
 * Uso (desde la raíz del repositorio):
 *   node scripts/migracion/extraer-corpus-html.mjs docs/original/index.html corpus
 *
 * Ojo: sobrescribe los JSON del corpus. Después de la migración el corpus se
 * edita a mano y este script ya no se vuelve a correr.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const [, , htmlPath = 'docs/original/index.html', outDir = 'corpus'] = process.argv;
const html = readFileSync(htmlPath, 'utf8');

/** Saca el literal de un arreglo `const NOMBRE=[...];` del script original. */
function arreglo(nombre) {
  const m = html.match(new RegExp(`const ${nombre}=(\\[[\\s\\S]*?\\]);\\n`));
  if (!m) throw new Error(`No encontré el arreglo ${nombre} en ${htmlPath}`);
  // El archivo es nuestro propio HTML original: evaluar el literal es seguro.
  return new Function(`return ${m[1]}`)();
}

const P = arreglo('P');
const N = arreglo('N');
const H = arreglo('H');
const S = arreglo('S');
const R = arreglo('R');
const G = arreglo('G');
const QS = arreglo('QS');
const PL = { 3: 'Estados Unidos', 4: 'Reino Unido', 5: 'Estados Unidos', 6: 'Canadá', 9: 'España', 10: 'España', 11: 'Reino Unido', 16: 'Catar', 20: 'Chile' };

/* ---------- Referencias (orden del HTML; ref-1 … ref-29) ---------- */
// URL oficial tomada de la lista de referencias del PDF de la línea (no está en el HTML).
const URLS = {
  11: 'https://www.corteconstitucional.gov.co/relatoria/2024/t-323-24.htm',
  12: 'https://www.pjud.cl/prensa-y-comunicaciones/getRulingNew/77673',
  13: 'https://archivodigitalapi.cortesuprema.gov.co/share/2025/11/Sentencias/STC178322025.pdf',
  14: 'https://archivodigitalapi.cortesuprema.gov.co/share/2026/2/Sentencias/AC7392026.pdf',
  16: 'https://doi.org/10.1093/jla/laae003',
  23: 'https://www.qicdrc.gov.qa/sites/default/files/2025-11/Jonathan%20David%20Sheppard%20v%20Jillion%20LLC%20%20Sealed%20Judgment%20-%2012%20November%202025.pdf',
  24: 'https://ambitojuridico.com/sites/default/files/2023-02/Auto-2020-014-Trib-AdvoMetaverso.pdf',
  28: 'https://ambitojuridico.com/sites/default/files/2024-04/Sent-7600160001932013807340124.pdf',
};
const referencias = R.map((texto, i) => ({
  id: `ref-${i + 1}`,
  texto,
  ...(URLS[i + 1] ? { url: URLS[i + 1] } : {}),
}));

/* ---------- Providencias ---------- */
// corporación y radicado normalizados; salen de las referencias APA del HTML.
const EXTRA = {
  1: { corporacion: 'Juzgado Primero Laboral del Circuito de Cartagena', radicado: '13001-41-05-004-2022-00459-01', ref: 19 },
  2: { corporacion: 'Tribunal Administrativo del Magdalena', radicado: '47-001-2333-000-2020-00014-00', ref: 24 },
  3: { corporacion: 'Tribunal de Distrito de los Estados Unidos para el Distrito Sur de Nueva York', radicado: '678 F. Supp. 3d 443 (S.D.N.Y. 2023)', ref: 21 },
  4: { corporacion: 'First-tier Tribunal, Tax Chamber (Reino Unido)', radicado: '[2023] UKFTT 1007 (TC)', ref: 17 },
  5: { corporacion: 'Corte de Apelaciones del Segundo Circuito (EE. UU.)', radicado: '91 F.4th 610 (2d Cir. 2024)', ref: 22 },
  6: { corporacion: 'Corte Suprema de Columbia Británica (Canadá)', radicado: '2024 BCSC 285', ref: 29 },
  7: { corporacion: 'Tribunal Superior de Pereira, Sala Penal', radicado: '76-001-60-00193-2013-80734-01', ref: 28 },
  8: { corporacion: 'Corte Constitucional', radicado: 'T-323 de 2024', ref: 11 },
  9: { corporacion: 'Tribunal Superior de Justicia de Navarra', radicado: 'Auto 2/2024 (ECLI:ES:TSJNA:2024:38A)', ref: 27 },
  10: { corporacion: 'Tribunal Constitucional de España, Sala Primera', radicado: 'Nota informativa n.º 90/2024', ref: 25 },
  11: { corporacion: 'High Court, Divisional Court (Reino Unido)', radicado: '[2025] EWHC 1383 (Admin)', ref: 1 },
  12: { corporacion: 'Tribunal Superior de Sincelejo', radicado: '2018-00085-02', ref: null },
  13: { corporacion: 'Tribunal Superior de Cali, Sala Penal', radicado: null, ref: null },
  14: { corporacion: 'Juzgado 21 Penal del Circuito de Bogotá', radicado: null, ref: null },
  15: { corporacion: 'Corte Suprema de Justicia, Sala de Casación Civil, Agraria y Rural', radicado: 'STC17832-2025', ref: 13 },
  16: { corporacion: 'QFC Court (Catar)', radicado: '[2025] QIC (E) 3', ref: 23 },
  17: { corporacion: 'Corte Suprema de Justicia, Sala de Casación Penal', radicado: 'STP21973-2025', ref: 15 },
  18: { corporacion: 'Tribunal Superior de Bogotá, Sala Penal', radicado: '11001-61-08105-2014-00222-01', ref: 26 },
  19: { corporacion: 'Corte Suprema de Justicia, Sala de Casación Civil, Agraria y Rural', radicado: 'AC739-2026', ref: 14 },
  20: { corporacion: 'Corte Suprema de Chile, Tercera Sala', radicado: 'Rol N.° 23.322-2025', ref: 12 },
  21: { corporacion: 'Comisión Nacional de Disciplina Judicial', radicado: '11001-08-02-000-2025-01241-00', ref: 2 },
  22: { corporacion: 'Consejo de Estado, Sección Tercera', radicado: '11001-03-26-000-2026-00056-00', ref: 8 },
};
const iso = (d) => { const [dd, mm, yy] = d.split('/'); return `${yy}-${mm}-${dd}`; };
const providencias = P.map((p) => {
  const x = EXTRA[p.n];
  return {
    id: `prov-${p.n}`,
    n: p.n,
    nombre: p.s,
    detalle: p.c,
    corporacion: x.corporacion,
    radicado: x.radicado,
    fecha: iso(p.d),
    rama: p.r,
    ambito: p.e ? 'extranjera' : 'nacional',
    pais: p.e ? PL[p.n] : 'Colombia',
    posicion: p.pos,
    x: p.x,
    dominante: Boolean(p.k),
    hechos: p.h,
    regla: p.rule,
    referencia: x.ref ? `ref-${x.ref}` : null,
  };
});

/* ---------- Normas ---------- */
const NORMA_ID = ['norma-constitucion', 'norma-ley270', 'norma-ley2213', 'norma-cgp', 'norma-ley1123', 'norma-ley1952', 'norma-pcsja24-12243'];
const NORMA_REF = [10, 3, 7, 5, 4, 6, 9];
const normas = N.map((n, i) => ({
  id: NORMA_ID[i],
  nombre: n[0],
  aplica_a: n[1],
  que_dice: n[3],
  color: n[2],
  referencia: `ref-${NORMA_REF[i]}`,
}));

/* ---------- Hitos ---------- */
const HITO = [
  { id: 'hito-fundadora', tipo: 'fundadora', providencias: ['prov-8', 'prov-3'] },
  { id: 'hito-consolidadoras', tipo: 'consolidadora', providencias: ['prov-15', 'prov-17'] },
  { id: 'hito-reconceptualizadora', tipo: 'reconceptualizadora', providencias: ['prov-19'] },
  { id: 'hito-ruptura', tipo: 'ruptura', providencias: [] },
];
const hitos = H.map((h, i) => ({ ...HITO[i], titulo: h[0], texto: h[1] }));

/* ---------- Escalones internacionales ---------- */
const ESC = [
  ['escalon-advertencia', ['prov-4', 'prov-9']],
  ['escalon-apercibimiento', ['prov-10']],
  ['escalon-costas', ['prov-6']],
  ['escalon-remision', ['prov-5', 'prov-11']],
  ['escalon-multa', ['prov-3']],
  ['escalon-desacato', ['prov-16']],
  ['escalon-multa-compulsa', ['prov-19']],
  ['escalon-suspension', ['prov-20']],
];
const escalones = S.map((s, i) => ({
  id: ESC[i][0],
  orden: i + 1,
  nivel: s[0],
  casos: s[1],
  severidad: s[2],
  color: s[3],
  providencias: ESC[i][1],
}));

/* ---------- Juego ---------- */
const RESP = ['existe', 'inventada', 'alterada'];
const REL = [
  ['prov-8'], ['prov-14', 'prov-18'], ['prov-12', 'prov-15'], ['prov-9'], ['prov-19'],
  ['prov-19'], ['prov-19', 'norma-cgp'], ['norma-ley1123', 'prov-19'], ['prov-22'], ['prov-3'],
];
const juego = G.map((g, i) => ({
  id: `juego-${i + 1}`,
  cita: g[0],
  contexto: g[1],
  respuesta: RESP[g[2]],
  explicacion: g[3],
  relacionados: REL[i],
}));

/* ---------- Preguntas sugeridas del chat ---------- */
const sugeridas = QS.map((pregunta, i) => ({ id: `sugerida-${i + 1}`, pregunta }));

const out = {
  'providencias.json': providencias,
  'normas.json': normas,
  'hitos.json': hitos,
  'escalones.json': escalones,
  'juego.json': juego,
  'referencias.json': referencias,
  'preguntas-sugeridas.json': sugeridas,
};
for (const [file, data] of Object.entries(out)) {
  writeFileSync(join(outDir, file), JSON.stringify(data, null, 2) + '\n', 'utf8');
  console.log(`${file.padEnd(26)} ${data.length} registros`);
}
