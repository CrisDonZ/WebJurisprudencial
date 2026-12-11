/**
 * Revelado al hacer scroll (como designcrafter.co). Observa los elementos con
 * [data-revelar] y les pone la clase .revelado cuando entran en la ventana; la
 * animación vive en global.css (@keyframes entrar-arriba).
 *
 * Escalonado: los que entran en la misma tanda (una fila de tarjetas, o varios
 * bloques visibles al cargar) se ordenan de arriba abajo y de izquierda a
 * derecha y cada uno espera 120 ms más que el anterior (tope de 600 ms).
 *
 * Elementos que se ocultan con [hidden] (filtros) no cruzan la ventana; cuando
 * vuelven a mostrarse el observador los ve entrar y los revela. La función que
 * devuelve revela un elemento al instante (por ejemplo, al saltar a una tarjeta
 * desde un ancla).
 */
const PASO = 120;
const TOPE = 600;

export function revelar(elementos: Iterable<HTMLElement>): (el: HTMLElement) => void {
  const lista = [...elementos];
  const sinMovimiento = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const marcar = (el: HTMLElement, retraso = 0) => {
    el.style.setProperty('--retraso', `${retraso}ms`);
    el.classList.add('revelado');
  };
  if (sinMovimiento || !('IntersectionObserver' in window)) {
    lista.forEach((el) => marcar(el));
    return (el) => marcar(el);
  }

  const obs = new IntersectionObserver(
    (entradas) => {
      const nuevas = entradas
        .filter((e) => e.isIntersecting)
        .map((e) => ({ el: e.target as HTMLElement, r: e.boundingClientRect }))
        .sort((a, b) => Math.round(a.r.top - b.r.top) || a.r.left - b.r.left);
      nuevas.forEach(({ el }, i) => {
        marcar(el, Math.min(i * PASO, TOPE));
        obs.unobserve(el);
      });
    },
    { rootMargin: '0px 0px -10% 0px' },
  );
  lista.forEach((el) => obs.observe(el));
  // Revelado inmediato y sin animación: el translate de la entrada movería la
  // tarjeta mientras scrollIntoView la coloca (anclas /sentencias#prov-N).
  return (el) => {
    obs.unobserve(el);
    el.style.animation = 'none';
    marcar(el);
  };
}
