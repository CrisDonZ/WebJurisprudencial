/**
 * Dónde vive cada fuente del corpus en el sitio (para los enlaces del chat).
 * Los ids son los de corpus/ (ver corpus/README.md).
 */
import type { Fuente } from './michi-api';
import { ruta } from './formato';

export function enlaceFuente(f: Fuente): string {
  switch (f.tipo) {
    case 'providencia':
      return ruta(`/sentencias#${f.id}`); // abre la tarjeta
    case 'norma':
    case 'hito':
      return ruta(`/linea#${f.id}`); // fila de la tabla de normas / término de los hitos
    case 'escalones':
      return ruta('/linea#b7'); // "¿Y en otros países?"
    case 'juego':
      return ruta('/juego');
    default:
      return ruta('/linea'); // datos de la línea y secciones del trabajo escrito
  }
}

/** Etiqueta corta del tipo de fuente. */
export const TIPO_FUENTE: Record<string, string> = {
  providencia: 'Sentencia',
  norma: 'Norma',
  hito: 'Hito',
  escalones: 'Otros países',
  juego: 'Juego',
  linea: 'La línea',
  texto: 'Trabajo escrito',
};
