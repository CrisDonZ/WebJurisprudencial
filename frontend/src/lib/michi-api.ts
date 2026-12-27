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

/** Si la API (ya despierta) tarda más que esto en responder, se muestra el error con reintento. */
export const TIEMPO_MAXIMO_MS = 20_000;
/** Máximo de turnos que se envían como historial (el backend rechaza más de 6). */
export const MAX_HISTORIAL = 6;

/*
 * Arranque de la API: en el plan gratuito de Render se apaga tras ~15 min sin tráfico y volver a
 * arrancar tarda cerca de un minuto. Mientras tanto /api/health se queda colgado, falla o da 502/503.
 */
/** Tiempo total para que la API despierte, sumando intentos y pausas. */
const ARRANQUE_MAXIMO_MS = 90_000;
/** Tiempo límite de cada intento. */
const ARRANQUE_INTENTO_MS = 20_000;
/** Último intento, ya pasado el límite: el celular pudo suspender la página mientras la API arrancaba. */
const ARRANQUE_FINAL_MS = 5_000;
/** Pausas entre intentos; la última se repite. */
const ARRANQUE_PAUSAS_MS = [1_000, 2_000, 4_000, 5_000];
/** Pasado este tiempo desde la última respuesta, se comprueba de nuevo que siga despierta. */
const DESPIERTA_VIGENCIA_MS = 10 * 60_000;

const MENSAJES: Record<TipoError, string> = {
  tiempo: 'Estoy tardando más de lo normal en responder.',
  red: 'No pude conectarme con el servidor.',
  limite: 'Muchas preguntas seguidas. Espera un minuto y vuelve a intentarlo.',
  no_disponible: 'Mi motor de respuestas no está disponible en este momento.',
  entrada: 'No pude entender esa pregunta. Revisa que no supere los 600 caracteres.',
  desconocido: 'Algo salió mal al responder.',
};

const urlApi = (apiUrl: string, camino: string) => `${apiUrl.replace(/\/$/, '')}${camino}`;
const esperar = (ms: number) => new Promise<void>((listo) => setTimeout(listo, ms));

/** Hora de la última respuesta de la API; 0 si no hay o si la última petición falló. */
let ultimaRespuesta = 0;
/** Comprobación en curso: quien llegue mientras tanto espera la misma, sin peticiones solapadas. */
let arranque: Promise<boolean> | null = null;

/**
 * Comprueba que la API esté despierta y, si no, la despierta reintentando GET /api/health.
 * Devuelve true en cuanto responde y false si no lo hizo en ARRANQUE_MAXIMO_MS o no hay internet.
 */
export function despertar(apiUrl: string): Promise<boolean> {
  if (Date.now() - ultimaRespuesta < DESPIERTA_VIGENCIA_MS) return Promise.resolve(true);
  arranque ??= intentarDespertar(apiUrl).finally(() => {
    arranque = null;
  });
  return arranque;
}

async function intentarDespertar(apiUrl: string): Promise<boolean> {
  const limite = Date.now() + ARRANQUE_MAXIMO_MS;
  for (let intento = 0; navigator.onLine; intento++) {
    const queda = limite - Date.now();
    const maximo = queda > 0 ? Math.min(ARRANQUE_INTENTO_MS, queda) : ARRANQUE_FINAL_MS;
    if (await responde(apiUrl, maximo)) {
      ultimaRespuesta = Date.now();
      return true;
    }
    if (queda <= 0) return false;
    const pausa = ARRANQUE_PAUSAS_MS[Math.min(intento, ARRANQUE_PAUSAS_MS.length - 1)];
    await esperar(Math.max(0, Math.min(pausa, limite - Date.now())));
  }
  return false;
}

async function responde(apiUrl: string, maximo: number): Promise<boolean> {
  const control = new AbortController();
  const reloj = setTimeout(() => control.abort(), maximo);
  try {
    const r = await fetch(urlApi(apiUrl, '/api/health'), { cache: 'no-store', signal: control.signal });
    return r.ok;
  } catch {
    return false;
  } finally {
    clearTimeout(reloj);
  }
}

/**
 * Espera a que la API esté despierta y envía la pregunta UNA sola vez: cada POST gasta cuota de
 * Gemini, así que nunca se reintenta solo. Los TIEMPO_MAXIMO_MS cuentan desde que está despierta.
 */
export async function preguntarMichi(
  apiUrl: string,
  cuerpo: { pregunta: string; modo: Modo; historial: Turno[] },
): Promise<RespuestaMichi> {
  if (!(await despertar(apiUrl))) {
    const tipo: TipoError = navigator.onLine ? 'tiempo' : 'red';
    throw new ErrorMichi(tipo, MENSAJES[tipo]);
  }
  const control = new AbortController();
  const reloj = setTimeout(() => control.abort(), TIEMPO_MAXIMO_MS);
  let r: Response;
  let datos: RespuestaMichi | undefined;
  try {
    r = await fetch(urlApi(apiUrl, '/api/chat'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...cuerpo, historial: cuerpo.historial.slice(-MAX_HISTORIAL) }),
      signal: control.signal,
    });
    // El cuerpo se lee con el límite de tiempo activo: si se corta a medias, no bloquea el chat.
    if (r.ok) datos = (await r.json()) as RespuestaMichi;
  } catch (e) {
    ultimaRespuesta = 0;
    const nombre = (e as Error).name;
    const tipo: TipoError = nombre === 'AbortError' ? 'tiempo' : nombre === 'SyntaxError' ? 'desconocido' : 'red';
    throw new ErrorMichi(tipo, MENSAJES[tipo]);
  } finally {
    clearTimeout(reloj);
  }
  // Un 5xx puede venir de Render con la API dormida: la próxima pregunta comprueba antes de enviarse.
  ultimaRespuesta = r.status < 500 ? Date.now() : 0;
  if (datos) return datos;
  const tipo: TipoError = r.status === 429 ? 'limite' : r.status === 503 ? 'no_disponible' : r.status === 422 ? 'entrada' : 'desconocido';
  throw new ErrorMichi(tipo, MENSAJES[tipo]);
}
