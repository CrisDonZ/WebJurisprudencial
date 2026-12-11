import pytest

from app.rag.codigos import codigos_de_busqueda, extraer_codigos


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("¿Qué multa recibió el abogado en el AC739-2026?", {"AC739-2026"}),
        ("la STP21973-2025 y la STC17832-2025", {"STP21973-2025", "STC17832-2025"}),
        ("¿Qué dijo la SP414-2023?", {"SP414-2023"}),
        ("ac 739‑2026", {"AC739-2026"}),  # minúsculas, espacio y guion no estándar
        ("Sentencia T-323 de 2024", {"T-323"}),
        ("las T-384/19 y T-212/16", {"T-384", "T-212"}),
        ("Acuerdo PCSJA24-12243", {"PCSJA24-12243"}),
        ("Rol N.° 23.322-2025", {"23.322-2025"}),
    ],
)
def test_extrae_codigos(texto, esperado):
    assert esperado <= extraer_codigos(texto)


def test_leyes_y_articulos():
    c = extraer_codigos("Ley 1123 de 2007, art. 33 núm. 10, artículo 81 del CGP")
    assert {"LEY1123", "ART33", "ART81"} <= c


def test_radicado_largo_incluye_su_version_corta():
    c = extraer_codigos("Rad. 13001-41-05-004-2022-00459-01")
    assert "2022-00459-01" in c


def test_busqueda_ignora_articulos_sueltos():
    assert codigos_de_busqueda("¿qué dice el artículo 33?") == set()


def test_sin_codigos():
    assert extraer_codigos("¿Quién ganó el mundial de fútbol?") == set()
