"""SEG-01: la IP que usa el límite de peticiones no la puede elegir el cliente."""
import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

from app.config import Settings
from app.main import crear_app
from app.red import SIN_IP, ip_cliente

SOCKET = "198.51.100.7"


def _peticion(*xff: str, socket: str | None = SOCKET) -> Request:
    """Request mínima con la IP del socket y cero o más líneas X-Forwarded-For."""
    cabeceras = [(b"x-forwarded-for", v.encode("latin-1")) for v in xff]
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/chat",
        "headers": cabeceras,
        "client": (socket, 50000) if socket else None,
    }
    return Request(scope)


# --- Sin proxies de confianza (local, Docker) -------------------------------------------------

@pytest.mark.parametrize("xff", [(), ("203.0.113.1",), ("203.0.113.1, 203.0.113.2",)])
def test_sin_proxies_se_ignora_xff(xff):
    assert ip_cliente(_peticion(*xff), 0) == SOCKET


def test_sin_socket_hay_clave_fija():
    assert ip_cliente(_peticion("203.0.113.1", socket=None), 0) == SIN_IP


# --- Con 1 proxy (Render) ----------------------------------------------------------------------

def test_un_proxy_usa_la_ultima_entrada():
    # Petición limpia: el proxy de Render añade la IP real del visitante.
    assert ip_cliente(_peticion("203.0.113.50"), 1) == "203.0.113.50"


def test_un_proxy_xff_falsificado_con_varias_ips():
    # El cliente manda «1.1.1.1, 2.2.2.2» y el proxy añade su IP real al final.
    r = _peticion("1.1.1.1, 2.2.2.2, 203.0.113.50")
    assert ip_cliente(r, 1) == "203.0.113.50"


def test_un_proxy_varias_lineas_xff_cuenta_la_ultima():
    # La falsa llega en una línea aparte, antes de la que añade el proxy.
    r = _peticion("10.0.0.1, 10.0.0.2", "203.0.113.50")
    assert ip_cliente(r, 1) == "203.0.113.50"


def test_dos_proxies_usa_la_penultima():
    r = _peticion("1.1.1.1, 203.0.113.50, 172.16.0.9")
    assert ip_cliente(r, 2) == "203.0.113.50"


def test_menos_entradas_que_proxies_usa_la_mas_lejana():
    assert ip_cliente(_peticion("203.0.113.50"), 2) == "203.0.113.50"


def test_ipv6_se_normaliza():
    assert ip_cliente(_peticion("2001:DB8::1"), 1) == "2001:db8::1"


# --- Cabecera vacía o mal formada --------------------------------------------------------------

@pytest.mark.parametrize("xff", [(), ("",), (" , ,",)])
def test_cabecera_vacia_usa_el_socket(xff):
    assert ip_cliente(_peticion(*xff), 1) == SOCKET


@pytest.mark.parametrize("ultima", ["unknown", "no-es-ip", "203.0.113.50:4444", "999.1.1.1", "<script>"])
def test_entrada_mal_formada_usa_el_socket(ultima):
    assert ip_cliente(_peticion(f"203.0.113.9, {ultima}"), 1) == SOCKET


# --- Integración: el límite no se salta rotando X-Forwarded-For --------------------------------

def test_rotar_xff_no_evita_el_429(llm, indice):
    s = Settings(gemini_api_key="falsa", min_score=0.2, rate_limit="10/minute", proxies_de_confianza=0)
    with TestClient(crear_app(s, llm=llm, indice=indice)) as c:
        codigos = [
            c.post(
                "/api/chat",
                json={"pregunta": "receta arepas"},
                headers={"X-Forwarded-For": f"203.0.113.{i}"},
            ).status_code
            for i in range(1, 13)
        ]
    assert codigos[:10] == [200] * 10
    assert codigos[10:] == [429, 429]


def test_con_un_proxy_cada_visitante_tiene_su_cupo(llm, indice):
    # Detrás del proxy, dos visitantes distintos (última entrada) no comparten el límite,
    # y uno no puede cambiar de cupo cambiando la primera entrada.
    s = Settings(gemini_api_key="falsa", min_score=0.2, rate_limit="2/minute", proxies_de_confianza=1)
    with TestClient(crear_app(s, llm=llm, indice=indice)) as c:
        def pedir(xff: str) -> int:
            return c.post("/api/chat", json={"pregunta": "receta arepas"}, headers={"X-Forwarded-For": xff}).status_code

        a = [pedir(f"10.0.0.{i}, 203.0.113.1") for i in range(3)]
        b = pedir("203.0.113.2")
    assert a == [200, 200, 429]
    assert b == 200
