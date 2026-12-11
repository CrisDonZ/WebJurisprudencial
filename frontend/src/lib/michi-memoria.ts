/**
 * Memoria del chat de Michi Jurídica en este navegador (localStorage con caducidad).
 *
 * Por qué localStorage y no cookie ni JWT:
 * - Una cookie admite unos 4 KB (el historial con fuentes los supera), viajaría en cada petición
 *   y, como la API está en otro origen, sería de terceros y los navegadores la bloquean.
 * - Un JWT sirve para autenticar, no para guardar el chat; exigiría un almacén de sesiones
 *   en el servidor, y la API no tiene base de datos ni usuarios.
 *
 * Se guardan solo datos (texto del usuario y la respuesta completa de Michi), nunca HTML:
 * al restaurar se repinta con las mismas funciones del chat, sin riesgo de XSS.
 * Todo acceso al almacenamiento va en try/catch: en modo privado o con el almacenamiento
 * bloqueado, el chat sigue funcionando solo en memoria.
 */
import { MAX_HISTORIAL, type RespuestaMichi, type Turno } from './michi-api';

/** Clave versionada: si cambia el formato, se sube la versión y lo antiguo se descarta. */
export const CLAVE_MEMORIA = 'qfr-michi-chat-v1';
/** Minutos de inactividad tras los que se olvida la conversación (cada mensaje nuevo renueva el plazo). */
export const MINUTOS_MEMORIA = 30;
export const CADUCIDAD_MS = MINUTOS_MEMORIA * 60_000;
/** Máximo de mensajes (de usuario y de Michi) que se guardan. */
export const MAX_MENSAJES_GUARDADOS = 30;

export type MensajeGuardado =
  | { rol: 'user'; texto: string }
  | { rol: 'assistant'; respuesta: RespuestaMichi };

export interface Memoria {
  guardado: number;
  expira: number;
  historial: Turno[];
  mensajes: MensajeGuardado[];
}

function almacen(): Storage | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

const esTexto = (v: unknown): v is string => typeof v === 'string';

function esTurno(v: unknown): v is Turno {
  const t = v as Turno;
  return !!t && (t.rol === 'user' || t.rol === 'assistant') && esTexto(t.texto);
}

function esRespuesta(v: unknown): v is RespuestaMichi {
  const r = v as RespuestaMichi;
  return (
    !!r &&
    esTexto(r.respuesta) &&
    Array.isArray(r.fuentes) &&
    r.fuentes.every((f) => !!f && esTexto(f.id) && esTexto(f.titulo) && esTexto(f.tipo))
  );
}

function esMensaje(v: unknown): v is MensajeGuardado {
  const m = v as MensajeGuardado;
  if (!m) return false;
  if (m.rol === 'user') return esTexto(m.texto);
  if (m.rol === 'assistant') return esRespuesta(m.respuesta);
  return false;
}

/** Valida y caduca un valor crudo. Devuelve null si está caducado, corrupto o es de otro formato. */
export function interpretarMemoria(crudo: string | null, ahora = Date.now()): Memoria | null {
  if (!crudo) return null;
  let d: Partial<Memoria>;
  try {
    d = JSON.parse(crudo);
  } catch {
    return null;
  }
  if (
    !d ||
    typeof d !== 'object' ||
    typeof d.guardado !== 'number' ||
    typeof d.expira !== 'number' ||
    !Array.isArray(d.historial) ||
    !Array.isArray(d.mensajes) ||
    !d.historial.every(esTurno) ||
    !d.mensajes.every(esMensaje)
  ) {
    return null;
  }
  if (d.expira <= ahora) return null;
  return {
    guardado: d.guardado,
    expira: d.expira,
    historial: d.historial.slice(-MAX_HISTORIAL),
    mensajes: d.mensajes.slice(-MAX_MENSAJES_GUARDADOS),
  };
}

/** Crea la memoria a guardar, recortada y con el plazo renovado (TTL deslizante). */
export function nuevaMemoria(historial: Turno[], mensajes: MensajeGuardado[], ahora = Date.now()): Memoria {
  return {
    guardado: ahora,
    expira: ahora + CADUCIDAD_MS,
    historial: historial.slice(-MAX_HISTORIAL),
    mensajes: mensajes.slice(-MAX_MENSAJES_GUARDADOS),
  };
}

/** Lee la memoria; si no sirve (caducada, corrupta, otra versión), la borra. */
export function cargarMemoria(): Memoria | null {
  const ls = almacen();
  if (!ls) return null;
  let crudo: string | null = null;
  try {
    crudo = ls.getItem(CLAVE_MEMORIA);
  } catch {
    return null;
  }
  const m = interpretarMemoria(crudo);
  if (!m && crudo !== null) borrarMemoria();
  return m;
}

/** Guarda la conversación. Si el almacenamiento falla (lleno, bloqueado), no pasa nada. */
export function guardarMemoria(historial: Turno[], mensajes: MensajeGuardado[]): void {
  const ls = almacen();
  if (!ls) return;
  try {
    ls.setItem(CLAVE_MEMORIA, JSON.stringify(nuevaMemoria(historial, mensajes)));
  } catch {
    /* Sin almacenamiento: el chat sigue solo en memoria. */
  }
}

export function borrarMemoria(): void {
  const ls = almacen();
  if (!ls) return;
  try {
    ls.removeItem(CLAVE_MEMORIA);
  } catch {
    /* Nada que hacer. */
  }
}
