/**
 * Cliente de la API de Michi Jurídica (se ejecuta en el navegador).
 * Contrato: ver "Contrato de la API" en la documentación y backend/app/schemas.py.
 */

export type Modo = 'normal' | 'facil';

export interface Turno {
  rol: 'user' | 'assistant';
  texto: string;
}

export interface Fuente {
  id: string;
  titulo: string;
  tipo: string;
}

export interface RespuestaMichi {
  respuesta: string;
  fuentes: Fuente[];
  dentro_de_alcance: boolean;
}

export type TipoError = 'tiempo' | 'red' | 'limite' | 'no_disponible' | 'entrada' | 'desconocido';

export class ErrorMichi extends Error {
  tipo: TipoError;
  constructor(tipo: TipoError, mensaje: string) {
    super(mensaje);
    this.tipo = tipo;
  }
}

/** Si la API tarda más que esto, se muestra el mensaje de error con reintento. */
export const TIEMPO_MAXIMO_MS = 20_000;
/** Máximo de turnos que se envían como historial (el backend rechaza más de 6). */
export const MAX_HISTORIAL = 6;

const MENSAJES: Record<TipoError, string> = {
  tiempo: 'Estoy tardando más de lo normal en responder.',
  red: 'No pude conectarme con el servidor.',
  limite: 'Muchas preguntas seguidas. Espera un minuto y vuelve a intentarlo.',
  no_disponible: 'Mi motor de respuestas no está disponible en este momento.',
  entrada: 'No pude entender esa pregunta. Revisa que no supere los 600 caracteres.',
  desconocido: 'Algo salió mal al responder.',
};

export async function preguntarMichi(
  apiUrl: string,
  cuerpo: { pregunta: string; modo: Modo; historial: Turno[] },
): Promise<RespuestaMichi> {
  const control = new AbortController();
  const reloj = setTimeout(() => control.abort(), TIEMPO_MAXIMO_MS);
  let r: Response;
  try {
    r = await fetch(`${apiUrl.replace(/\/$/, '')}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...cuerpo, historial: cuerpo.historial.slice(-MAX_HISTORIAL) }),
      signal: control.signal,
    });
  } catch (e) {
    const tipo: TipoError = (e as Error).name === 'AbortError' ? 'tiempo' : 'red';
    throw new ErrorMichi(tipo, MENSAJES[tipo]);
  } finally {
    clearTimeout(reloj);
  }
  if (r.ok) return (await r.json()) as RespuestaMichi;
  const tipo: TipoError = r.status === 429 ? 'limite' : r.status === 503 ? 'no_disponible' : r.status === 422 ? 'entrada' : 'desconocido';
  throw new ErrorMichi(tipo, MENSAJES[tipo]);
}

/** Despierta la API (en el plan gratuito de Render se apaga si nadie la usa). No espera respuesta. */
export function despertar(apiUrl: string): void {
  fetch(`${apiUrl.replace(/\/$/, '')}/api/health`, { method: 'GET' }).catch(() => {});
}
