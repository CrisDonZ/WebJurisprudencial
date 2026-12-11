"""El validador con respuestas falsas fabricadas a propósito."""
import pytest

from app.rag.validator import ids_citados, validar
from app.schemas import SalidaModelo


@pytest.fixture
def recuperados(fragmentos):
    por_id = {f.id: f for f in fragmentos}
    return [por_id["prov-19"], por_id["norma-cgp"], por_id["juego-5"]]


def S(respuesta, fuentes, sin=False):
    return SalidaModelo(respuesta=respuesta, fuentes_usadas=fuentes, sin_informacion=sin)


def test_respuesta_correcta_pasa(recuperados):
    v = validar(S("Multa de 15 SMLMV por temeridad (art. 81 del CGP) en el AC739-2026 [prov-19][norma-cgp].", ["prov-19", "norma-cgp"]), recuperados)
    assert v.ok, v.motivo


def test_fuente_no_recuperada_se_rechaza(recuperados):
    v = validar(S("Dato [prov-3].", ["prov-3"]), recuperados)
    assert not v.ok and "prov-3" in v.motivo


def test_id_en_el_texto_no_recuperado_se_rechaza(recuperados):
    v = validar(S("Según [prov-19, prov-8].", ["prov-19"]), recuperados)
    assert not v.ok and "prov-8" in v.motivo


def test_sentencia_inventada_se_rechaza(recuperados):
    v = validar(S("La SU-999 de 2027 confirmó la regla [prov-19].", ["prov-19"]), recuperados)
    assert not v.ok and "SU-999" in v.motivo


def test_radicado_inventado_se_rechaza(recuperados):
    v = validar(S("La STC12345-2027 dijo lo mismo [prov-19].", ["prov-19"]), recuperados)
    assert not v.ok


def test_articulo_inventado_se_rechaza(recuperados):
    v = validar(S("Lo prohíbe el artículo 999 del CGP [norma-cgp].", ["norma-cgp"]), recuperados)
    assert not v.ok and "ART999" in v.motivo


def test_afirma_sin_citar_se_rechaza(recuperados):
    v = validar(S("El abogado fue multado.", []), recuperados)
    assert not v.ok


def test_sin_informacion_sin_fuentes_pasa(recuperados):
    v = validar(S("Eso no está en la línea.", [], sin=True), recuperados)
    assert v.ok


def test_ids_agrupados_en_un_corchete():
    assert ids_citados("x [juego-2, prov-14] y [linea]") == {"juego-2", "prov-14", "linea"}
