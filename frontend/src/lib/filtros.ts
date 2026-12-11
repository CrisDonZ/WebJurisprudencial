/**
 * Filtros compartidos por la gráfica de la línea y el buscador de sentencias
 * (se ejecutan en el navegador).
 */
export type Filtro = 'all' | 'A' | 'B' | 'nac' | 'ext';

export const FILTROS: { f: Filtro; etiqueta: string }[] = [
  { f: 'all', etiqueta: 'Todas' },
  { f: 'A', etiqueta: 'Jueces' },
  { f: 'B', etiqueta: 'Abogados' },
  { f: 'nac', etiqueta: 'Colombia' },
  { f: 'ext', etiqueta: 'Otros países' },
];

/** ¿Una decisión con esta rama y ámbito pasa el filtro? */
export function pasaFiltro(f: string, rama: string, ambito: string): boolean {
  switch (f) {
    case 'A':
    case 'B':
      return rama === f;
    case 'nac':
      return ambito === 'nacional';
    case 'ext':
      return ambito === 'extranjera';
    default:
      return true;
  }
}

/**
 * Conecta un grupo de chips (botones con data-f y aria-pressed) y llama a
 * `alCambiar` con el filtro elegido.
 */
export function conectarChips(grupo: Element, alCambiar: (f: string) => void): void {
  const chips = [...grupo.querySelectorAll<HTMLButtonElement>('button[data-f]')];
  for (const chip of chips) {
    chip.addEventListener('click', () => {
      for (const c of chips) c.setAttribute('aria-pressed', String(c === chip));
      alCambiar(chip.dataset.f ?? 'all');
    });
  }
}
