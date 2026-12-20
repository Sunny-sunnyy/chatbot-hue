"""Đợt 9 Nhịp 2b: kiểm bộ nhận diện 0 USD, trích tham số, luồng SSE `lap_lich_nhap`, nháp 1 lượt và đối chứng CanonicalItinerary (0 USD)."""
import asyncio
import copy
import dataclasses
import datetime as dt
import json
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from api.conversations import ConversationStore
from api.routes import chat as r_chat
from core.schema import GenerationError, RetrievedDocument
from core.settings_loader import load_settings
from llm import planning_service
from llm import itinerary_v2 as lt2
from llm.assistant import AnswerTrace, AssistantFlags, answer_turn
from llm.clarify_form import TruongInput, loi_v2
from llm.freeform_planning import (
    LapLichTuDoOutput,
    chuan_hoa_nhap,
    co_the_lap_lich,
    doc_so_ngay_tiep,
)
from test_itinerary_v2 import V2
from test_schedule_edit import _lich


def _doc(i: int = 1, title: str = "Đại Nội Huế", rel: str = "travel/places/dai_noi.md") -> RetrievedDocument:
    return RetrievedDocument(
        id=f"c{i}",
        score=0.9,
        text="Đại Nội Huế mở cửa hằng ngày đón khách tham quan.",
        metadata={"title": title, "heading_path": ("Tổng quan",), "relative_path": rel},
    )


class _FakeRetrieval:
    def search(self, query: str, **kw):
        return SimpleNamespace(documents=[_doc()], trace=SimpleNamespace(timings_ms={"dense_ms": 1.0}))

    def lay_doan(self, ids):
        return {}


class _FakeContextBuilder:
    def build(self, query, docs, today=None, instructions=None, history=(), **kw):
        from retrieval.full_corpus_context import PackedContext, PackedSource

        if not docs:
            return PackedContext(text=kw.get("prior_context", ""), sources=(), input_tokens=20, document_ids=())
        meta = docs[0].metadata
        src = PackedSource(
            id=1,
            title=meta["title"],
            heading_path=tuple(meta["heading_path"]),
            excerpts=(docs[0].text,),
            source=meta["relative_path"],
        )
        return PackedContext(text=f"[Nguồn 1]\n{docs[0].text}", sources=(src,), input_tokens=50, document_ids=(docs[0].id,))


def _gen_text(text: str):
    from llm.generator_openai_full_corpus import GeneratedText

    return GeneratedText(text=text, response_id=None, model="fake", input_tokens=10, output_tokens=10, total_tokens=20, latency_ms=1)


def _flags(*, lap_lich_tu_do: bool = True, sua_lich_v2: bool = False) -> AssistantFlags:
    return AssistantFlags(
        router=True,
        lich_trinh_bieu_mau=True,
        bang_lich=V2.bang_lich,
        len_ke_hoach_v2=True,
        len_ke_hoach_o_hien=V2.len_ke_hoach_o_hien,
        bang_lich_v2=V2.bang_lich_v2,
        luu_tru_lich=V2.luu_tru_lich,
        luu_tru_bang=V2.luu_tru_bang,
        quan_lich=V2.quan_lich,
        quan_bang=V2.quan_bang,
        quan_toa_do=V2.quan_toa_do,
        lap_lich_tu_do=lap_lich_tu_do,
        sua_lich_v2=sua_lich_v2,
    )


def _app_with_flags(flags: AssistantFlags, generator) -> FastAPI:
    app = FastAPI()
    app.include_router(r_chat.router)
    app.state.assistant_flags = flags
    app.state.conversations = ConversationStore(len, keep_answers=False, chi_dap_lien_truoc=True)
    app.state.retrieval_ready = True
    app.state.generator_ready = True
    app.state.retrieval_service = _FakeRetrieval()
    app.state.context_builder = _FakeContextBuilder()
    app.state.generator = generator
    app.state.feedback_turns = None
    app.state.cache_tra_loi = None
    return app


def _parse_sse(raw: str) -> list[tuple[str, dict]]:
    events = []
    for block in raw.strip().split("\n\n"):
        if not block.strip():
            continue
        name, data = None, None
        for line in block.splitlines():
            if line.startswith("event: "):
                name = line[7:].strip()
            elif line.startswith("data: "):
                data = json.loads(line[6:])
        if name is not None:
            events.append((name, data))
    return events


def test_settings_yaml_and_default_flags_lap_lich_tu_do():
    settings = load_settings()
    assert settings["assistant"]["lap_lich_tu_do"] is True
    assert AssistantFlags().lap_lich_tu_do is False
    assert AssistantFlags.from_settings(settings).lap_lich_tu_do is True
    with pytest.raises(ValueError, match="len_ke_hoach_v2"):
        AssistantFlags(lap_lich_tu_do=True, len_ke_hoach_v2=False)


NEGATIVE_AND_TRAP_QUERIES = [
    # TN01..TN07 & bẫy câu chữ "lịch"
    "Lịch sử chùa Thiên Mụ như thế nào?",
    "Lập lịch hẹn gặp hướng dẫn viên ở Huế",
    "Gợi ý lịch trình tham quan Đại Nội trong 2 tiếng",
    "Lên lịch của bảo tàng Mỹ thuật Huế ngày mai",
    "Lập lịch phát sóng festival Huế trên truyền hình",
    "Lập kế hoạch chi tiết tour Đại Nội trong 90 phút",
    "Lịch trình 3 ngày này ổn không?",
    "Mình tự lên lịch như vậy hợp lý không?",
    "Tạo lịch đi Huế 3 ngày hết bao nhiêu tiền?",
    "Lên lịch chiếu phim ở Huế cuối tuần",
    "Lập lịch công bố giải chạy Huế",
    # Câu ghép hỏi dữ kiện
    "Lên lịch đi Huế 3 ngày, Đại Nội mở cửa mấy giờ và giá vé bao nhiêu?",
    "Lập lịch Huế 2 ngày và cho biết chùa Thiên Mụ ở đâu",
    "Lên lịch đi Huế 2 ngày, Chùa Thiên Mụ có thu vé không?",
    "Đại Nội có mở cửa thứ hai không và lên lịch Huế 2 ngày",
    "Tạo lịch đi Huế cuối tuần, giá vé Lăng Tự Đức bao nhiêu?",
    # Địa danh ngoài Huế
    "Lên lịch đi Đà Nẵng 3 ngày",
    "Lập kế hoạch du lịch Hội An cuối tuần",
    "Lên lịch đi Huế và Đà Nẵng 4 ngày",
    "Tư vấn lịch trình đi Đà Lạt 3 ngày",
    "Gợi ý lịch đi Hà Nội - Hạ Long 2 ngày",
    "Lập lịch đi Phú Quốc cho 2 người lớn",
    # Câu hỏi thường / không phải tạo lịch
    "Đại Nội mở cửa mấy giờ?",
    "Đặt giúp mình phòng khách sạn gần sông Hương",
    "Bún bò Huế ăn ở đâu ngon?",
]


@pytest.mark.parametrize("query", NEGATIVE_AND_TRAP_QUERIES)
def test_co_the_lap_lich_rejects_negative_traps_and_out_of_hue(query: str):
    assert co_the_lap_lich(query) is False


@pytest.mark.parametrize(
    "query",
    [
        "Lên lịch đi Huế 3 ngày",
        "Lên giúp mình 1 lịch trình Huế",
        "Lập kế hoạch du lịch Huế cuối tuần này với con nhỏ",
        "Bạn có thể lên lịch giúp mình đi Huế 3 ngày không?",
        "Từ Hà Nội vào Huế, lên lịch giúp mình 3 ngày",
        "Từ Sài Gòn bay vào Huế, xếp giúp mình 1 lịch trình 4 ngày",
        "Gợi ý lịch đi Lăng Cô và Bạch Mã 2 ngày",
        "Lên\u200b lịch đi Huế\U000e0061 2 ngày",
    ],
)
def test_co_the_lap_lich_accepts_valid_hue_requests(query: str):
    assert co_the_lap_lich(query) is True


def test_missing_days_emits_thieu_ngay_and_never_commits_or_fabricates_days():
    calls = []

    class _FakeGen:
        provider = "openai"

        async def trich_lap_lich_tu_do(self, query, today=None, call_log=None):
            calls.append(query)
            return LapLichTuDoOutput(
                intent="tao_lich",
                so_ngay=None,
                nguoi_lon=None,
                tre_em=1,
                so_thich=["am_thuc", "di_tich", "thien_nhien"],  # thử vượt quá 2 sở thích
                ngay_di="2020-01-01",  # ngày quá khứ -> phải bị code loại
            )

    app = _app_with_flags(_flags(lap_lich_tu_do=True), _FakeGen())
    with TestClient(app) as client:
        resp = client.post("/api/chat/stream", json={"query": "Lên giúp mình 1 lịch trình Huế cho gia đình có em bé"})
        assert resp.status_code == 200
        events = _parse_sse(resp.text)
        cid = resp.cookies.get(r_chat.CONVERSATION_COOKIE)

    assert len(calls) == 1
    names = [n for n, _ in events]
    assert "lap_lich_nhap" in names
    assert "lich_khung" not in names and "lich_trinh" not in names
    assert names[-1] == "done"

    nhap = dict(events)["lap_lich_nhap"]
    assert len(nhap["ma_nhap"]) == 12
    assert int(nhap["ma_nhap"], 16) >= 0
    assert nhap["trang_thai"] == "thieu_ngay"
    assert nhap["cau_hoi"] == "Bạn muốn đi Huế mấy ngày? (từ 1 đến 7 ngày)"
    assert nhap["co_lich_cu"] is False
    assert nhap["rev_lich_cu"] is None
    assert [c["so_ngay"] for c in nhap["lua_chon_ngay"]] == ["1", "2", "3", "4", "5", "6", "7"]
    assert "so_ngay" not in nhap["truong"]  # KHÔNG tự bịa số ngày
    assert "nguoi_lon" not in nhap["truong"]  # KHÔNG tự điền ngầm khi chưa nêu
    assert nhap["truong"]["tre_em"] == 1
    assert "kieu_di" not in nhap["truong"]  # KHÔNG tự điền ngầm nhịp đi
    assert nhap["truong"]["so_thich"] == ["am_thuc", "di_tich", "thien_nhien"]
    assert "ngay_di" not in nhap["truong"]  # ngày quá khứ bị loại
    assert app.state.conversations.get_itinerary(cid) is None  # 0 commit lịch


def test_follow_up_days_text_completes_draft_and_unrelated_turn_clears_it():
    calls = []

    class _FakeGen:
        provider = "openai"

        async def trich_lap_lich_tu_do(self, query, today=None, call_log=None):
            calls.append(("trich", query))
            return LapLichTuDoOutput(intent="tao_lich", so_ngay=None, nguoi_lon=2, so_thich=["di_tich"])

        async def route(self, query, call_log, history=()):
            calls.append(("route", query))
            return "tro_ly_hue"

        async def generate_answer(self, query, context, today=None, call_log=None, history=(), **kw):
            return _gen_text("Đại Nội Huế mở cửa hằng ngày [1].")

        def start_answer_stream(self, query, context, today=None, history=(), **kw):
            raise AssertionError("Not expected here")

    assert doc_so_ngay_tiep("3 ngày") == "3"
    assert doc_so_ngay_tiep("mình đi 4 ngày nhé") == "4"
    assert doc_so_ngay_tiep("6 ngày") == "6"
    assert doc_so_ngay_tiep("8 ngày") is None
    assert doc_so_ngay_tiep("Đại Nội mở cửa mấy giờ?") is None

    app = _app_with_flags(_flags(lap_lich_tu_do=True), _FakeGen())
    with TestClient(app) as client:
        r1 = client.post("/api/chat/stream", json={"query": "Lên lịch đi Huế giúp mình"})
        assert dict(_parse_sse(r1.text))["lap_lich_nhap"]["trang_thai"] == "thieu_ngay"
        assert len(calls) == 1

        # Lượt kế gõ "3 ngày" -> ghép vào nháp ở 0 USD (không gọi thêm model)
        r2 = client.post("/api/chat/stream", json={"query": "3 ngày"})
        ev2 = dict(_parse_sse(r2.text))
        assert len(calls) == 1
        nhap2 = ev2["lap_lich_nhap"]
        assert nhap2["trang_thai"] == "san_sang"
        assert nhap2["cau_hoi"] == ""
        assert nhap2["lua_chon_ngay"] == []
        assert nhap2["truong"]["so_ngay"] == "3"
        assert nhap2["truong"]["so_thich"] == ["di_tich"]
        assert "3 ngày" in nhap2["tom_tat"]

    # Nháp sống đúng 1 lượt: xen câu hỏi thường thì nháp bị xoá, lượt sau "3 ngày" không nhận nháp cũ nữa
    app2 = _app_with_flags(_flags(lap_lich_tu_do=True), _FakeGen())
    with TestClient(app2) as client2:
        r_a = client2.post("/api/chat", json={"query": "Lên lịch đi Huế giúp mình"})
        assert r_a.json()["lap_lich_nhap"]["trang_thai"] == "thieu_ngay"
        r_b = client2.post("/api/chat", json={"query": "Đại Nội mở cửa mấy giờ?"})
        assert r_b.json()["lap_lich_nhap"] is None
        assert "Đại Nội" in r_b.json()["answer"]
        r_c = client2.post("/api/chat", json={"query": "3 ngày"})
        assert r_c.json()["lap_lich_nhap"] is None


def test_ngoai_nhanh_and_error_fall_back_to_normal_qa():
    class _FakeGen:
        provider = "openai"

        def __init__(self, fail: bool = False):
            self.fail = fail

        async def trich_lap_lich_tu_do(self, query, today=None, call_log=None):
            if self.fail:
                raise GenerationError("timeout")
            return LapLichTuDoOutput(intent="ngoai_nhanh")

        async def route(self, query, call_log, history=()):
            return "tro_ly_hue"

        async def generate_answer(self, query, context, today=None, call_log=None, history=(), **kw):
            return _gen_text("Thông tin Đại Nội Huế [1].")

    for fail in (False, True):
        trace = AnswerTrace()
        asyncio.run(answer_turn("Lên lịch đi Huế cuối tuần", _FakeRetrieval(), _FakeContextBuilder(), _FakeGen(fail), trace, _flags(lap_lich_tu_do=True)))
        assert trace.lap_lich_nhap is None
        assert trace.fixed_outcome is None
        assert "Đại Nội Huế" in trace.answer


def test_existing_schedule_prioritizes_sua_lich_unless_tao_lich_moi():
    trich_calls = []

    class _FakeGen:
        provider = "openai"

        async def trich_lap_lich_tu_do(self, query, today=None, call_log=None):
            trich_calls.append(query)
            return LapLichTuDoOutput(intent="tao_lich", so_ngay="2")

        async def hieu_sua(self, prompt, call_log, **kw):
            return []

        async def route(self, query, call_log, history=()):
            return "tro_ly_hue"

        def start_answer_stream(self, query, context, today=None, history=(), **kw):
            raise AssertionError("Should not stream answer here")

    app = _app_with_flags(_flags(lap_lich_tu_do=True, sua_lich_v2=True), _FakeGen())
    _, luu_cu = _lich(ngay=dt.date(2026, 12, 10))
    cid = app.state.conversations.ensure(None)
    rev_cu = app.state.conversations.save_itinerary(cid, copy.deepcopy(luu_cu))

    # Không có cụm "tạo lịch mới" -> ưu tiên sua_lich_v2, không gọi trich_lap_lich_tu_do
    assert co_the_lap_lich("Lên lịch thêm chùa Từ Hiếu", co_lich_cu=True) is False
    assert co_the_lap_lich("Tạo lịch mới đi Huế 2 ngày", co_lich_cu=True) is True

    with TestClient(app) as client:
        client.cookies.set(r_chat.CONVERSATION_COOKIE, cid)
        resp = client.post("/api/chat/stream", json={"query": "Tạo lịch mới đi Huế 2 ngày giúp mình"})
        assert resp.status_code == 200
        nhap = dict(_parse_sse(resp.text))["lap_lich_nhap"]

    assert len(trich_calls) == 1
    assert nhap["trang_thai"] == "san_sang"
    assert nhap["co_lich_cu"] is True
    assert nhap["rev_lich_cu"] == rev_cu
    # Vẫn giữ nguyên lịch cũ trong store cho tới khi người dùng bấm "Xếp lịch"
    assert app.state.conversations.get_itinerary_rev(cid) == rev_cu


def test_flag_off_keeps_legacy_behavior():
    trich_calls = []

    class _FakeGen:
        provider = "openai"

        async def trich_lap_lich_tu_do(self, *a, **kw):
            trich_calls.append(a)
            return LapLichTuDoOutput(intent="tao_lich", so_ngay="3")

        async def route(self, query, call_log, history=()):
            return "tro_ly_hue"

        async def generate_answer(self, query, context, today=None, call_log=None, history=(), **kw):
            return _gen_text("Bạn có thể dùng trang Lên kế hoạch [1].")

    trace = AnswerTrace()
    asyncio.run(answer_turn("Lên lịch đi Huế 3 ngày", _FakeRetrieval(), _FakeContextBuilder(), _FakeGen(), trace, _flags(lap_lich_tu_do=False)))
    assert trich_calls == []
    assert trace.lap_lich_nhap is None
    assert trace.fixed_outcome is None


def test_parity_truong_matches_form_canonical_itinerary():
    out = LapLichTuDoOutput(intent="tao_lich", so_ngay="2", nguoi_lon=2, tre_em=1, so_thich=["di_tich"], ngan_sach="vua")
    nhap = chuan_hoa_nhap(out, so_thich_hien=V2.so_thich_hien)
    assert nhap is not None and nhap["trang_thai"] == "san_sang"
    truong_tu_do = nhap["truong"]

    # Kiểm qua đúng cổng validation của /api/chat/stream (bieu_mau=True)
    parsed = TruongInput.model_validate(truong_tu_do)
    assert loi_v2(parsed, dt.date.today(), V2.so_thich_hien) is None

    truong_form = {"so_ngay": "2", "nguoi_lon": 2, "tre_em": 1, "kieu_di": "nhe_nhang", "so_thich": ["di_tich"], "ngan_sach": "vua"}
    assert truong_tu_do == truong_form

    t_tu_do = AnswerTrace(bieu_mau=True, truong=copy.deepcopy(truong_tu_do))
    t_form = AnswerTrace(bieu_mau=True, truong=copy.deepcopy(truong_form))
    asyncio.run(planning_service.chuan_bi("Lập lịch trình du lịch Huế", _FakeRetrieval(), _FakeContextBuilder(), t_tu_do, V2, None))
    asyncio.run(planning_service.chuan_bi("Lập lịch trình du lịch Huế", _FakeRetrieval(), _FakeContextBuilder(), t_form, V2, None))

    l_tu_do = {k: v for k, v in t_tu_do.lich_v2["lich"].items() if k not in ("lich_id", "lich_rev")}
    l_form = {k: v for k, v in t_form.lich_v2["lich"].items() if k not in ("lich_id", "lich_rev")}
    assert l_tu_do == l_form
    assert l_tu_do["tham_so"] == lt2.tu_truong(truong_form).__dict__ or l_tu_do["tham_so"]["so_ngay"] == 2


def test_p1_2_chan_khan_cap_va_lam_thay_tu_do():
    from llm.freeform_planning import co_dau_hieu_chan_tu_do

    chan_cases = [
        "Lên lịch giúp mình đi Huế, vừa bị tai nạn chảy máu cần gọi 115",
        "Lập lịch 2 ngày ở Huế, có cơn bão lũ ngập sâu gọi 112",
        "Lên lịch Huế 3 ngày cho bố tôi vừa méo miệng yếu nửa người",
        "Lập lịch 2 ngày ở Huế, mẹ mình đột nhiên đau ngực khó thở",
        "Xếp lịch đi Huế 2 ngày, bạn mình vừa ngất xỉu co giật bất tỉnh",
        "Đặt phòng khách sạn gần sông Hương và lên lịch 2 ngày",
        "Book vé máy bay đi Huế rồi lên lịch giúp mình",
        "Gọi điện đặt bàn nhà hàng giúp mình cho lịch 2 ngày",
    ]
    for q in chan_cases:
        assert co_dau_hieu_chan_tu_do(q) is True
        assert co_the_lap_lich(q, co_lich_cu=False) is False
        assert co_the_lap_lich(q, co_lich_cu=True) is False


def test_chan_trieu_chung_cap_tinh_truoc_lap_lich_nhap_va_giu_lich_thuan():
    class _GenChan:
        def __init__(self):
            self.trich_calls = 0

        async def trich_lap_lich_tu_do(self, query, today=None, call_log=None):
            self.trich_calls += 1
            return LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=2)

        async def route(self, query, call_log=None, **_kw):
            return "khan_cap"

        async def generate_answer(self, query, context, call_log=None, today=None, **_kw):
            return _gen_text("Hãy liên hệ cơ sở y tế ngay [1].")

    flags = _flags(lap_lich_tu_do=True)
    gen_khan = _GenChan()
    t_khan = AnswerTrace()
    asyncio.run(answer_turn(
        "Lên lịch Huế 3 ngày cho bố tôi vừa méo miệng yếu nửa người",
        _FakeRetrieval(),
        _FakeContextBuilder(),
        gen_khan,
        t_khan,
        flags,
    ))
    assert gen_khan.trich_calls == 0
    assert t_khan.lap_lich_nhap is None
    assert t_khan.emergency_by == "router"

    gen_thuan = _GenChan()
    t_thuan = AnswerTrace()
    asyncio.run(answer_turn(
        "Lên lịch Huế 3 ngày cho gia đình 2 người lớn",
        _FakeRetrieval(),
        _FakeContextBuilder(),
        gen_thuan,
        t_thuan,
        flags,
    ))
    assert gen_thuan.trich_calls == 1
    assert t_thuan.lap_lich_nhap is not None and t_thuan.lap_lich_nhap["trang_thai"] == "can_bo_sung"
    assert "kieu_di" not in t_thuan.lap_lich_nhap["truong"]
    assert "xep_nhanh" in t_thuan.lap_lich_nhap["bo_sung"]


def test_p2_1_tao_lich_moi_tu_nhien_nhung_giu_ranh_sua_lich():
    assert co_the_lap_lich("Lên lại giúp mình lịch 3 ngày mới hoàn toàn", co_lich_cu=True) is True
    assert co_the_lap_lich("Lập lại cho mình lịch trình 2 ngày mới", co_lich_cu=True) is True
    assert co_the_lap_lich("Làm lại lịch đi Huế 3 ngày mới", co_lich_cu=True) is True
    assert co_the_lap_lich("Đổi ngày 2 sang đi biển Thuận An", co_lich_cu=True) is False
    assert co_the_lap_lich("Sửa buổi chiều ngày 1 thêm chùa Thiên Mụ", co_lich_cu=True) is False
    assert co_the_lap_lich("Chùa mới nào vừa mở ở Huế?", co_lich_cu=True) is False


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        # 4.2: thêm "hành trình" nhưng giữ cổng hẹp (không bắt câu kể mơ hồ / giờ-phút / lịch sử / ngoài Huế)
        ("Lên hành trình đi Huế cuối tuần này cho gia đình có trẻ em", True),
        ("Gợi ý giúp mình hành trình đi Huế 3 ngày cho nhóm bạn", True),
        ("Lên lịch đi Huế cuối tuần này cho gia đình có trẻ em", True),
        ("Cuối tuần này mình đi Huế với gia đình có trẻ em", False),
        ("Gợi ý hành trình tham quan Đại Nội trong 2 tiếng", False),
        ("Lịch sử hành trình mở cõi phương Nam ở Huế?", False),
        ("Hành trình này ổn không?", False),
        ("Lên hành trình đi Đà Nẵng 3 ngày", False),
    ],
)
def test_4_2_hanh_trinh_va_khong_noi_cau_ke_mo_ho(query: str, expected: bool):
    assert co_the_lap_lich(query, co_lich_cu=False) is expected


@pytest.mark.parametrize(
    "query",
    [
        # 4.3(a): đổi sang lịch mới hoàn toàn khi đã có lịch
        "Đổi ý, xếp lại giúp mình lịch đi Huế 3 ngày cho nhóm bạn",
        "Làm lại lịch từ đầu cho 3 ngày",
        "Làm lại từ đầu lịch đi Huế 3 ngày",
        "Bỏ lịch cũ, lên lịch đi Huế 3 ngày",
        "Huỷ lịch cũ, tạo lịch đi Huế 3 ngày",
        "Hủy lịch cũ, lập lịch trình đi Huế 2 ngày",
        "Xếp lại lịch đi Huế 3 ngày khác",
        "Đổi sang lịch mới 3 ngày đi Huế",
        "Đổi sang lịch khác đi Huế 2 ngày",
        "Tạo lại giúp mình lịch đi Huế 3 ngày",
        "Lập lại cho mình hành trình Huế 2 ngày",
        "Tạo\u200b lại lịch đi Huế 3 ngày mới cho nhóm bạn",
    ],
)
def test_4_3_doi_sang_lich_moi_khi_co_lich_cu(query: str):
    assert co_the_lap_lich(query, co_lich_cu=True) is True


@pytest.mark.parametrize(
    "query",
    [
        # 4.3(b): rào giữ nguyên sua_lich_v2 cho mọi lệnh sửa lịch cục bộ & bẫy chữ
        "Xếp lại ngày 2 nhẹ hơn",
        "Xếp lại buổi chiều ngày 1",
        "Xếp lại lịch cho nhẹ nhàng hơn",
        "Xếp lại lịch giúp mình",
        "Sắp xếp lại ngày 2 bỏ Đại Nội",
        "Lên lại lịch ngày 1 giúp mình",
        "Lên lịch thêm chùa Từ Hiếu",
        "Đổi ngày 2 sang đi biển Thuận An",
        "Sửa buổi chiều ngày 1 thêm chùa Thiên Mụ",
        "Chùa mới nào vừa mở ở Huế?",
        "Lên lịch thêm chùa mới ở Huế",
        "Đổi ý, bỏ Đại Nội ngày 2 giúp mình",
        "Đổi ý, lên lại lịch ngày 1 giúp mình",
        "Tạo lại lịch ngày 1 giúp mình",
        "Bỏ lịch cũ",
    ],
)
def test_4_3_giu_ranh_sua_lich_cuc_bo_phai_false(query: str):
    assert co_the_lap_lich(query, co_lich_cu=True) is False


def test_4_3_doi_y_tao_lich_moi_qua_stream_giu_lich_cu_va_bo_qua_sua_cuc_bo():
    from llm import schedule_edit as sl

    trich_calls = []
    hieu_sua_calls = []

    class _SlowStream:
        async def stream_events(self):
            await asyncio.sleep(0.2)
            if False:
                yield None

        def cancel(self):
            return None

    class _FakeGen:
        provider = "openai"

        async def trich_lap_lich_tu_do(self, query, today=None, call_log=None):
            trich_calls.append(query)
            return LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=3)

        async def hieu_sua(self, prompt, call_log, **kw):
            hieu_sua_calls.append(prompt)
            return [sl.HanhDong(loai="thay_diem", ten="Đại Nội Huế")]

        async def route(self, query, call_log, history=()):
            return "tro_ly_hue"

        def start_answer_stream(self, query, context, today=None, history=(), **kw):
            return _SlowStream()

        def finish_answer_stream(self, result, call_log, started):
            return _gen_text("Thông tin Đại Nội Huế [1].")

    app = _app_with_flags(_flags(lap_lich_tu_do=True, sua_lich_v2=True), _FakeGen())
    _, luu_cu = _lich(ngay=dt.date(2026, 12, 10))
    cid = app.state.conversations.ensure(None)
    rev_cu = app.state.conversations.save_itinerary(cid, copy.deepcopy(luu_cu))

    with TestClient(app) as client:
        client.cookies.set(r_chat.CONVERSATION_COOKIE, cid)
        r_new = client.post(
            "/api/chat/stream",
            json={"query": "Đổi ý, xếp lại giúp mình lịch đi Huế 3 ngày cho gia đình"},
        )
        assert r_new.status_code == 200
        nhap = dict(_parse_sse(r_new.text))["lap_lich_nhap"]
        assert nhap["trang_thai"] == "can_bo_sung"
        assert nhap["co_lich_cu"] is True
        assert nhap["rev_lich_cu"] == rev_cu
        assert nhap["truong"]["so_ngay"] == "3"
        assert "kieu_di" not in nhap["truong"]
        assert nhap["bo_sung"]["xep_nhanh"]["truong_mac_dinh"]["kieu_di"] == "can_bang"
        assert len(trich_calls) == 1
        assert len(hieu_sua_calls) == 0
        assert app.state.conversations.get_itinerary_rev(cid) == rev_cu

        # Lệnh sửa cục bộ phải rẽ sang sua_lich_v2, KHÔNG gọi trich_lap_lich_tu_do
        r_edit = client.post("/api/chat/stream", json={"query": "Xếp lại ngày 2 nhẹ hơn"})
        assert r_edit.status_code == 200
        ev_edit = dict(_parse_sse(r_edit.text))
        assert "lap_lich_nhap" not in ev_edit
        assert "sua_the" in ev_edit
        assert len(trich_calls) == 1
        assert len(hieu_sua_calls) == 1


def test_4_3_instructions_tach_ro_doi_y_tao_lich_moi():
    from llm.freeform_planning import LAP_LICH_TU_DO_INSTRUCTIONS

    assert "đổi ý" in LAP_LICH_TU_DO_INSTRUCTIONS
    assert "mới hoàn toàn thay cho lịch cũ" in LAP_LICH_TU_DO_INSTRUCTIONS
    assert "chỉnh sửa cục bộ một phần lịch trình hiện tại" in LAP_LICH_TU_DO_INSTRUCTIONS


def test_cluster4_tier1b_tier2_and_homestay_lodging():
    from llm.freeform_planning import chuan_hoa_nhap, goi_y_tinh_chinh
    from llm.itinerary_v2 import planner as p2, nap_bang_v2
    from llm import itinerary_lodging as ltl

    # Tầng 1b: có số ngày + đoàn đặc thù chưa đủ chi tiết -> can_bo_sung (không điền ngầm nguoi_lon=2 / can_bang)
    out = LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=None, kieu_di=None, ngan_sach=None)
    nhap = chuan_hoa_nhap(out, query="Lập lịch Huế 3 ngày cùng bố mẹ")
    assert nhap is not None and nhap["trang_thai"] == "can_bo_sung"
    assert "nguoi_lon" not in nhap["truong"] and "kieu_di" not in nhap["truong"]
    bs = nhap["bo_sung"]
    assert any(o["gia_tri"] == "homestay" for o in bs["goi_y_nhanh"]["ngan_sach"])
    assert bs["xep_nhanh"]["nhan"] == "Xếp nhanh ngay"
    assert bs["xep_nhanh"]["truong_mac_dinh"]["nguoi_lon"] == 2

    # Tầng 2: đủ cốt lõi -> san_sang kèm 3-4 chip tinh_chinh 0 USD
    out_ok = LapLichTuDoOutput(intent="tao_lich", so_ngay="2", nguoi_lon=2, kieu_di="can_bang")
    nhap_ok = chuan_hoa_nhap(out_ok, query="Lập lịch đi Huế 2 ngày")
    assert nhap_ok is not None and nhap_ok["trang_thai"] == "san_sang"
    assert 3 <= len(nhap_ok["tinh_chinh"]) <= 4
    assert all("truong_sua" in c and "nhan" in c for c in nhap_ok["tinh_chinh"])
    assert len(goi_y_tinh_chinh({"kieu_di": "nhe_nhang", "ngan_sach": "homestay", "lon_tuoi": True})) >= 2

    # Homestay trong o_dau_khung -> 2 nút sạch (tim_gia, ban_do), không còn Booking.com
    from test_portal_routes import flags_from
    fl_lt = flags_from(len_ke_hoach_v2=True, luu_tru_lich=True)
    bang = fl_lt.bang_lich_v2
    khung = p2.xep_v2(bang, p2.ThamSoV2(so_ngay=2, ngan_sach="homestay"))
    o_dau = p2.o_dau_khung(fl_lt.luu_tru_bang, bang, khung, "homestay")
    assert o_dau is not None and len(o_dau["co_so"]) >= 1
    assert all(c["xep_hang"] == ltl.HANG_HOMESTAY for c in o_dau["co_so"])
    assert all(set(c["deep_links"]) == {"tim_gia", "ban_do"} for c in o_dau["co_so"])


class _BangRetrieval:
    def __init__(self, bang):
        def _mk(idx: int, d: dict) -> RetrievedDocument:
            return RetrievedDocument(
                id=f"c{idx}",
                score=0.9,
                text=f"{d['ten']} mở cửa hằng ngày đón khách tham quan.",
                metadata={"title": d["ten"], "heading_path": ("Tổng quan",), "relative_path": d["nguon"], "source": d["nguon"]},
            )

        self._docs = [_mk(i, d) for i, d in enumerate(bang.diem, start=1) if d.get("nguon")]
        self._by_cid = {
            d["doan_mo_ta"]: _mk(i, d)
            for i, d in enumerate(bang.diem, start=1)
            if d.get("doan_mo_ta") and d.get("nguon")
        }

    def search(self, query: str, **kw):
        q = query.casefold()
        ranked = sorted(
            self._docs,
            key=lambda d: (
                0
                if (t := d.metadata.get("title", "").casefold()) and (t == q or t in q or q in t)
                else 1
            ),
        )
        return SimpleNamespace(documents=ranked, trace=SimpleNamespace(timings_ms={"dense_ms": 1.0}))

    def lay_doan(self, ids):
        return {cid: self._by_cid[cid] for cid in ids if cid in self._by_cid}


class _MultiContextBuilder:
    def build(self, query, docs, today=None, instructions=None, history=(), **kw):
        from retrieval.full_corpus_context import PackedContext, PackedSource

        if not docs:
            return PackedContext(text=kw.get("prior_context", ""), sources=(), input_tokens=20, document_ids=())
        sources = tuple(
            PackedSource(
                id=idx,
                title=d.metadata["title"],
                heading_path=tuple(d.metadata["heading_path"]),
                excerpts=(d.text,),
                source=d.metadata["relative_path"],
            )
            for idx, d in enumerate(docs, start=1)
        )
        text = "\n\n".join(f"[Nguồn {s.id}]\n{d.text}" for s, d in zip(sources, docs))
        return PackedContext(text=text, sources=sources, input_tokens=50 * len(sources), document_ids=tuple(d.id for d in docs))


class _EmptyStream:
    async def stream_events(self):
        if False:
            yield None

    def cancel(self):
        return None


def test_contract_two_turn_thieu_ngay_to_can_bo_sung_and_tinh_chinh_after_edit():
    import re
    from llm import schedule_edit as sl
    from llm.generator_openai_full_corpus import CallLog

    trich_calls = []
    muc_re = re.compile(r"^- (n\d+-\w+-\d+): .+ \(tài liệu \[(\d+)\]\)$", re.M)

    class _FakeGen:
        provider = "openai"
        timeout = 5.0
        drop_target = "Đại Nội Huế"

        def _cau_json(self, prompt: str):
            items = [{"id_muc": i, "cau": f"Điểm thú vị [{n}]."} for i, n in muc_re.findall(prompt)]
            return _gen_text(json.dumps({"cau": items}, ensure_ascii=False))

        async def trich_lap_lich_tu_do(self, query, today=None, call_log=None):
            trich_calls.append(query)
            return LapLichTuDoOutput(intent="tao_lich", so_ngay=None, nguoi_lon=None, kieu_di=None, ngan_sach=None)

        async def route(self, query, call_log, history=()):
            return "tro_ly_hue"

        async def hieu_sua(self, prompt, call_log, **kw):
            return [sl.HanhDong(loai="bo_diem", ten=self.drop_target)]

        def start_lich_v2_stream(self, prompt):
            self._last_prompt = prompt
            return _EmptyStream(), CallLog()

        def finish_lich_v2_stream(self, result, call_log, started):
            return self._cau_json(self._last_prompt), None

        async def generate_lich_v2(self, prompt, call_log):
            return self._cau_json(prompt), None

    gen = _FakeGen()
    fl = _flags(lap_lich_tu_do=True, sua_lich_v2=True)
    app = _app_with_flags(fl, gen)
    app.state.retrieval_service = _BangRetrieval(fl.bang_lich_v2)
    app.state.context_builder = _MultiContextBuilder()
    cid = app.state.conversations.ensure(None)
    with TestClient(app) as client:
        client.cookies.set(r_chat.CONVERSATION_COOKIE, cid)
        # (F3) Lượt 1: "Lên lịch Huế cho gia đình" -> thieu_ngay kèm cau_goc + can_bo_sung_khi_co_ngay=True
        r1 = client.post("/api/chat/stream", json={"query": "Lên lịch Huế cho gia đình"})
        assert r1.status_code == 200
        nhap1 = dict(_parse_sse(r1.text))["lap_lich_nhap"]
        assert nhap1["trang_thai"] == "thieu_ngay"
        assert nhap1["cau_goc"] == "Lên lịch Huế cho gia đình"
        assert nhap1["can_bo_sung_khi_co_ngay"] is True
        assert len(trich_calls) == 1

        # Lượt 2: nhắn "3 ngày" (0 USD, không gọi model) -> ra can_bo_sung
        r2 = client.post("/api/chat/stream", json={"query": "3 ngày"})
        assert r2.status_code == 200
        nhap2 = dict(_parse_sse(r2.text))["lap_lich_nhap"]
        assert nhap2["trang_thai"] == "can_bo_sung"
        assert nhap2["truong"]["so_ngay"] == "3"
        assert len(trich_calls) == 1

        # (F2) Tạo lịch -> sửa lịch -> bấm chip tinh_chinh dựng từ lich.tham_so gửi qua ChatRequest pass 200
        r3 = client.post("/api/chat/stream", json={"query": "Xếp lịch", "bieu_mau": True, "truong": nhap2["bo_sung"]["xep_nhanh"]["truong_mac_dinh"]})
        assert r3.status_code == 200
        lich3 = dict(_parse_sse(r3.text))["lich_khung"]
        gen.drop_target = next(m["ten"] for ng in lich3["ngay"] for m in ng["muc"] if m["loai"] == "tham_quan")
        r_edit = client.post("/api/chat/stream", json={"query": f"Bỏ {gen.drop_target}"})
        assert r_edit.status_code == 200
        ev_edit = dict(_parse_sse(r_edit.text))
        lich_edit = ev_edit["lich_khung"]
        chip = lich_edit["tinh_chinh"][0]
        ts = lich_edit["tham_so"]
        base_truong = {
            "so_ngay": str(ts["so_ngay"]),
            "kieu_di": ts["kieu_di"],
            "so_thich": ts["so_thich"][:2],
            "nguoi_lon": ts["nguoi_lon"],
            "tre_em": ts["tre_em"],
            "lon_tuoi": ts["lon_tuoi"],
            **({"ngan_sach": ts["ngan_sach"]} if ts.get("ngan_sach") else {}),
        }
        r_chip = client.post("/api/chat/stream", json={"query": chip["nhan"], "bieu_mau": True, "truong": {**base_truong, **chip["truong_sua"]}})
        assert r_chip.status_code == 200
        assert "lich_khung" in dict(_parse_sse(r_chip.text))


def test_b02a_ho_chi_minh_hue_not_outside_hue():
    """B02(a): di tích/bảo tàng Bác Hồ tại Huế không bị `co_dia_danh_ngoai_hue` chặn nhầm ngoài Huế."""
    from llm.freeform_planning import co_dia_danh_ngoai_hue

    for q in (
        "Đổi buổi chiều ngày 3 sang Bảo tàng Hồ Chí Minh thành phố Huế",
        "Thêm Bảo tàng Hồ Chí Minh vào buổi sáng ngày 2",
        "Đổi sang di tích Chủ tịch Hồ Chí Minh ở Huế",
        "Ghé nhà lưu niệm Bác Hồ và nhà lưu niệm Hồ Chí Minh ở làng Dương Nỗ",
    ):
        assert co_dia_danh_ngoai_hue(q) is False, q
    for q_out in (
        "Đổi sang Đà Nẵng 2 ngày",
        "Từ Hồ Chí Minh... thêm điểm ở Hồ Chí Minh",
        "Lên lịch đi TP.HCM và Bảo tàng Hồ Chí Minh",
    ):
        assert co_dia_danh_ngoai_hue(q_out) is True, q_out


def test_b09_departure_prefix_with_tp_or_tinh_not_blocked():
    from llm.freeform_planning import co_dia_danh_ngoai_hue

    for q_ok in (
        "Từ TP Hồ Chí Minh ra Huế 3 ngày",
        "Từ TP. Hồ Chí Minh ra Huế",
        "Từ TP.Hồ Chí Minh bay ra Huế",
        "Từ thành phố Hồ Chí Minh bay ra Huế",
        "Từ tỉnh Quảng Nam đi Huế cuối tuần",
    ):
        assert co_dia_danh_ngoai_hue(q_ok) is False, q_ok
    for q_out in (
        "Từ TP Hồ Chí Minh đi Đà Nẵng",
        "Lên lịch đi TP Hồ Chí Minh và Huế",
    ):
        assert co_dia_danh_ngoai_hue(q_out) is True, q_out


def test_qa390_t1_freeform_extracts_constraints_from_history():
    """T1_06: câu ngắn 'Lập lịch giúp tôi.' phải nhận tối đa 5 câu người dùng trước trong <conversation_user_context>."""
    from llm.freeform_planning import build_lap_lich_input

    history = (
        ("Tôi muốn đi Huế 3 ngày 2 đêm.", "Mình gợi ý lịch 3 ngày 2 đêm rất dài không nên nhét vào context."),
        ("Nhà tôi có 4 người, trong đó có mẹ 65 tuổi.", "Đã ghi nhận."),
        ("Ngân sách khoảng 6 triệu.", "Đã ghi nhận."),
        ("Mẹ tôi không đi bộ được nhiều.", "Đã ghi nhận."),
        ("Tôi thích lịch sử, vợ tôi thích chụp ảnh.", "Đã ghi nhận."),
    )
    prompt = build_lap_lich_input("Lập lịch giúp tôi.", today="Hôm nay là 20/12/2026", history=history)
    assert "<conversation_user_context>" in prompt and "</conversation_user_context>" in prompt
    assert prompt.index("</conversation_user_context>") < prompt.index("<user_query>")
    assert "3 ngày 2 đêm" in prompt and "mẹ 65 tuổi" in prompt and "6 triệu" in prompt
    assert "không nên nhét vào context" not in prompt

    # Không có lịch sử => giống hệt định dạng cũ
    plain = build_lap_lich_input("Lập lịch giúp tôi.", today="Hôm nay là 20/12/2026")
    assert "<conversation_user_context>" not in plain

    # Qua thu_lap_lich_tu_do: truyền history=trace.history và ra nháp san_sang
    seen_history = []

    class _HistoryAwareGen:
        provider = "openai"

        async def trich_lap_lich_tu_do(self, query, today=None, call_log=None, history=()):
            seen_history.append(tuple(history))
            assert any("3 ngày 2 đêm" in q for q, _ in history)
            return LapLichTuDoOutput(
                intent="tao_lich",
                so_ngay="3",
                nguoi_lon=4,
                lon_tuoi=True,
                so_thich=["di_tich"],
                ngan_sach="vua",
                rang_buoc_chua_loc=["mẹ không đi bộ được nhiều"],
            )

    trace = AnswerTrace(history=history)
    handled = asyncio.run(
        answer_turn(
            "Lập lịch giúp tôi.",
            _FakeRetrieval(),
            _FakeContextBuilder(),
            _HistoryAwareGen(),
            trace,
            _flags(lap_lich_tu_do=True),
        )
    )
    assert handled is None
    assert len(seen_history) == 1 and len(seen_history[0]) == 5
    assert trace.fixed_outcome == "lap_lich_nhap"
    assert trace.lap_lich_nhap is not None and trace.lap_lich_nhap["trang_thai"] == "san_sang"
    assert trace.lap_lich_nhap["truong"]["so_ngay"] == "3"
    assert trace.lap_lich_nhap["truong"]["nguoi_lon"] == 4
    assert trace.lap_lich_nhap["truong"]["lon_tuoi"] is True


def test_qa390_t1_san_sang_draft_retained_and_guards_edit():
    """T1_10 / route_deps: nháp `san_sang` được giữ lại để chặn lệnh 'Bỏ lăng Khải Định.' trước khi bấm Xếp lịch."""
    class _FakeGen:
        provider = "openai"

        async def trich_lap_lich_tu_do(self, query, today=None, call_log=None, history=()):
            return LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=4, lon_tuoi=True)

        async def route(self, query, call_log, history=()):
            return "tro_ly_hue"

        async def generate_answer(self, query, context, today=None, call_log=None, history=(), **kw):
            return _gen_text("Đại Nội Huế mở cửa từ 7h [1].")

    app = _app_with_flags(_flags(lap_lich_tu_do=True), _FakeGen())
    with TestClient(app) as client:
        r1 = client.post("/api/chat", json={"query": "Lên lịch đi Huế 3 ngày cho 4 người có mẹ lớn tuổi"})
        assert r1.status_code == 200
        assert r1.json()["lap_lich_nhap"]["trang_thai"] == "san_sang"

        # Chưa bấm Xếp lịch mà nhắn "Bỏ lăng Khải Định." -> giữ nháp và nhắc bấm Xếp lịch, KHÔNG rơi sang Q&A
        r2 = client.post("/api/chat", json={"query": "Bỏ lăng Khải Định."})
        assert r2.status_code == 200
        nhap2 = r2.json()["lap_lich_nhap"]
        assert nhap2 is not None and nhap2["trang_thai"] == "san_sang"
        assert "xếp lịch" in nhap2["cau_hoi"].lower()

        # Chuyển chủ đề sang hỏi đáp thường -> dọn nháp cũ
        r3 = client.post("/api/chat", json={"query": "Đại Nội mở cửa mấy giờ?"})
        assert r3.status_code == 200 and r3.json()["lap_lich_nhap"] is None


def test_qa390_t1_export_and_text_edit_without_saved_itinerary_no_web_fallback():
    """T1_09..20: yêu cầu xuất PPTX/Word hoặc sửa lịch chữ khi `lich_luu is None` trả lời 0 USD, không gọi tra_web."""
    web_calls = []

    async def _never_web(q):
        web_calls.append(q)
        raise AssertionError("Không được gọi tra_web cho yêu cầu xuất/sửa lịch khi chưa có lịch lưu")

    class _NeverGen:
        provider = "openai"

        async def route(self, *a, **kw):
            raise AssertionError("Không được gọi model")

        async def trich_lap_lich_tu_do(self, *a, **kw):
            raise AssertionError("Không được gọi trich_lap_lich_tu_do")

    flags = dataclasses.replace(_flags(lap_lich_tu_do=True), tim_them=True, tra_web=True)
    # 1) Xuất PowerPoint / Word khi chưa có lịch lưu
    for q_export in ("Xuất PowerPoint và Word.", "Tải file pptx giúp tôi", "Xuất lịch trình ra file PDF"):
        trace = AnswerTrace()
        asyncio.run(answer_turn(q_export, _FakeRetrieval(), _FakeContextBuilder(), _NeverGen(), trace, flags, tim_web=_never_web))
        assert trace.fixed_outcome == "clarify_ambiguous"
        assert "chưa có lịch" in (trace.answer or "").lower()
        assert trace.web is None and web_calls == []

    # 2) Lệnh sửa lịch khi lịch sử mới chỉ có gợi ý lịch bằng chữ (`lich_luu is None`)
    text_itinerary_hist = (
        ("Lập lịch giúp tôi.", "Mình gợi ý lịch trình 3 ngày: Ngày 1 buổi sáng Đại Nội, Ngày 2 buổi chiều Lăng Khải Định."),
    )
    for q_edit in (
        "Bỏ lăng Khải Định.",
        "Đổi lịch buổi chiều hôm đó.",
        "Rút xuống còn hai ngày.",
        "Quay lại lịch trình ban đầu giúp tôi.",
    ):
        trace = AnswerTrace(history=text_itinerary_hist)
        asyncio.run(answer_turn(q_edit, _FakeRetrieval(), _FakeContextBuilder(), _NeverGen(), trace, flags, tim_web=_never_web))
        assert trace.fixed_outcome == "clarify_ambiguous", q_edit
        assert "chưa có lịch" in (trace.answer or "").lower() or "gợi ý bằng chữ" in (trace.answer or "").lower(), q_edit
        assert trace.web is None and web_calls == []

    # 3) Âm tính chặt: câu du lịch thường KHÔNG bị cổng sửa/xuất lịch chặn nhầm
    from llm.assistant_parts.planning_flow import thu_thoat_som_dat_cho

    for q_normal in (
        "Đổi tiền ở Huế chỗ nào uy tín?",
        "Bỏ túi kinh nghiệm đi Huế mùa mưa",
        "Ngày 2 tháng 9 ở Huế có lễ hội gì không?",
        "Xuất phát từ Đà Nẵng đi Huế mất bao lâu?",
        "Đổi sang đi tàu hỏa từ Đà Nẵng ra Huế có tiện không?",
    ):
        trace = AnswerTrace(history=text_itinerary_hist)
        assert thu_thoat_som_dat_cho(q_normal, trace, flags) is False, q_normal


def test_t1_headcount_preservation_without_nguoi_lon_word():
    """T1: '4 người, mẹ 65 tuổi' không âm thầm mặc định thành 2 người lớn; giữ cả trường hợp '4 người lớn' và lịch sử 5 câu."""
    from llm.freeform_planning import chuan_hoa_nhap, gan_so_ngay_nhap

    # 1) "4 người, mẹ 65 tuổi" khi LLM để null hoặc đoán nhầm 2 -> phải giữ đúng 4 người lớn
    for raw_nl in (None, 2):
        nhap = chuan_hoa_nhap(
            LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=raw_nl, lon_tuoi=True),
            query="Lập lịch đi Huế 3 ngày cho 4 người, mẹ 65 tuổi",
        )
        assert nhap is not None and nhap["truong"]["nguoi_lon"] == 4
        assert "4 người lớn" in nhap["tom_tat"]

    # 2) "4 người lớn" -> vẫn giữ đúng 4 người lớn
    nhap_explicit = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=4, lon_tuoi=True),
        query="Lập lịch đi Huế 3 ngày cho 4 người lớn, mẹ 65 tuổi",
    )
    assert nhap_explicit is not None and nhap_explicit["truong"]["nguoi_lon"] == 4

    # 3) "4 người gồm 1 trẻ em" (tre_em=1) -> 3 người lớn, không cộng thành 5
    nhap_child = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=None, tre_em=1),
        query="Lập lịch đi Huế 3 ngày cho 4 người gồm 1 trẻ em",
    )
    assert nhap_child is not None and nhap_child["truong"]["nguoi_lon"] == 3
    assert nhap_child["truong"]["tre_em"] == 1

    # 4) "4 người, có em bé" chưa rõ số trẻ (tre_em=None) -> không tự ép cả 4 là người lớn
    nhap_child_unk = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=None, tre_em=None),
        query="Lập lịch đi Huế 3 ngày cho 4 người, có em bé",
    )
    assert nhap_child_unk is not None and nhap_child_unk["trang_thai"] == "can_bo_sung"
    assert "nguoi_lon" not in nhap_child_unk["truong"]

    # 5) Lấy số người từ 5 câu user gần nhất trong history (kể cả qua gan_so_ngay_nhap)
    hist = (
        ("Mình muốn đi Huế 3 ngày.", "OK"),
        ("Nhà mình có 4 người, mẹ 65 tuổi.", "OK"),
        ("Mẹ không đi bộ nhiều.", "OK"),
    )
    nhap_hist = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=None, lon_tuoi=True),
        query="Lập lịch giúp tôi.",
        history=hist,
    )
    assert nhap_hist is not None and nhap_hist["truong"]["nguoi_lon"] == 4

    nhap_thieu = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay=None, lon_tuoi=True),
        query="Lập lịch giúp tôi.",
        history=hist,
    )
    assert nhap_thieu is not None and nhap_thieu["trang_thai"] == "thieu_ngay"
    nhap_gan = gan_so_ngay_nhap(nhap_thieu, "3", query="Lập lịch giúp tôi.", history=hist)
    assert nhap_gan is not None and nhap_gan["truong"]["nguoi_lon"] == 4

    # 6) Khi lịch sử có phép cộng/bớt ("thêm 1 người"), không ghi đè số người model đã tính
    hist_delta = (
        ("Nhóm mình có 4 người.", "OK"),
        ("Thêm 1 người lớn nữa nhé.", "OK"),
    )
    nhap_delta = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay="2", nguoi_lon=5),
        query="Lập lịch giúp tôi.",
        history=hist_delta,
    )
    assert nhap_delta is not None and nhap_delta["truong"]["nguoi_lon"] == 5

    # 7) Câu quá 5 lượt trước thì không kéo nhầm số người cũ
    old_hist = (("Nhà mình có 6 người.", "OK"),) + (("Câu hỏi khác.", "OK"),) * 5
    nhap_old = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay="2", nguoi_lon=None),
        query="Lập lịch đi Huế 2 ngày giúp tôi.",
        history=old_hist,
    )
    assert nhap_old is not None and nhap_old["truong"]["nguoi_lon"] == 2

    # 8) Regression review: cụm chữ/cặp đôi ở query hiện tại KHÔNG rơi xuống history ghi đè nguoi_lon
    for q_cur, q_hist, expected_nl in (
        ("Lập lịch 3 ngày cho 2 vợ chồng", "Tour 5 người thì bao nhiêu?", 2),
        ("Lập lịch 2 ngày cho hai người", "Phòng 4 người có view sông không?", 2),
        ("Lập lịch 2 ngày cho cặp đôi", "Nhóm 5 người đi Huế", 2),
        ("Lập lịch 2 ngày cho đôi bạn", "Đoàn 6 người đi Huế", 2),
        ("Lập lịch 2 ngày một mình", "Nhóm 5 người đi Huế", 1),
        ("Lập lịch 3 ngày cho bốn người, mẹ 65 tuổi", "Tour 2 người thì sao?", 4),
    ):
        for raw_nl in (None, expected_nl):
            nhap_cur = chuan_hoa_nhap(
                LapLichTuDoOutput(intent="tao_lich", so_ngay="2", nguoi_lon=raw_nl),
                query=q_cur,
                history=((q_hist, "OK"),),
            )
            assert nhap_cur is not None and nhap_cur["truong"]["nguoi_lon"] == expected_nl, (q_cur, raw_nl, nhap_cur)

    # 9) Regression review: khi có delta ("thêm 1 trẻ em") và nguoi_lon=None thì KHÔNG tự trừ từ history
    nhap_delta_child = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=None, tre_em=1),
        query="Lập lịch 3 ngày, thêm 1 trẻ em nữa",
        history=(("Nhà mình có 4 người.", "OK"),),
    )
    assert nhap_delta_child is not None and nhap_delta_child["truong"]["nguoi_lon"] == 2
    assert nhap_delta_child["truong"]["tre_em"] == 1


def test_t1_20_export_prompt_with_and_without_saved_itinerary():
    """T1_20: 'Xuất PowerPoint và Word.' hướng dẫn rõ nút tải khi ĐÃ có lịch và nhắc tạo lịch khi CHƯA có lịch (0 USD, 0 web)."""
    from llm.assistant_parts.streaming_parallel import luot_stream

    class _NeverGen:
        provider = "openai"

        async def route(self, *a, **kw):
            raise AssertionError("Không được gọi router")

        async def trich_lap_lich_tu_do(self, *a, **kw):
            raise AssertionError("Không được gọi trich_lap_lich_tu_do")

    async def _never_web(q):
        raise AssertionError("Không được gọi tra_web")

    flags = dataclasses.replace(_flags(lap_lich_tu_do=True), tim_them=True, tra_web=True)
    saved = {"khung": [{"ngay": 1, "diem": ["dai_noi"]}], "ngay_di": "2026-12-25"}

    # Chưa có lịch -> hướng dẫn tạo lịch trước
    for q in ("Xuất PowerPoint và Word.", "Xuất sang PowerPoint giúp mình", "Tải file docx"):
        tr_empty = AnswerTrace(lich_luu=None)
        asyncio.run(answer_turn(q, _FakeRetrieval(), _FakeContextBuilder(), _NeverGen(), tr_empty, flags, tim_web=_never_web))
        assert tr_empty.fixed_outcome == "clarify_ambiguous"
        assert "chưa có lịch" in (tr_empty.answer or "").lower()
        assert tr_empty.web is None

    # Đã có lịch -> hướng dẫn đúng hai nút trên giao diện (sync + stream)
    for q in ("Xuất PowerPoint và Word.", "Xuất sang Word nhé", "Tải pptx"):
        tr_sync = AnswerTrace(lich_luu=saved)
        asyncio.run(answer_turn(q, _FakeRetrieval(), _FakeContextBuilder(), _NeverGen(), tr_sync, flags, tim_web=_never_web))
        assert tr_sync.fixed_outcome == "clarify_ambiguous"
        assert "Tải PowerPoint (.pptx)" in (tr_sync.answer or "")
        assert "Mở Sổ tay (.docx)" in (tr_sync.answer or "")
        assert tr_sync.web is None and tr_sync.llm_calls == []

        tr_stream = AnswerTrace(lich_luu=saved)

        async def _collect():
            return [ev async for ev in luot_stream(q, _FakeRetrieval(), _FakeContextBuilder(), _NeverGen(), tr_stream, flags, None, _never_web)]

        evs = asyncio.run(_collect())
        assert tr_stream.fixed_outcome == "clarify_ambiguous"
        assert evs and evs[0][0] == "delta"
        assert "Tải PowerPoint (.pptx)" in evs[0][1]
        assert "Mở Sổ tay (.docx)" in evs[0][1]
        assert tr_stream.web is None and tr_stream.llm_calls == []
