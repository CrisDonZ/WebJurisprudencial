"""IP del cliente para el límite de peticiones (SEG-01).

La cabecera X-Forwarded-For (XFF) la puede escribir cualquiera. Cada proxy de confianza
AÑADE al final la IP de quien le habló. Por eso:

- con 0 proxies de confianza (local, Docker) se usa la IP del socket y la cabecera se ignora;
- con N proxies (Render = 1) se usa la N-ésima entrada contando desde la DERECHA, que es la
  que escribió el proxy más externo. Las entradas de la izquierda las controla el cliente.

uvicorn debe arrancar con --no-proxy-headers: si reescribe la IP del socket antes de llegar
aquí, este cálculo deja de ser fiable.
"""
from ipaddress import ip_address

from starlette.requests import Request

#: Clave cuando no hay socket (no debería pasar con uvicorn).
SIN_IP = "desconocida"


def _ip_valida(texto: str) -> str | None:
    try:
        return str(ip_address(texto.strip()))
    except ValueError:
        return None


def ip_cliente(request: Request, proxies_de_confianza: int = 0) -> str:
    """IP que no puede elegir el cliente: la del socket o la que añadió el proxy de confianza."""
    socket = request.client.host if request.client else SIN_IP
    if proxies_de_confianza <= 0:
        return socket

    # Varias líneas X-Forwarded-For equivalen a una sola separada por comas (RFC 9110).
    xff = ",".join(request.headers.getlist("x-forwarded-for"))
    partes = [p.strip() for p in xff.split(",") if p.strip()]
    if not partes:
        # El proxy siempre la pone; si falta, no se inventa nada: se usa el socket.
        return socket

    # Si hay menos entradas que proxies, todas las añadieron proxies: la más lejana es la mejor.
    elegida = partes[-proxies_de_confianza] if len(partes) >= proxies_de_confianza else partes[0]
    # Una entrada que no es una IP (basura, "unknown", con puerto) no sirve de clave.
    return _ip_valida(elegida) or socket
