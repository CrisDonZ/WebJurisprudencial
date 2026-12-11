/**
 * Tipos del corpus. Reflejan los esquemas de corpus/schemas/*.schema.json:
 * si cambias un esquema, cambia también el tipo correspondiente.
 */

export type Rama = 'A' | 'B';

export interface Providencia {
  id: string;
  n: number;
  nombre: string;
  detalle: string;
  corporacion: string;
  radicado: string | null;
  /** Fecha ISO (AAAA-MM-DD). */
  fecha: string;
  rama: Rama;
  ambito: 'nacional' | 'extranjera';
  pais: string;
  posicion: string;
  /** Posición en la gráfica: 0 = polo A, 100 = polo B. */
  x: number;
  dominante: boolean;
  hechos: string;
  regla: string;
  referencia: string | null;
}

export interface Norma {
  id: string;
  nombre: string;
  aplica_a: string;
  que_dice: string;
  color: string;
  referencia: string;
}

export interface Hito {
  id: string;
  tipo: 'fundadora' | 'consolidadora' | 'reconceptualizadora' | 'ruptura' | 'dominante';
  titulo: string;
  texto: string;
  providencias: string[];
}

export interface Escalon {
  id: string;
  orden: number;
  nivel: string;
  casos: string;
  /** 0–100: altura relativa del escalón. */
  severidad: number;
  color: string;
  providencias: string[];
}

export type RespuestaJuego = 'existe' | 'inventada' | 'alterada';

export interface CitaJuego {
  id: string;
  cita: string;
  contexto: string;
  respuesta: RespuestaJuego;
  explicacion: string;
  relacionados: string[];
}

export interface Referencia {
  id: string;
  texto: string;
  url?: string;
}

export interface PreguntaSugerida {
  id: string;
  pregunta: string;
}

interface Polo {
  titulo: string;
  texto: string;
}

interface RamaInfo {
  titulo: string;
  corto: string;
  descripcion: string;
}

export interface Linea {
  id: 'linea';
  titulo: string;
  titulo_corto: string;
  subtitulo: string;
  autores: string[];
  docente: string;
  asignatura: string;
  programa: string;
  universidad: string;
  fecha: string;
  metodo: string;
  periodo: { desde: string; hasta: string };
  punto_arquimedico: string;
  problema_juridico: string;
  polos: Record<Rama, Polo>;
  respuesta_actual: Rama;
  ramas: Record<Rama, RamaInfo>;
}

export interface Texto {
  id: string;
  titulo: string;
  fuente: string;
  archivo: string;
  contenido: string;
}

export interface Corpus {
  linea: Linea;
  providencias: Providencia[];
  normas: Norma[];
  hitos: Hito[];
  escalones: Escalon[];
  juego: CitaJuego[];
  referencias: Referencia[];
  sugeridas: PreguntaSugerida[];
  textos: Texto[];
}
