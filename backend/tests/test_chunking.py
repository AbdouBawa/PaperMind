"""Chunking: Schnitt, Rauschen, Rahmen und Kontakt-Chunk, ohne Modell."""

from app.features.search.chunking import chunk_document, prepare_document
from tests.doc_helpers import WordTokenizer, make_letter


def _chunks(doc, max_tokens=512):
    prepare_document(doc)
    return chunk_document(doc, WordTokenizer(max_tokens=max_tokens))


def test_bilder_und_kurzbeschreibung_kommen_nicht_in_chunks():
    chunks = _chunks(make_letter(heading="Bescheid", paragraph="Der Betrag wird gezahlt."))
    assert chunks
    assert all("QR code" not in c.text and "QR code" not in c.embed_text for c in chunks)


def test_tabelle_wird_markdown_und_ueberschrift_steht_im_einbettungstext():
    chunks = _chunks(make_letter(heading="Bescheid", paragraph="Der Betrag wird gezahlt."))
    body = next(c for c in chunks if not c.is_contact)
    assert "| Regelbedarf | 563,00" in body.text and "| Posten" in body.text
    assert body.headings == ["Bescheid"]
    assert body.embed_text.startswith("Bescheid")


def test_fussnote_wird_ein_kontakt_chunk():
    chunks = _chunks(make_letter(heading="Bescheid", paragraph="Text."))
    contact = [c for c in chunks if c.is_contact]
    assert len(contact) == 1
    assert "Öffnungszeiten" in contact[0].text
    # die Fußzeile steht nicht zusätzlich im normalen Fließtext
    assert all("Öffnungszeiten" not in c.text for c in chunks if not c.is_contact)


def test_ohne_kontaktzeilen_kein_kontakt_chunk():
    chunks = _chunks(make_letter(heading="Bescheid", paragraph="Text.", with_footer=False))
    assert not any(c.is_contact for c in chunks)


def test_rahmen_sind_auf_null_bis_eins_normiert():
    chunks = _chunks(make_letter(heading="Bescheid", paragraph="Text."))
    body = next(c for c in chunks if not c.is_contact)
    assert body.pages == [1]
    for left, top, right, bottom in body.boxes[1]:
        assert 0 <= left < right <= 1 and 0 <= top < bottom <= 1
    # Absatz: 100/1000 von links, 200/2000 von oben. Die Überschrift hat keinen eigenen Rahmen im Chunk.
    assert [0.1, 0.1, 0.9, 0.2] in body.boxes[1]


def test_zu_lange_absaetze_werden_geteilt():
    lang = ". ".join(f"Satz Nummer {i} mit einigen Wörtern" for i in range(200)) + "."
    chunks = _chunks(make_letter(heading="Bescheid", paragraph=lang, with_footer=False), max_tokens=64)
    body = [c for c in chunks if not c.is_contact]
    assert len(body) > 3
    assert all(len(c.embed_text.split()) <= 64 for c in body)
