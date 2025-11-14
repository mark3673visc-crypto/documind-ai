import pytest

from app.core.errors import AppError
from app.services.ingestion import PageText, chunk_pages, extract_pages, normalize_text
from tests.conftest import make_pdf


def test_extract_preserves_page_numbers(configure):
    configure()
    data = make_pdf(["Alpha clause about payment terms.", "Beta clause about termination."])
    pages = extract_pages(data)
    assert [p.page_number for p in pages] == [1, 2]
    assert "Alpha" in pages[0].text
    assert "termination" in pages[1].text


def test_rejects_non_pdf(configure):
    configure()
    with pytest.raises(AppError) as exc:
        extract_pages(b"hello, not a pdf")
    assert exc.value.code == "invalid_file"


def test_rejects_corrupt_pdf(configure):
    configure()
    with pytest.raises(AppError) as exc:
        extract_pages(b"%PDF-1.4\n garbage without structure")
    assert exc.value.code == "invalid_file"


def test_scanned_pdf_without_text_requires_ocr(configure):
    configure()
    with pytest.raises(AppError) as exc:
        extract_pages(make_pdf(["", ""]))
    assert exc.value.code == "no_text"
    assert "OCR" in exc.value.message


def test_page_limit(configure):
    configure()
    with pytest.raises(AppError) as exc:
        extract_pages(make_pdf(["page text one"] * 3), max_pages=2)
    assert exc.value.code == "too_many_pages"


def test_normalize_text_joins_hyphenation_and_spaces():
    assert (
        normalize_text("termi-\nnation   notice \n\n\n\nperiod") == "termination notice\n\nperiod"
    )


def test_chunks_keep_page_metadata_and_bounds(configure):
    configure()
    words = [f"w{i}" for i in range(1000)]
    pages = [PageText(1, " ".join(words)), PageText(2, "short page"), PageText(3, "")]
    chunks = chunk_pages(pages, chunk_tokens=100, overlap_tokens=20)  # 75 words, 15 overlap

    assert all(len(c.content.split()) <= 75 for c in chunks)
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    page_one = [c for c in chunks if c.page_number == 1]
    # Consecutive chunks overlap by 15 words and together cover the whole page.
    assert page_one[0].content.split()[-15:] == page_one[1].content.split()[:15]
    assert page_one[-1].content.split()[-1] == "w999"
    assert chunks[-1].page_number == 2 and chunks[-1].content == "short page"
    assert not any(c.page_number == 3 for c in chunks)
