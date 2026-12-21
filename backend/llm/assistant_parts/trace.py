"""Per-turn answer trace, cost/notice helpers, and shared cross-module trace utilities."""

import datetime as dt
import sys
import time
from dataclasses import dataclass, field
from typing import Any

from core.schema import CitationIntegrityError, RetrievedDocument
from retrieval.full_corpus_context import FullCorpusContextBuilder, PackedContext, PackedSource

from llm import weather_forecast as tt
from llm.assistant_parts.flags import AssistantFlags
from llm.citations import select_cited_sources
from llm.full_corpus_prompt import today_line
from llm.generator_openai_full_corpus import GeneratedText

ROUTE_TRO_LY_HUE = "tro_ly_hue"
ROUTE_TRO_CHUYEN = "tro_chuyen"
ROUTE_NGOAI_PHAM_VI = "ngoai_pham_vi"
ROUTE_KHAN_CAP = "khan_cap"
ROUTE_TOM_TAT = "tom_tat_hoi_thoai"
# H4c (B1 D8): nguồn trích thuộc vé / điểm đến / lễ hội ⇒ dòng "có thể đã thay đổi".
NOTICE_SOURCE_PREFIXES = ("travel/tickets/", "travel/places/", "festivals/", "travel/services/Lưu trú ở Huế")
STREAM_DRAIN_SECONDS = 0.5  # ngắt giữa chừng: sau `result.cancel()` đọc nốt tối đa chừng này giây
ROUTE_INPUTS = ("history", "truong", "search_query", "bao_lu_lan_dau", "nhap_lap_lich_truoc", "rev_lich_cu")

TEN_VIET_LAI = "viet_lai_het_luot"
TEN_CUU_MAX_TURNS = "cuu_max_turns"
TEN_VIET_LAI_CAU = "cit_cau_viet_lai"
TEN_CHAY_LAI = "chay_lai_khong_dap"

hom_nay_vn = tt.hom_nay_vn


def today_vn() -> dt.date:
    """Resolve current Vietnam date while honoring monkeypatches on `llm.assistant.hom_nay_vn`."""
    mod = sys.modules.get("llm.assistant")
    fn = getattr(mod, "hom_nay_vn", None) if mod is not None else None
    return fn() if fn is not None else hom_nay_vn()


def elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 1)


@dataclass
class AnswerTrace:
    """Một lượt đã đi tới đâu. Lõi điền dần từng bước, nên khi một bước ném lỗi nơi gọi vẫn đọc được các bước trước."""

    documents: list[RetrievedDocument] | None = None
    n_docs_in: int | None = None
    search_ms: float | None = None
    dense_ms: float | None = None
    rerank_ms: float | None = None
    rerank_applied: bool | None = None
    packed: PackedContext | None = None
    context_ms: float | None = None
    generated: GeneratedText | None = None
    generation_ms: float | None = None
    answer: str | None = None
    cited: tuple[PackedSource, ...] | None = None
    citation_ms: float | None = None
    citation_error: CitationIntegrityError | None = None
    route: str = ROUTE_TRO_LY_HUE
    so_nguon: list[PackedSource] = field(default_factory=list)
    tools: list[dict] = field(default_factory=list)
    llm_calls: list[dict] = field(default_factory=list)
    fixed_outcome: str | None = None
    emergency_by: str | None = None
    route_error: str | None = None
    routing_ms: float | None = None
    today: str | None = None
    notice: str | None = None
    luu_y_nguon: str | None = None
    cau_tim: list[str] | None = None
    cau_tim_rong: bool = False
    model_searches: int = 0
    model_queries: list[str] = field(default_factory=list)
    context_parts: list[str] = field(default_factory=list)
    seen_ids: list[str] = field(default_factory=list)
    tool_error: Exception | None = None
    history: tuple[tuple[str, str], ...] = ()
    lich_su_khong_dap: tuple[tuple[str, str], ...] | None = None
    truong: dict | None = None
    search_query: str | None = None
    bieu_mau: bool = False
    clarify: dict | None = None
    lich_offered: bool = False
    lich_calls: int = 0
    lich: dict | None = None
    buoc_lich: list[dict] = field(default_factory=list)
    lich_kiem: list[str] | None = None
    lich_v2: dict | None = None
    lich_luu: dict | None = None
    lich_sua_gan_nhat: tuple[str, ...] = ()
    rev_lich_cu: str | None = None
    sua_chon: dict | None = None
    nhap_lap_lich_truoc: dict | None = None
    lap_lich_nhap: dict | None = None
    goi_y_sua: tuple = ()
    goi_y_moi: tuple = ()
    sua: dict | None = None
    sua_dong: tuple = ()
    sua_the: dict | None = None
    n_tra_loi_bo: int = 0
    usd_bo: float | None = None
    bo_huy_giua: bool | None = None
    web: dict | None = None
    nhieu_y: bool = False
    chi_y_thieu: bool = False
    nho_len_lich: bool = False
    xin_danh_sach: str | None = None
    lam_thay: str | None = None
    thoi_tiet_ctx: dict | None = None
    bao_lu_lan_dau: bool = False
    thoi_tiet: dict | None = None
    thoi_tiet_noi: str | None = None
    thoi_tiet_dau: str | None = None
    thoi_tiet_kiem: list[str] | None = None
    khoang_cach: list[dict] | None = None
    khoang_cach_kiem: list[str] | None = None
    gan_diem: list[dict] | None = None
    kiem_so_go: dict | None = None
    muc_luc_bai: dict = field(default_factory=dict)
    the_noi: list[str] = field(default_factory=list)
    tinh_ve: list[dict] | None = None
    goi_y_luu_tru: list[dict] | None = None
    cuu_max_turns: dict | None = None
    turn_agent: Any = None
    vet: dict = field(default_factory=dict)


def vet_tool(
    trace: AnswerTrace,
    name: str,
    *,
    tham_so: dict | None = None,
    ket_qua: str | None = None,
    ms: float | None = None,
    by: str | None = None,
) -> None:
    """Ghi vết công cụ có tham số + tóm tắt kết quả vào `trace.vet['tools']` (chỉ RAM / sổ vết local)."""
    try:
        item: dict = {"name": name}
        if ms is not None:
            item["ms"] = ms
        if by is not None:
            item["by"] = by
        if tham_so:
            item["tham_so"] = tham_so
        if ket_qua is not None:
            item["ket_qua"] = " ".join(str(ket_qua).split())[:600]
        trace.vet.setdefault("tools", []).append(item)
    except Exception:
        pass


def record_llm_calls(trace: AnswerTrace, calls, call_route: str | None = None, *, chi_tiet=None) -> None:
    """Nối các lần gọi model đã xong vào `trace.llm_calls`, mỗi mục gắn tuyến của **lần gọi**."""
    tuyen = call_route or trace.route
    trace.llm_calls.extend({"route": tuyen, **call} for call in calls)
    if chi_tiet:
        try:
            trace.vet.setdefault("llm_calls", []).extend({"route": tuyen, **item} for item in chi_tiet)
        except Exception:
            pass


def turn_usd(trace: AnswerTrace) -> float | None:
    """USD của cả lượt = cộng từng lần gọi; đã gọi mà không có usage ⇒ None."""
    serper = (trace.web or {}).get("usd_serper", 0.0)
    if trace.llm_calls:
        return sum(call["usd"] for call in trace.llm_calls) + serper
    return serper if trace.generation_ms is None and trace.routing_ms is None else None


def history_kwargs(trace: AnswerTrace) -> dict:
    """`history=` chỉ truyền khi có lịch sử: lượt không lịch sử gọi generator y như B2."""
    return {"history": trace.history} if trace.history else {}


def resolve_today(flags: AssistantFlags, trace: AnswerTrace) -> str | None:
    trace.today = today_line() if flags.today_line else None
    return trace.today


def set_fixed(trace: AnswerTrace, text: str, outcome: str) -> None:
    trace.answer, trace.cited, trace.fixed_outcome = text, (), outcome


def check_citations(trace: AnswerTrace) -> None:
    """Kiểm citation của `trace.answer` (chữ gốc model) với sổ nguồn; hỏng ⇒ ghi `trace.citation_error`, không ném."""
    started = time.perf_counter()
    try:
        trace.cited = select_cited_sources(trace.answer, trace.so_nguon)
        trace.citation_ms = elapsed_ms(started)
    except CitationIntegrityError as exc:
        trace.citation_error = exc


def phan_hoi_lap(ma_nguon: int | None, hanh_dong: str) -> str:
    """Actionable Feedback khi model gọi lặp trùng tham số (cờ `chong_lap_cong_cu`)."""
    if ma_nguon is not None:
        return (
            f"Trạng thái: đã tra {hanh_dong} với đúng tham số này ở nguồn [{ma_nguon}] phía trên. "
            f"Không gọi lặp lại nữa; hãy dùng ngay bằng chứng đã có ở nguồn [{ma_nguon}] để viết câu trả lời."
        )
    return (
        f"Trạng thái: đã {hanh_dong} với đúng tham số này ở lần gọi trước nhưng không có kết quả. "
        "Không gọi lặp lại nữa; hãy dùng ngay bằng chứng đã có để viết câu trả lời "
        "(hoặc trả câu không đủ thông tin nếu thiếu)."
    )


def luot_bao_lu(query: str, history=()) -> bool:
    """Câu này HOẶC câu hỏi liền trước là câu bão / lũ."""
    return tt.la_luot_bao_lu(query, history)


def la_luot_nguy_hiem_bao_lu(query: str, trace: AnswerTrace) -> bool:
    """Phép xét nguy hiểm bão/lũ dùng chung cho chặn tool lưu trú/mưa nắng và hậu kiểm lượt."""
    ctx = trace.thoi_tiet_ctx or {}
    return bool(
        (query and tt.la_luot_bao_lu(query, trace.history))
        or trace.bao_lu_lan_dau
        or ctx.get("bao_lu")
        or ctx.get("bao_lu_model")
    )


def add_tool_source(
    trace: AnswerTrace,
    *,
    title: str,
    heading_path: tuple[str, ...],
    excerpts: tuple[str, ...],
    source: str,
) -> tuple[PackedSource, str]:
    """Register one tool-generated `PackedSource` into `trace.so_nguon` and `trace.context_parts`."""
    src = PackedSource(
        id=len(trace.so_nguon) + 1,
        title=title,
        heading_path=heading_path,
        excerpts=excerpts,
        source=source,
    )
    trace.so_nguon.append(src)
    chu = FullCorpusContextBuilder.format_block(src)
    trace.context_parts.append(chu)
    return src, chu
