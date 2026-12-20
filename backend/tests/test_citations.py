import pytest

from core.schema import CitationIntegrityError
from llm.citations import normalize_citations, select_cited_sources
from llm.full_corpus_prompt import INSUFFICIENT_ANSWER
from llm.openai_tokenizer import load_openai_tokenizer
from retrieval.full_corpus_context import FullCorpusContextBuilder


def packed_sources(full_corpus_documents):
    return FullCorpusContextBuilder(load_openai_tokenizer()).build(
        "Giá vé Đại Nội thế nào?", full_corpus_documents
    ).sources


def test_citations_select_only_referenced_real_sources(full_corpus_documents):
    sources = packed_sources(full_corpus_documents)
    answer = "Thông tin được nêu trong nguồn thứ nhất [1]."
    selected = select_cited_sources(answer, sources)
    assert [source.id for source in selected] == [1]


def test_repeated_citation_produces_one_source(full_corpus_documents):
    sources = packed_sources(full_corpus_documents)
    selected = select_cited_sources("Ý thứ nhất [1]. Ý thứ hai [1].", sources)
    assert [source.id for source in selected] == [1]


@pytest.mark.parametrize("answer", ["Không có marker.", "Marker sai [99]."])
def test_invalid_citation_is_rejected(answer, full_corpus_documents):
    with pytest.raises(CitationIntegrityError):
        select_cited_sources(answer, packed_sources(full_corpus_documents))


def test_exact_fallback_is_the_only_zero_source_answer(full_corpus_documents):
    sources = packed_sources(full_corpus_documents)
    assert select_cited_sources(INSUFFICIENT_ANSWER, sources) == ()
    with pytest.raises(CitationIntegrityError):
        select_cited_sources(f"{INSUFFICIENT_ANSWER} [1]", sources)


@pytest.mark.parametrize(
    "answer, expected_ids",
    [
        ("Thông tin từ nguồn hai [Nguồn 2].", [2]),
        ("Ý thứ nhất [1]. Ý thứ hai [Nguồn 2].", [1, 2]),
        ("Viết thường [nguồn 1], viết hoa [ NGUỒN  2 ].", [1, 2]),
    ],
)
def test_nguon_label_citation_is_accepted(answer, expected_ids, full_corpus_documents):
    # Context gắn nhãn "[Nguồn n]" nên model có lúc trích theo dạng đó (C-09).
    selected = select_cited_sources(answer, packed_sources(full_corpus_documents))
    assert [source.id for source in selected] == expected_ids


def test_nguon_label_keeps_unknown_and_fallback_rules(full_corpus_documents):
    sources = packed_sources(full_corpus_documents)
    with pytest.raises(CitationIntegrityError):
        select_cited_sources("Marker sai [Nguồn 99].", sources)
    with pytest.raises(CitationIntegrityError):
        select_cited_sources(f"{INSUFFICIENT_ANSWER} [Nguồn 1]", sources)


def test_normalize_citations_rewrites_only_citation_markers():
    assert normalize_citations("Ý một [Nguồn 2], ý hai [1], ý ba [ nguồn 3 ].") == "Ý một [2], ý hai [1], ý ba [3]."
    assert normalize_citations("Nguồn tham khảo [Nguồn] không có số.") == "Nguồn tham khảo [Nguồn] không có số."
    assert normalize_citations(INSUFFICIENT_ANSWER) == INSUFFICIENT_ANSWER


def test_qa390_f05_mixed_turn_personal_ack_exempt_only_with_cited_sentence(full_corpus_documents):
    """M0_01/M2_01/M3_01: miễn trừ câu mở đầu xác nhận lời dặn cá nhân CHỈ khi còn >= 1 câu khác mang [n]."""
    from llm.citations import check_sentence_citations, citefix_answer

    sources = packed_sources(full_corpus_documents)
    mixed = "Mình đã ghi nhận nhóm có 4 người và cả nhóm không ăn hải sản. Đại Nội Huế mở cửa hằng ngày [1]."
    cc = check_sentence_citations(mixed)
    assert cc["passed"] is True and cc["missing_count"] == 0
    assert any(item["reason"] == "personal_ack" for item in cc["exempted"])
    cf = citefix_answer(mixed, sources)
    assert cf["changed"] is False and cf["text"] == mixed

    # Âm tính chặt: câu xác nhận đứng MỘT MÌNH không có câu [n] nào khác -> KHÔNG miễn trừ!
    solo_ack = "Mình đã ghi nhận nhóm có 4 người và cả nhóm không ăn hải sản."
    cc_solo = check_sentence_citations(solo_ack)
    assert cc_solo["passed"] is False and cc_solo["missing_count"] == 1
    with pytest.raises(CitationIntegrityError):
        select_cited_sources(solo_ack, sources)

    # Âm tính chặt: câu ở giữa/cuối không phải mở đầu -> KHÔNG miễn trừ!
    non_opening = "Đại Nội Huế mở cửa hằng ngày [1]. Đã ghi nhận giá vé miễn phí cho trẻ em."
    cc_mid = check_sentence_citations(non_opening)
    assert cc_mid["passed"] is False and cc_mid["missing_count"] == 1

    # Âm tính chặt (G2-01): câu mở đầu nhồi dữ kiện du lịch (giá vé / giờ mở cửa / km / địa chỉ) -> KHÔNG miễn trừ!
    sneaky = (
        "Mình đã ghi nhận nhóm 4 người, giá vé Đại Nội là 999.000đ mở cửa lúc 5h sáng. "
        "Chùa Thiên Mụ nằm bên sông Hương [1]."
    )
    cc_sneaky = check_sentence_citations(sneaky)
    assert cc_sneaky["passed"] is False and cc_sneaky["missing_count"] == 1
