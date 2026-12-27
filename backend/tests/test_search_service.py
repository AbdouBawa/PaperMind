"""Suchdienst: Indexieren, Ersetzen, Filter, Fehlerfälle. Ein unechter Embedder ersetzt BGE-M3."""

import hashlib

import numpy as np
import pytest
from sqlalchemy import text

from app.db.session import create_db_engine, create_session_factory, init_db
from app.features.search.service import SearchService, build_match_query, reciprocal_rank_fusion
from tests.doc_helpers import WordTokenizer, make_letter


class FakeEmbedder:
    """Wortsack-Vektoren: gleiche Wörter ergeben ähnliche Vektoren."""

    model_name = "fake-bow"
    fail = False

    def embed(self, texts):
        if self.fail:
            raise RuntimeError("Modell nicht verfügbar")
        out = np.zeros((len(texts), 128), dtype=np.float32)
        for row, value in enumerate(texts):
            for word in value.casefold().split():
                out[row, int(hashlib.sha256(word.encode()).hexdigest(), 16) % 128] += 1.0
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.where(norms == 0, 1, norms)

    def chunk_tokenizer(self):
        return WordTokenizer()


@pytest.fixture
def engine():
    engine = create_db_engine("sqlite://")
    init_db(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def embedder():
    return FakeEmbedder()


@pytest.fixture
def service(engine, embedder):
    return SearchService(create_session_factory(engine), embedder)


def _fts_count(engine, word):
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM chunk_fts WHERE chunk_fts MATCH :w"), {"w": word}).scalar()


def test_suche_findet_den_passenden_brief(service):
    service.index_document(1, make_letter(heading="Bewilligung", paragraph="Die Heizkosten werden monatlich gezahlt."))
    service.index_document(
        2, make_letter(heading="Rechtsbehelf", paragraph="Der Widerspruch ist innerhalb eines Monats einzulegen.")
    )
    hits = service.search("Wie lege ich Widerspruch ein?", limit=3)
    assert hits[0].upload_id == 2
    assert hits[0].pages == [1]
    assert 0 <= hits[0].boxes[1][0][0] < 1


def test_filter_auf_ein_dokument(service):
    service.index_document(1, make_letter(heading="Bewilligung", paragraph="Heizkosten monatlich."))
    service.index_document(2, make_letter(heading="Rechtsbehelf", paragraph="Widerspruch einlegen."))
    hits = service.search("Heizkosten", limit=10, upload_id=2)
    assert hits and {h.upload_id for h in hits} == {2}


def test_neu_indexieren_ersetzt_statt_zu_verdoppeln_auch_im_stichwortindex(service, engine):
    service.index_document(1, make_letter(heading="Alt", paragraph="Sofortzuschlag wird gezahlt."))
    assert _fts_count(engine, "sofortzuschlag") == 1
    service.index_document(1, make_letter(heading="Neu", paragraph="Aufenthaltstitel läuft ab."))
    assert _fts_count(engine, "sofortzuschlag") == 0
    assert _fts_count(engine, "aufenthaltstitel") == 1
    with engine.connect() as connection:
        assert (
            connection.execute(text("SELECT count(*) FROM chunks")).scalar()
            == connection.execute(text("SELECT count(*) FROM chunk_fts")).scalar()
        )


def test_fehler_beim_einbetten_laesst_den_alten_stand(service, engine, embedder):
    service.index_document(1, make_letter(heading="Alt", paragraph="Sofortzuschlag wird gezahlt."))
    embedder.fail = True
    with pytest.raises(RuntimeError):
        service.index_document(1, make_letter(heading="Neu", paragraph="Aufenthaltstitel läuft ab."))
    embedder.fail = False
    assert _fts_count(engine, "sofortzuschlag") == 1
    assert service.search("Sofortzuschlag", upload_id=1)


def test_dokument_loeschen(service, engine):
    service.index_document(1, make_letter(heading="Alt", paragraph="Sofortzuschlag wird gezahlt."))
    service.delete_document(1)
    assert service.search("Sofortzuschlag") == []
    assert _fts_count(engine, "sofortzuschlag") == 0


def test_leere_frage_und_leerer_bestand(service):
    assert service.search("   ") == []
    assert service.search("Heizkosten") == []


@pytest.mark.parametrize("frage", ['§ 48 ? " OR ( ) * ', "NEAR(a b)", "a AND", '"""', "--", "ß"])
def test_sonderzeichen_in_der_frage_brechen_nichts(service, frage):
    service.index_document(1, make_letter(heading="Alt", paragraph="Der Paragraph 48 gilt."))
    service.search(frage)  # darf nicht werfen


def test_stichwortanfrage_ohne_stoppwoerter_und_ohne_rohe_frage():
    query = build_match_query('Wie hoch ist die Kaltmiete? "§ 48"')
    assert '"kaltmiete"*' in query and '"hoch"*' in query and '"48"*' in query
    assert "wie" not in query and "?" not in query
    assert build_match_query("wie ist das?") == ""


def test_stichwortsuche_behaelt_eszett():
    # „ß“ darf nicht zu „ss“ werden, sonst findet die Stichwortsuche „Straße“ nicht
    assert '"straße"*' in build_match_query("Welche Straße?")


class FakeReranker:
    """Bevorzugt Abschnitte, die das Wort ``ziel`` enthalten, und merkt sich, was er bekam."""

    model_name = "fake-reranker"

    def __init__(self, ziel: str) -> None:
        self.ziel = ziel
        self.calls: list[tuple[str, list[str]]] = []

    def score(self, query, texts):
        self.calls.append((query, texts))
        return [1.0 if self.ziel in t.lower() else 0.0 for t in texts]


def test_reranker_ordnet_die_kandidaten_neu(engine, embedder):
    reranker = FakeReranker("widerspruch")
    service = SearchService(create_session_factory(engine), embedder, reranker)
    service.index_document(1, make_letter(heading="Heizkosten", paragraph="Die Heizkosten werden monatlich gezahlt."))
    service.index_document(
        2, make_letter(heading="Rechtsbehelf", paragraph="Der Widerspruch ist innerhalb eines Monats einzulegen.")
    )
    hits = service.search("Heizkosten monatlich", limit=2)
    assert hits[0].upload_id == 2 and hits[0].score == 1.0  # ohne Reranker stünde Upload 1 vorn
    query, texts = reranker.calls[0]
    assert query == "Heizkosten monatlich"
    assert any("Rechtsbehelf" in t for t in texts)  # Eingabe mit Überschrift (embed_text)


def test_ohne_reranker_bleibt_die_reihenfolge(service):
    service.index_document(1, make_letter(heading="Heizkosten", paragraph="Die Heizkosten werden monatlich gezahlt."))
    service.index_document(
        2, make_letter(heading="Rechtsbehelf", paragraph="Der Widerspruch ist innerhalb eines Monats einzulegen.")
    )
    assert service.search("Heizkosten monatlich", limit=2)[0].upload_id == 1


def test_rrf_bevorzugt_treffer_in_beiden_listen():
    assert reciprocal_rank_fusion([1, 2, 3], [3, 4])[0] == 3


def test_dokument_ohne_abschnitte_ersetzt_ohne_fehler(service):
    """Eine leere Seite ergibt keinen Chunk. Das darf das Speichern nicht abbrechen."""
    from docling_core.types.doc import DoclingDocument

    service.index_document(1, make_letter(heading="Rechtsbehelf", paragraph="Der Widerspruch ist einzulegen."))
    assert service.index_document(1, DoclingDocument(name="leer")) == 0
    assert service.search("Widerspruch") == []
