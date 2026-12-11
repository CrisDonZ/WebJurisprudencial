/** Datos de la interfaz que no son contenido de la línea (por eso no van en corpus/). */

export const NAV = [
  { href: '/', etiqueta: 'Inicio' },
  { href: '/linea', etiqueta: 'La línea' },
  { href: '/sentencias', etiqueta: 'Sentencias' },
  { href: '/cartilla', etiqueta: 'Cartilla' },
  { href: '/juego', etiqueta: 'Juego' },
  { href: '/michi', etiqueta: 'Michi Jurídica', destacado: true },
] as const;

/** Capítulos de public/cartilla.html. `pagina` es el ancla #pN dentro de la cartilla. */
export const CAPITULOS_CARTILLA = [
  'Qué es la IA generativa',
  'Las alucinaciones',
  'Qué es una línea jurisprudencial',
  'El problema y el método',
  'Las reglas que ya existían',
  'La gráfica de la línea',
  'Los primeros casos',
  'La T-323 de 2024',
  'Cuando el juez no verifica',
  'El Auto AC739-2026',
  'Las reglas de 2026',
  'Rama A y rama B en números',
  'Otros países',
  'Antes de firmar y conclusiones',
].map((titulo, i) => ({ titulo, pagina: i + 3 }));

