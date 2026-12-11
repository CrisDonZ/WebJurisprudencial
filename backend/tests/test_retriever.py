from app.rag.retriever import recuperar


def _rec(llm, indice, pregunta, min_score=0.2, top_k=6):
    return recuperar(indice, llm.embed([pregunta], "RETRIEVAL_QUERY")[0], pregunta, top_k, min_score)


def test_devuelve_top_k(llm, indice):
    r = _rec(llm, indice, "¿Qué decidió la Corte Constitucional sobre el uso de ChatGPT en la tutela de Cartagena?")
    assert len(r.fragmentos) == 6
    assert r.puntajes == sorted(r.puntajes, reverse=True)


def test_umbral_deja_fuera_lo_que_no_se_parece(llm, indice):
    r = _rec(llm, indice, "receta arepas queso mantequilla", min_score=0.2)
    assert not r.dentro_de_alcance
    assert not r.codigo_exacto


def test_codigo_exacto_va_primero_aunque_el_umbral_no_alcance(llm, indice):
    # Umbral imposible: solo entra por el código exacto.
    r = _rec(llm, indice, "AC739-2026", min_score=0.99)
    assert r.codigo_exacto and r.dentro_de_alcance
    assert "AC739-2026" in r.fragmentos[0].texto
    assert r.puntajes[0] == 1.0


def test_codigo_que_no_existe_no_cuenta_como_exacto(llm, indice):
    r = _rec(llm, indice, "SU-999 de 2027", min_score=0.99)
    assert not r.codigo_exacto
    assert not r.dentro_de_alcance
