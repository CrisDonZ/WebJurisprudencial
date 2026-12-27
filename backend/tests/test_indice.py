"""El índice versionado (data/index.json) tiene que corresponder al corpus actual."""
import json

from app.config import Settings
from app.rag.chunker import construir_fragmentos
from app.rag.indice import Indice
from app.rag.ingest import _huella


def test_indice_al_dia_con_el_corpus():
    s = Settings(_env_file=None)
    datos = json.loads(s.index_path.read_text(encoding="utf-8"))
    en_indice = {f["id"]: f["huella"] for f in datos["fragmentos"]}
    en_corpus = {f.id: _huella(s, f.titulo, f.texto) for f in construir_fragmentos(s.corpus_dir)}

    distintos = sorted(i for i in en_indice.keys() | en_corpus.keys() if en_indice.get(i) != en_corpus.get(i))
    assert not distintos, f"Índice desactualizado: corre `python -m app.rag.ingest` en backend/. Fragmentos: {distintos}"


def test_vectores_del_indice_tienen_la_dimension_configurada():
    s = Settings(_env_file=None)
    indice = Indice.cargar(s.index_path)
    assert indice.vectores.shape == (len(indice), s.embed_dim)
