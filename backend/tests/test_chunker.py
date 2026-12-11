from collections import Counter

from app.rag.chunker import MAX_PALABRAS


def test_un_fragmento_por_registro_del_corpus(fragmentos):
    tipos = Counter(f.tipo for f in fragmentos)
    assert tipos["providencia"] == 22
    assert tipos["norma"] == 7
    assert tipos["hito"] == 4
    assert tipos["juego"] == 10
    assert tipos["linea"] == 1
    assert tipos["escalones"] == 1
    assert tipos["texto"] >= 15


def test_ids_unicos_y_estables(fragmentos):
    ids = [f.id for f in fragmentos]
    assert len(ids) == len(set(ids))
    assert "prov-19" in ids and "norma-cgp" in ids and "hito-fundadora" in ids


def test_fragmentos_de_texto_no_superan_el_maximo(fragmentos):
    # Margen: el encabezado del fragmento suma unas pocas palabras.
    for f in fragmentos:
        if f.tipo == "texto":
            assert len(f.texto.split()) <= MAX_PALABRAS + 25, f.id


def test_providencia_trae_sus_datos(fragmentos):
    ac739 = next(f for f in fragmentos if f.id == "prov-19")
    assert "AC739-2026" in ac739.texto
    assert "15 SMLMV" in ac739.texto
    assert "13/02/2026" in ac739.texto


def test_no_se_indexa_la_seccion_pendiente_ni_marcas_de_id(fragmentos):
    for f in fragmentos:
        assert "_Pendiente" not in f.texto
        assert "[prov-" not in f.texto, f.id
