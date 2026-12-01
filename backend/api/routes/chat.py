"""Single-turn full-corpus retrieval, context building, grounded answer generation and citations.

Hai route cùng một lõi (`llm.assistant`): `POST /api/chat` trả cả câu một lần (JSON); `POST /api/chat/stream` hiện chữ dần
bằng sự kiện SSE (spec streaming `docs/superpowers/specs/2026-10-31-streaming-design.md` §4). Lỗi **trước** model của hai route đi
cùng một đoạn code (`_retrieval_not_ready`, `_error_response_for`) nên mã HTTP + thân giống nhau.
"""
import asyncio
import contextlib
import json
import logging
import os
import subprocess
import time
from pathlib import Path

import anyio
from agents.exceptions import AgentsException
from fastapi import APIRouter, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.sse import format_sse_event
from openai import OpenAIError
from pydantic import BaseModel, ConfigDict, Field, model_validator

from core import so_vet
from core.schema import (
    GenerationError,
    GeneratorNotReadyError,
    RetrievalDependencyError,
)
from llm.citations import normalize_citations
from llm.evidence_recorder import get_current_recorder
from llm.full_corpus_prompt import REFUSAL_ANSWERS
from llm import lich_trinh_v2 as lt2
from llm import ngay_lich as nl
from llm import thoi_tiet as tt
from llm.ten_goi_y import ghi_chu_goi_y, lich_su_cho_luot
from llm.lap_lich_tu_do import co_the_lap_lich
from llm.hoi_lai import TruongInput, co_gia_tri_moi, doi_sang_moi, ghep_cau, ghep_cau_v2, loi_v2
from api.conversations import TTL_SECONDS, dap_duoc_nho, ghi_chu_sua_lich
from api.cache_tra_loi import BanLuu, luot_luu_duoc
from llm.assistant import (AnswerTrace, AssistantFlags, answer_turn, answer_turn_stream_parallel, chu_cua_model, co_y_thieu, loi_bao_luoi_cuoi, luoi_cuoi_bao, elapsed_ms,
                           lich_cho_giao_dien, luu_tru_cho_giao_dien, so_y_thieu, turn_usd)

logger = logging.getLogger("chat")
router = APIRouter()

# Một dòng `chat_metrics` mỗi lần gọi vào handler (plan C59): chỉ số đếm, mã cố định và thời gian — KHÔNG ghi câu hỏi, câu trả lời,
# nội dung nguồn, chunk_id, response_id hay thông điệp lỗi. Test khóa đúng tập trường này (thêm trường phải sửa danh sách có chủ đích).
# Phase 9 B0 (spec §3 "Log + vết"): tuyến, USD cả câu, số lần + từng lần gọi model (tuyến, loại đầu ra, ms, USD, token), công cụ đã chạy (tên, ms).
METRIC_FIELDS = (
    "outcome", "status_code", "refusal", "model", "input_tokens", "output_tokens", "reasoning_tokens", "cache_write_tokens", "cached_tokens",
    "n_context_sources", "n_cited_sources", "search_ms", "dense_ms", "context_ms", "generation_ms", "citation_ms", "total_ms",
    "route", "usd", "n_llm_calls", "llm_calls", "tools",
    # B1: định tuyến lỗi ⇒ đường cũ; câu khẩn cấp do luật / định tuyến bắt; ngày đã đưa model (chỉ ngày, không giờ)
    "route_error", "emergency_by", "today",
    # 21/11/2026: phép kiểm số (thời tiết / khoảng cách) trượt ở lượt không có lịch ⇒ gỡ câu thay vì rút cả lượt — chỉ số đếm: nấc 1 (gỡ câu) / 2 (câu
    # từ chối cố định), số con số lạ theo loại, số ký tự bị gỡ; None = phép kiểm không trượt
    "kiem_so_go",
    # 21/11/2026: lượt bị RÚT LẠI vì phép kiểm nào — mã cố định: khong_trich_dan (chữ model không có [n] nào) / tu_choi_kem_trich_dan / ma_nguon_la /
    # kiem_lich (kiểm cuối của lịch) / so_thoi_tiet / so_khoang_cach (hai loại số chỉ còn ở lượt có lịch) / khac; None = lượt không bị rút. Chỉ GHI —
    # kết cục của lượt không đổi. Để đếm từng loại sau mỗi bản sửa gốc.
    "loi_kiem",
    # B2 D9: ms của lần gọi định tuyến (đã có trong `llm_calls`, tách riêng để theo dõi tốc độ theo tuyến)
    "routing_ms",
    # B3 D4: chỉ số đếm của lịch sử đưa vào lượt này (không chữ, không mã cuộc)
    "n_history_turns", "history_tokens",
    # B4 D9: lượt hỏi lại ({loai, n} — không giá trị) · lượt ghép: số trường người dùng chọn (không giá trị)
    "hoi_lai", "co_truong",
    # B5 (plan B5 bản 7 §3, D14 (d)): có lịch + qua kiểm cuối · số điểm đã xếp · mã vi phạm kiểm cuối (D8) · mã các bước tiến độ đã phát
    "lich_trinh_ok", "lich_trinh_so_diem", "lich_trinh_kiem", "lich_trinh_buoc",
    # B6 D9: câu có mục web · kết quả cổng web · số kết quả Serper · số mã [w n] được trích · mã kiểm cuối hỏng (lần tra: mục `tools` "tra_web")
    "has_web_section", "web_outcome", "web_n_ket_qua", "web_n_ma", "web_kiem",
    # B5b D11: thời tiết — có đưa công cụ, có gọi API (trạng thái, mã lỗi, ms, từ cache), số ngày, số "số ngoài tập" (D8), câu bão / lũ; không chữ
    "thoi_tiet",
    # việc nhỏ 13 (A 08/11): mã lượt ngẫu nhiên của 👍 / 👎 (`api/feedback.py`) ⇒ nối dòng `chat_feedback` với số đo của đúng lượt; không nội dung
    "turn_id",
    # mã bản code đang chạy ⇒ script đếm log chỉ lấy lượt của đúng bản (`scripts/dem_chat_metrics.py --sha`); log dùng chung cho mọi bản + pytest
    "git_sha",
)


def _doc_git_sha() -> str:
    """Mã commit ngắn của thư mục code này (worktree / server tạm tự mang mã của nhánh).

    Ảnh Docker không có git ⇒ người build truyền mã qua biến `HUE_GIT_SHA` (có giá trị thì dùng luôn, không hỏi git);
    không biến, không git ⇒ "khong_ro".
    """
    tu_bien = os.environ.get("HUE_GIT_SHA", "").strip()
    if tu_bien:
        return tu_bien
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=Path(__file__).parent, capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return "khong_ro"
    return out.stdout.strip() if out.returncode == 0 and out.stdout.strip() else "khong_ro"


GIT_SHA = _doc_git_sha()  # đọc một lần lúc nạp module (= lúc server khởi động)


def _so_do_moi(fields) -> dict:
    return dict.fromkeys(fields) | {"git_sha": GIT_SHA}
# Route stream thêm: ms từ lúc nhận request tới lúc gửi sự kiện đầu / mảnh chữ đầu (spec §4.6); chữ ghép từ các `delta` có trùng chữ cuối
# đã chuẩn hóa không (spec §4.3 bước 4, §6 C5 — chỉ là cờ đúng / sai, không ghi chữ).
STREAM_METRIC_FIELDS = METRIC_FIELDS + ("first_event_ms", "first_text_ms", "delta_matches_final",
                                        # 21/11/2026: lượt đã gửi sự kiện `thay_chu` (chữ đã hiện khác chữ cuối ⇒ thay cả ô chữ); None = không
                                        # Từ khi công tắc `giu_chu_toi_kiem` mở (22/11/2026) số này KHÔNG còn nghĩa "người dùng thấy chữ bị thay": lượt lưới
                                        # viết lại không gửi `thay_chu` nữa (chữ giữ chỗ chưa hề hiện ⇒ None), còn lượt "chạy lại một lần" vẫn gửi
                                        # `thay_chu` rỗng ⇒ True dù màn hình chưa có chữ nào. Đếm lưới viết lại: mục `viet_lai_het_luot` trong `tools`.
                                        "thay_chu",
                                        # thí nghiệm tốc độ #6 (plan D2): phần `tro_ly_hue` chạy trước rồi bị bỏ — số lần, USD, bị huỷ giữa chừng
                                        "n_tra_loi_bo", "usd_bo", "bo_huy_giua")

GENERATION_FAILURE_MESSAGE = "Không thể tạo câu trả lời vào lúc này."
INTERNAL_ERROR_MESSAGE = "Đã xảy ra lỗi trong hệ thống. Vui lòng thử lại sau."  # giống handler 500 chung (`api/app.py`)
RETRIEVAL_UNAVAILABLE_MESSAGE = "Hệ thống tra cứu tạm thời không khả dụng."


# Cổng đợt 1 D3: câu gốc cố định của lượt biểu mẫu "Lên kế hoạch"; câu gửi model = câu này + giá trị nút (`ghep_cau`, tất định).
# Chữ `query` trình duyệt gửi kèm biểu mẫu **không** dùng — biểu mẫu không đưa chữ tự do nào vào model.
CAU_BIEU_MAU = "Lên kế hoạch tham quan Huế"


class SuaChon(BaseModel):
    """Sửa lịch bản 2: nút của thẻ chọn điểm thay — id điểm cũ + id điểm mới (hoặc "bo"); code kiểm lại trên lịch đã lưu (id lạ ⇒ không đổi)."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    cu: str = Field(min_length=1, max_length=80)
    moi: str = Field(min_length=1, max_length=80)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    query: str = Field(min_length=1, max_length=500)
    truong: TruongInput | None = None  # B4 D4: giá trị chọn ở nút hỏi lại; `{}` = "Trả lời luôn"
    bieu_mau: bool = False  # cổng đợt 1 D3: lượt từ biểu mẫu — cần `truong` có `so_ngay` (thiếu ⇒ 422)
    sua_chon: SuaChon | None = None  # sửa lịch bản 2: lượt bấm nút thẻ chọn (cờ `sua_lich_v2` tắt ⇒ bỏ qua)

    @model_validator(mode="after")
    def _bieu_mau_can_so_ngay(self):
        if self.bieu_mau and (self.truong is None or self.truong.so_ngay is None):
            raise ValueError("bieu_mau needs truong.so_ngay")
        return self


class SourceResponse(BaseModel):
    id: int
    title: str
    heading_path: list[str]
    excerpts: list[str]
    bai_id: str | None = None  # cổng đợt 1 D7: đường dẫn bài kho (mở trang Khám phá) khi nguồn là một bài của kho; nguồn khác ⇒ null


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceResponse]
    notice: str | None = None  # B1 H4c: dòng "có thể đã thay đổi" (D8)
    turn_id: str | None = None  # B142: mã lượt cho 👍 / 👎 (`api/feedback.py`)
    clarify: dict | None = None  # B4 D8: thẻ hỏi lại (trường + lựa chọn do code dựng)
    lich_trinh: dict | None = None  # B5 D11 / D12: link bản đồ từng điểm + thẻ "Sửa" chọn sẵn (dữ liệu code, không chữ model)
    luu_tru: dict | None = None  # Đợt 7 (P11): dữ liệu lưu trú có kiểu + 3 link OTA + nhãn cứng do code dựng
    web: dict | None = None  # B6 D6: mục "Tham khảo thêm từ web" — chữ đã qua kiểm cuối + nguồn web (link do code); sau câu từ chối của kho
    lap_lich_nhap: dict | None = None  # Đợt 9 Nhịp 2b (`lap_lich_tu_do`): thẻ nháp xác nhận lập lịch từ câu tự do


def error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
    )


# B3 D1: cookie mã cuộc trò chuyện — HttpOnly (JS không đọc), SameSite=Strict, chỉ gửi cho /api. `Secure` theo biến môi trường
# `HUE_COOKIE_SECURE=1` (bản https — spec §7); không đặt ⇒ tắt vì máy User chạy http://127.0.0.1 (trình duyệt không gửi cookie Secure qua http).
CONVERSATION_COOKIE = "conversation_id"
COOKIE_SECURE_ENV = "HUE_COOKIE_SECURE"
REMEMBERED_OUTCOMES = {"success", "out_of_scope", "refusal_no_sources", "max_turns", "hoi_lai", "sua_the", "lam_thay"}  # phương án B G: bỏ "emergency"


def an_toan_cua_luot(trace: AnswerTrace) -> str | None:
    """Câu bản tin chính thức + 112 của lượt — đúng HẰNG SỐ của code, hoặc None. Hai nguồn: (1) lưới cuối câu bão đã đặt vào `notice` của chính lượt;
    (2) lượt SỬA lịch LÀM ĐƯỢC mà không có câu riêng ⇒ thừa hưởng câu của bản lưu trước (cùng một lịch, đã sửa). Lượt biểu mẫu (lịch không có
    `thay_doi`) lập lịch KHÁC ⇒ không thừa hưởng. MỘT hàm cho cả sự kiện ghi chú lẫn bản lưu, để thẻ lịch và file tải về không lệch nhau (soát 20/11)."""
    if tt.CAU_BAO_LU in (trace.notice or ""):
        return tt.CAU_BAO_LU
    thay_doi = ((trace.lich_v2 or {}).get("lich") or {}).get("thay_doi") or ()
    return (trace.lich_luu or {}).get("an_toan") if any(d["duoc"] for d in thay_doi) else None


def an_toan_vao_ghi_chu(trace: AnswerTrace) -> None:
    """Trước khi phát sự kiện ghi chú: câu an toàn THỪA HƯỞNG (xem `an_toan_cua_luot`) vào `notice` của lượt ⇒ thẻ lịch đã sửa, bản in, bản chép, .ics
    (đều đọc ghi chú an toàn của lượt) có câu đó như file PowerPoint. Lượt đã có câu riêng, hoặc không có gì để thừa hưởng ⇒ không đổi gì."""
    an_toan = an_toan_cua_luot(trace)
    if an_toan and an_toan not in (trace.notice or ""):
        trace.notice = f"{an_toan} {trace.notice}" if trace.notice else an_toan


def _dong_da_sua(trace: AnswerTrace, flags: AssistantFlags) -> tuple:
    """Công tắc `sua_lich_hoan_tac`: các dòng \"đã làm\" (do code viết) của một lượt SỬA đã đổi được lịch đang lưu; () khi công tắc tắt, lượt không phải
    lượt sửa, hoặc không dòng nào làm được — lượt như vậy không có gì để hoàn tác."""
    if not getattr(flags, "sua_lich_hoan_tac", False) or trace.lich_luu is None or trace.lich_v2 is None:
        return ()
    return tuple(d["cau"] for d in trace.lich_v2["lich"].get("thay_doi") or () if d["duoc"])


def luu_lich_cua_luot(store, conversation_id: str, trace: AnswerTrace, flags: AssistantFlags) -> None:
    """Sau lượt lịch bản 2 đạt: ghi bản lưu của cuộc. File tải về dựng từ bản lưu ⇒ câu an toàn của lượt phải nằm trong đó (review 19/11)."""
    from llm.len_ke_hoach import luu_sau_luot
    luu, an_toan = luu_sau_luot(trace, flags), an_toan_cua_luot(trace)
    dong = _dong_da_sua(trace, flags) if luu is not None else ()  # lượt sửa đổi được lịch ⇒ kho giữ bản trước để hoàn tác một bước
    # lượt SỬA không đổi được gì (không có bản lưu mới) mà chính lượt đó có câu an toàn ⇒ giữ bản lưu cũ, chỉ thêm câu đó (review E 20/11)
    if luu is None and an_toan and trace.lich_luu is not None and trace.lich_v2 is not None and "thay_doi" in trace.lich_v2["lich"]:
        luu = dict(trace.lich_luu)
    if luu is not None:
        if an_toan:
            luu["an_toan"] = an_toan
        if dong:
            rev = store.luu_lich(conversation_id, luu, truoc=trace.lich_luu, dong=dong)
        else:
            rev = store.luu_lich(conversation_id, luu)
        if rev and trace.lich_v2 and isinstance(trace.lich_v2.get("lich"), dict):
            trace.lich_v2["lich_rev"] = rev
            trace.lich_v2["lich"]["lich_rev"] = rev


def _lich_giao_dien_co_rev(trace: AnswerTrace, flags: AssistantFlags, cau_goc: str) -> dict | None:
    """Đảm bảo sự kiện `lich_trinh` (và `/api/chat`) trả về luôn mang `lich_rev` ở cả `lich` lẫn cấp ngoài khi là lịch v2."""
    kq = lich_cho_giao_dien(trace, flags, cau_goc)
    if kq is not None and kq.get("phien_ban") == 2 and isinstance(kq.get("lich"), dict):
        v = trace.lich_v2 or {}
        rev = kq["lich"].get("lich_rev") or v.get("lich_rev")
        if rev:
            kq["lich"]["lich_rev"] = rev
            kq["lich_rev"] = rev
    return kq


def _start_conversation(request: Request, trace: AnswerTrace, metrics: dict, cau: str) -> str | None:
    """Nhớ bật ⇒ mã cuộc của lượt này (giữ cookie còn hạn, không thì cuộc mới) + đưa lịch sử vào `trace`. Nhớ tắt ⇒ None.
    `cau` = câu gõ của lượt: câu xin liệt kê lại các nơi vừa nêu ⇒ lịch sử lượt này không mang dòng ghi chú tên nơi (`llm/ten_goi_y.py`)."""
    store = getattr(request.app.state, "conversations", None)
    if store is None:
        return None
    conversation_id = store.ensure(request.cookies.get(CONVERSATION_COOKIE))
    trace.history = lich_su_cho_luot(store.history(conversation_id), cau)
    khong_dap = store.history_khong_dap(conversation_id) if getattr(store, "chi_dap_lien_truoc", False) else None
    if khong_dap is not None:  # ô cuối đang mang câu trả lời liền trước ⇒ lõi có lịch sử để lùi khi lượt bị rút vì lỗi trích dẫn (chỉ đường stream dùng)
        trace.lich_su_khong_dap = lich_su_cho_luot(khong_dap, cau)
    metrics["n_history_turns"], metrics["history_tokens"] = len(trace.history), store.tokens_of(trace.history)
    return conversation_id


def _remember(request: Request, conversation_id: str | None, query: str, trace: AnswerTrace, outcome: str | None) -> None:
    """Ghi lượt đã xong vào cuộc (D2): chỉ lượt có câu trả lời cuối — lỗi / ngắt / rút lại không ghi."""
    # B4 D5: lượt hỏi lại không có chữ trả lời nhưng vẫn lưu câu hỏi ⇒ người dùng gõ giá trị bằng chữ ở lượt sau vẫn có câu gốc
    if conversation_id is not None and outcome in REMEMBERED_OUTCOMES and (trace.answer or outcome == "hoi_lai"):
        ghi_chu = ghi_chu_goi_y(trace) if _flags(request.app.state).nho_ten_goi_y and outcome == "success" else ""
        ghi_chu = ghi_chu or ghi_chu_sua_lich(trace)  # lượt sửa lịch (không bao giờ có dòng tên nơi): các dòng kết quả do code viết, để lượt kế không áp lại lệnh
        store = request.app.state.conversations
        dap = (trace.answer if not getattr(store, "chi_dap_lien_truoc", False)
               or dap_duoc_nho(trace, outcome, mo_cho_cuoc_co_lich=_flags(request.app.state).nho_dap_cuoc_co_lich) else "")
        store.append(conversation_id, query, dap, ghi_chu)


def _kiem_truong_v2(body: "ChatRequest", state) -> None:
    """"Lên kế hoạch" bước (a): giá trị mới của `truong` chỉ nhận ở lượt biểu mẫu khi cờ `len_ke_hoach_v2` bật; ngày đi / giới hạn bộ xếp kiểm theo
    ngày Việt Nam. Sai ⇒ đúng lỗi 422 + dòng log như khi thân yêu cầu sai khuôn (handler `api/app.py`) ⇒ cờ tắt không đổi gì với yêu cầu cũ.
    Gọi ở dòng đầu của route, trước khi mở số đo (thân sai khuôn hôm nay cũng không có dòng `chat_metrics`)."""
    if body.truong is None or not co_gia_tri_moi(body.truong):
        return
    flags = _flags(state)
    if not (body.bieu_mau and flags.len_ke_hoach_v2) or loi_v2(body.truong, nl.hom_nay(), flags.so_thich_hien) is not None:
        raise RequestValidationError([{"type": "value_error", "loc": ("body", "truong"), "msg": "truong value not accepted", "input": None}])


def _model_query(body: "ChatRequest", query: str, trace: AnswerTrace, metrics: dict, state) -> str:
    """B4 D4: có giá trị trường ⇒ câu ghép đủ ý gửi model (không hỏi lại lần hai); lần tìm đầu vẫn bằng câu gốc (m-3). Không ⇒ câu gốc.
    Cổng D3: lượt biểu mẫu ⇒ câu gốc là `CAU_BIEU_MAU` (bỏ chữ `query` của trình duyệt); câu này vào lịch sử như câu người dùng."""
    if body.truong is None:
        return query
    if body.bieu_mau:
        trace.bieu_mau, query = True, CAU_BIEU_MAU
    metrics["co_truong"] = len(body.truong.model_dump(exclude_none=True))  # số trường người dùng gửi (không giá trị)
    if body.bieu_mau and _flags(state).len_ke_hoach_v2:  # bản 2: giá trị cũ (giao diện cũ trong bộ đệm) đổi sang khuôn mới; ngày đi dạng ISO
        trace.truong, trace.search_query = doi_sang_moi(body.truong.model_dump(exclude_none=True, mode="json")), query
        return ghep_cau_v2(query, trace.truong)
    trace.truong, trace.search_query = body.truong.model_dump(exclude_none=True), query
    return ghep_cau(query, body.truong)


def _web_payload(trace: AnswerTrace) -> dict | None:
    """B6 D6: dữ liệu mục web cho giao diện — chữ (đã kiểm hoặc câu cố định) + nguồn web được trích (số w n, tiêu đề, tên miền, link do code)."""
    if trace.web is None:
        return None
    return {"outcome": trace.web["outcome"], "text": trace.web["text"],
            "sources": [{"id": s["id"], "title": s["title"] + (f" ({s['ngay']})" if s.get("ngay") else ""), "domain": s["domain"], "link": s["link"]}
                        for s in trace.web["nguon"]]}  # ngày đăng chỉ ở tiêu đề hiện cho người dùng — chuỗi gửi model không đổi


def _tim_web(state):
    return getattr(state, "tim_web", None)


def _can_khoa_cuoc(store, conversation_id: str | None, body: "ChatRequest", flags: AssistantFlags, query: str) -> bool:
    """Bật khóa tuần tự theo cuộc cho các đường có đọc/ghi lịch hoặc nháp lập lịch tự do (chỉ kiểm tra, không tiêu thụ nháp)."""
    if store is None or conversation_id is None:
        return False
    if body.bieu_mau or (flags.sua_lich_v2 and store.lay_lich(conversation_id) is not None):
        return True
    if flags.lap_lich_tu_do:
        co_nhap = getattr(store, "co_nhap_lap_lich", None)
        if callable(co_nhap) and co_nhap(conversation_id):
            return True
        if co_the_lap_lich(query, co_lich_cu=False):
            return True
    return False


def _nap_trang_thai_cuoc(request: Request, conversation_id: str | None, body: "ChatRequest", trace: AnswerTrace, flags: AssistantFlags,
                           *, nap_sua: bool = True) -> None:
    """Nạp lịch đã lưu (`sua_lich_v2` / `lap_lich_tu_do`), gợi ý sửa và nháp lập lịch tự do 1 lượt từ kho cuộc."""
    if conversation_id is None:
        return
    store = request.app.state.conversations
    if (nap_sua and flags.sua_lich_v2) or flags.lap_lich_tu_do:
        trace.lich_luu, trace.rev_lich_cu = store.lay_lich_va_rev(conversation_id)
    if nap_sua and flags.sua_lich_v2:
        trace.sua_chon = None if body.sua_chon is None or trace.lich_luu is None else body.sua_chon.model_dump()
        if flags.sua_lich_them_khong_the:
            trace.goi_y_sua = store.lay_goi_y_sua(conversation_id)
    if flags.lap_lich_tu_do:
        trace.nhap_lap_lich_truoc = store.lay_nhap_lap_lich(conversation_id)


def _luu_nhap_lap_lich_neu_can(request: Request, conversation_id: str | None, trace: AnswerTrace, outcome: str | None, flags: AssistantFlags) -> None:
    """Lưu nháp `thieu_ngay` đúng một lượt kế để người dùng có thể gõ \"3 ngày\" bằng chữ; KHÔNG lưu lịch chính."""
    if (flags.lap_lich_tu_do and conversation_id is not None and outcome == "lap_lich_nhap"
            and trace.lap_lich_nhap and trace.lap_lich_nhap.get("trang_thai") == "thieu_ngay"):
        request.app.state.conversations.luu_nhap_lap_lich(conversation_id, trace.lap_lich_nhap)


def _tra_cache(state, body: "ChatRequest", query: str, trace: AnswerTrace, metrics: dict):
    """Nhớ câu trả lời giữa các cuộc trò chuyện (`api/cache_tra_loi.py`). Trả (kho, bản lưu): kho = None ⇒ lượt này KHÔNG được tra và cũng không
    được lưu (cờ tắt, lượt có lịch sử, lượt từ nút / biểu mẫu / thẻ chọn); bản lưu khác None ⇒ đã trúng, `trace` đã mang chữ + nguồn + ghi chú
    của bản lưu để đường dựng phản hồi sẵn có chạy như mọi lượt. Khoá log `cache` chỉ có ở lượt được tra ("trung" / "truot")."""
    kho = getattr(state, "cache_tra_loi", None)
    flags = _flags(state)
    # `lich_luu`: cuộc đã có lịch thì luôn có lịch sử — vế này để không dựa vào bất biến ngầm đó (review C 20/11)
    if (kho is None or trace.history or trace.lich_luu is not None or body.truong is not None or body.bieu_mau or body.sua_chon is not None
            or (flags.lap_lich_tu_do and (trace.nhap_lap_lich_truoc is not None or co_the_lap_lich(query, co_lich_cu=trace.lich_luu is not None)))):
        return None, None
    ban = kho.lay(query)
    metrics["cache"] = "truot" if ban is None else "trung"
    if ban is not None:
        trace.answer, trace.cited, trace.notice, trace.route = ban.answer, ban.cited, ban.notice, ban.route
    return kho, ban


def _luu_cache(kho, query: str, trace: AnswerTrace, metrics: dict, khong_luu_y_thieu: bool = False) -> None:
    """Sau một lượt "success" được tra mà trượt: lưu nếu là lượt trả lời từ kho thuần (`luot_luu_duoc`).
    `khong_luu_y_thieu` (cờ `web_chi_khi_tu_choi`): lượt nhiều ý còn dòng "Tư liệu chưa có thông tin về…" trước đây có mục web (khi dịch vụ tìm web
    sẵn sàng) nên không được lưu — dịch vụ web không có / hết lượt thì lượt đó TỪNG được lưu (review C 21/11); cờ bật thì lượt đó không còn mục web ⇒ KHÔNG lưu
    trong mọi trường hợp (không để một câu trả lời thiếu ý thành bản lưu cho người sau)."""
    if khong_luu_y_thieu and trace.nhieu_y and co_y_thieu(trace.answer or ""):
        return
    if kho is not None and luot_luu_duoc(trace, bool(metrics["refusal"])):
        kho.luu(query, BanLuu(answer=trace.answer, cited=tuple(trace.cited), notice=trace.notice, route=trace.route))


async def _luot_tu_cache():
    """Lõi của lượt trúng: không có bước nào chạy ⇒ không sự kiện tiến độ, không mảnh chữ; `StreamEvents.finish` phát cả câu một lần."""
    return
    yield  # noqa: unreachable — để hàm là async generator (đường stream cần `aclose`)


def _new_turn_id(request: Request, trace: AnswerTrace, outcome: str | None) -> str | None:
    """B142: mã lượt ngẫu nhiên cho lượt có câu trả lời cuối (đánh giá 👍 / 👎) — không liên quan mã cuộc trò chuyện."""
    turns = getattr(request.app.state, "feedback_turns", None)
    return None if turns is None else turns.add(trace.route, outcome, 0 if trace.cited is None else len(trace.cited))


def _set_cookie(response, conversation_id: str | None) -> None:
    if conversation_id is not None:
        response.set_cookie(CONVERSATION_COOKIE, conversation_id, max_age=TTL_SECONDS, path="/api", httponly=True, samesite="strict",
                            secure=os.getenv(COOKIE_SECURE_ENV, "").strip().lower() in {"1", "true", "yes"})


@router.post("/api/conversation/new")
async def new_conversation(request: Request):
    """"Cuộc trò chuyện mới" (D1): xoá cuộc hiện tại khỏi RAM, đặt mã mới. Nhớ tắt ⇒ không làm gì."""
    store = getattr(request.app.state, "conversations", None)
    response = JSONResponse({"nho_hoi_thoai": store is not None})
    if store is not None:
        _set_cookie(response, store.reset(request.cookies.get(CONVERSATION_COOKIE)))
    return response


@router.post("/api/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, request: Request, response: Response):
    """Điểm ghi số đo duy nhất: mọi nhánh của `_answer`, kể cả exception đi tới handler 500 chung (`api/app.py`), đều có đúng một dòng log.
    Phần suy `outcome` chỉ đọc giá trị kiểu thường; log không được đổi phản hồi."""
    _kiem_truong_v2(body, request.app.state)
    started = time.perf_counter()
    metrics = _so_do_moi(METRIC_FIELDS)
    vet: dict = {}  # sổ vết debug: `_answer` đặt `trace` + câu gửi model vào đây
    try:
        result, conversation_id = await _answer(body, request, metrics, vet)
        _set_outcome(result, metrics)
        # cookie đi theo cả phản hồi lỗi (review C145 m-2): lượt đầu lỗi không để lại cuộc mồ côi, đồng nhất với đường stream
        _set_cookie(result if isinstance(result, JSONResponse) else response, conversation_id)
        return result
    except Exception:
        metrics["outcome"], metrics["status_code"] = "internal_error", 500
        raise
    finally:
        metrics["total_ms"] = elapsed_ms(started)
        logger.info("chat_metrics %s", json.dumps(metrics))
        _ghi_vet(request.app.state, "chat", metrics, vet.get("trace"), body.query, vet.get("query"))


def _ghi_vet(state, duong: str, metrics: dict, trace, cau_go: str, cau_model) -> None:
    """Sổ vết debug (`core/so_vet.py`, chỉ khi cờ `so_vet` bật). Bọc cả bước đọc cờ: không lỗi nào ở đây được đi ra route."""
    try:
        so_vet.ghi(_flags(state).so_vet, duong, metrics, trace, cau_go, cau_model)
    except Exception as exc:
        logger.warning("so_vet failed: %s", type(exc).__name__)


def _set_outcome(response, metrics: dict) -> None:
    if isinstance(response, JSONResponse):  # mọi lỗi của route đều qua error_response(...)
        metrics["status_code"] = response.status_code
        if metrics["outcome"] is None:
            metrics["outcome"] = json.loads(response.body)["error"]["code"]
    else:
        metrics["status_code"] = 200
        metrics["turn_id"] = response.turn_id
        if metrics["refusal"] is None:  # lượt có chữ model: `_answer` đã đặt trên chữ model (review C m-1)
            metrics["refusal"] = response.answer.strip() in REFUSAL_ANSWERS
        if metrics["outcome"] is None:
            metrics["outcome"] = "success"


async def _answer(body: ChatRequest, request: Request, metrics: dict, vet: dict):
    """Trả (phản hồi, mã cuộc trò chuyện hoặc None). Lỗi trước khi vào cuộc ⇒ không mã."""
    query = body.query.strip()
    if not query:
        return error_response(422, "invalid_request", "Yêu cầu không hợp lệ."), None

    state = request.app.state
    if body.bieu_mau and not _flags(state).lich_trinh_bieu_mau:
        return _bieu_mau_off(), None
    recorder = get_current_recorder()
    not_ready = _retrieval_not_ready(state, recorder)
    if not_ready is not None:
        return not_ready, None

    trace = AnswerTrace()
    conversation_id = _start_conversation(request, trace, metrics, query)
    raw_query = query
    query = _model_query(body, query, trace, metrics, state)
    flags = _flags(state)
    store = getattr(state, "conversations", None)
    need_lock = _can_khoa_cuoc(store, conversation_id, body, flags, query)
    lock_cm = store.lay_lock(conversation_id) if need_lock else contextlib.nullcontext()
    async with lock_cm:
        if need_lock and store is not None:
            trace.history = lich_su_cho_luot(store.history(conversation_id), raw_query)
        _nap_trang_thai_cuoc(request, conversation_id, body, trace, flags, nap_sua=False)
        vet.update(trace=trace, query=query)
        sua_loi = lambda message: loi_bao_luoi_cuoi(body.query, message, flags, trace.history, trace.thoi_tiet_ctx)  # noqa: E731
        kho_cache, ban_luu = _tra_cache(state, body, query, trace, metrics)
        try:
            if ban_luu is None:  # trúng bản lưu ⇒ không tìm kho, không gọi model; phần dựng phản hồi bên dưới chạy như mọi lượt
                await answer_turn(query, state.retrieval_service, state.context_builder, _ready_generator(state), trace, flags, recorder,
                                  _tim_web(state))
        except (RetrievalDependencyError, GeneratorNotReadyError, GenerationError) as exc:
            trace.vet["loi"] = repr(exc)[:500]
            return _error_response_for(exc, recorder, metrics, sua_loi), conversation_id
        finally:
            _copy_trace_metrics(trace, metrics)  # cả khi lỗi: bước nào đã chạy thì có số đo của bước đó
        luoi_cuoi_bao(body.query, trace, flags)  # lưới cuối câu bão: như đường stream

        if trace.fixed_outcome is not None:
            metrics["outcome"] = trace.fixed_outcome  # câu cố định / từ chối trước model: không qua kiểm citation
            metrics["refusal"] = chu_cua_model(trace).strip() in REFUSAL_ANSWERS  # như đường stream: không tính phần code nối sau câu từ chối
            _remember(request, conversation_id, query, trace, trace.fixed_outcome)
            _luu_nhap_lap_lich_neu_can(request, conversation_id, trace, trace.fixed_outcome, flags)
            if trace.lap_lich_nhap is not None:
                return ChatResponse(answer="", sources=[], lap_lich_nhap=trace.lap_lich_nhap), conversation_id
            if trace.clarify is not None:  # B4: lượt hỏi lại — không chữ, không mã đánh giá
                return ChatResponse(answer="", sources=[], clarify=trace.clarify), conversation_id
            return ChatResponse(answer=trace.answer, sources=[], turn_id=_new_turn_id(request, trace, trace.fixed_outcome),
                                web=_web_payload(trace), notice=trace.notice), conversation_id

        if trace.citation_error is not None:
            logger.error("Citation integrity failed")
            if recorder:
                recorder.record_error("citation_integrity_failed")
            return error_response(
                500,
                "citation_integrity_error",
                sua_loi(_loi_trich_dan(trace)),
            ), conversation_id

        if recorder:
            recorder.mark_success()

        _remember(request, conversation_id, query, trace, "success")
        metrics["refusal"] = normalize_citations(chu_cua_model(trace)).strip() in REFUSAL_ANSWERS
        if ban_luu is None:
            _luu_cache(kho_cache, query, trace, metrics, flags.web_chi_khi_tu_choi)
        if flags.sua_lich_v2 and conversation_id is not None and trace.lich_v2 is not None:
            luu_lich_cua_luot(store, conversation_id, trace, flags)
        return ChatResponse(answer=normalize_citations(trace.answer), sources=_source_responses(trace.cited, _bai_ids(state)), notice=trace.notice,
                            turn_id=_new_turn_id(request, trace, "success"),
                            lich_trinh=_lich_giao_dien_co_rev(trace, flags, trace.search_query or query),
                            luu_tru=luu_tru_cho_giao_dien(trace), web=_web_payload(trace)), conversation_id


def _bieu_mau_off() -> JSONResponse:
    """Cờ `lich_trinh_bieu_mau` tắt ⇒ đường biểu mẫu không có (giao diện ẩn biểu mẫu theo `/api/tinh_nang`)."""
    return error_response(404, "not_found", "Tính năng này chưa bật.")


# ---------- Phần trước model, chung cho hai route ----------

def _ready_generator(state):
    return state.generator if getattr(state, "generator_ready", False) else None


def _flags(state) -> AssistantFlags:
    return getattr(state, "assistant_flags", None) or AssistantFlags()


def _retrieval_not_ready(state, recorder) -> JSONResponse | None:
    if getattr(state, "retrieval_ready", False):
        return None
    if recorder:
        recorder.record_error("retrieval_unavailable")
    return error_response(
        getattr(state, "retrieval_error_status", 503),
        getattr(state, "retrieval_error_code", "retrieval_unavailable"),
        getattr(
            state,
            "retrieval_error_message",
            "Hệ thống tra cứu tạm thời không khả dụng.",
        ),
    )


def _error_response_for(exc: Exception, recorder, metrics: dict, sua_loi=None) -> JSONResponse:
    """Lỗi có kiểu của lõi ⇒ phản hồi JSON (route stream chỉ gặp 3 lớp đầu: lỗi sinh của nó xảy ra sau khi luồng đã mở). `sua_loi`: lưới cuối câu bão
    (`loi_bao_luoi_cuoi`) — lượt bão / lũ thì lời báo mang thêm câu bản tin chính thức + 112."""
    sua_loi = sua_loi or (lambda message: message)
    if isinstance(exc, RetrievalDependencyError):
        logger.error("Retrieval dependency error")
        if recorder:
            recorder.record_error("retrieval_unavailable")
        return error_response(503, "retrieval_unavailable", sua_loi(RETRIEVAL_UNAVAILABLE_MESSAGE))
    if isinstance(exc, GeneratorNotReadyError):
        if recorder:
            recorder.record_error("generation_unavailable")
        return error_response(502, "generation_unavailable", sua_loi(GENERATION_FAILURE_MESSAGE))
    metrics["outcome"] = "generation_failed"  # GenerationError: cùng mã 502 với "chưa sẵn sàng", nhưng đã gọi model rồi lỗi
    logger.error("Answer generation failed")
    if recorder:
        recorder.record_error("generation_failed")
    return error_response(502, "generation_unavailable", sua_loi(GENERATION_FAILURE_MESSAGE))


def _bai_ids(state):
    """Cổng D7: tập đường dẫn bài kho (nạp lúc khởi động — `api/routes/cong.py`); chưa nạp ⇒ rỗng (mọi `bai_id` null)."""
    return getattr(state, "kham_pha", None) or {}


def _source_responses(cited, bai_ids=()) -> list[SourceResponse]:
    return [
        SourceResponse(
            id=source.id,
            title=source.title,
            heading_path=list(source.heading_path),
            # soát khác hãng 22/11: đoạn trích của nguồn "Tin bão / lũ chính thức" là chữ DẶN MODEL (`tt.KET_QUA_BAO_LU`) ⇒ người dùng mở nguồn sẽ đọc thấy
            # lời dặn nội bộ. Giao diện nhận câu bản tin chính thức + 112 đang dùng; chữ model đã nhận không đổi.
            # cùng loại (phiên đo đếm 22/11): dòng `nl.GHI_CHU_NAM` trong nguồn lịch dương – âm là lời dặn model ⇒ không gửi giao diện; các dòng ngày giữ nguyên
            excerpts=([tt.CAU_BAO_LU] if source.title == tt.TIEU_DE_NGUON_BAO_LU and source.source == tt.NGUON_SOURCE
                      else [doan for doan in source.excerpts if doan != nl.GHI_CHU_NAM]),
            bai_id=source.source if source.source in bai_ids else None,
        )
        for source in cited
    ]


def _thoi_tiet_metrics(trace: AnswerTrace) -> dict | None:
    if trace.thoi_tiet_ctx is None:
        return None
    goi = trace.thoi_tiet or (trace.lich or {}).get("thoi_tiet")
    # Lượt SỬA lịch chỉ mang dấu `bao_lu_model` chép từ đường thường đã huỷ (`_giu_dau_bao_lu`) — không có `co_cong_cu` / `bao_lu`: đọc cứng ở đây từng
    # văng KeyError trong `finally` của đường stream ⇒ lượt không được ghi nhớ, không có dòng `chat_metrics` (đo bù model cũ 23/11).
    # Bộ dấu đủ khoá (mọi lượt khác) ⇒ số đo y như trước.
    ctx = trace.thoi_tiet_ctx
    return {"cong_cu": ctx.get("co_cong_cu", False), "bao_lu": ctx.get("bao_lu", bool(ctx.get("bao_lu_model"))), "goi": goi is not None,
            "trang_thai": None if goi is None else goi["trang_thai"], "loi": None if goi is None else goi["loi"],
            "ms": None if goi is None else goi["ms"], "tu_cache": None if goi is None else goi["tu_cache"],
            "n_ngay": (trace.thoi_tiet or {}).get("n_ngay"), "so_ngoai_tap": None if trace.thoi_tiet_kiem is None else len(trace.thoi_tiet_kiem)}


_LOAI_LOI_KIEM = (("Grounded answer has no citation", "khong_trich_dan"), ("Fallback answer must not contain citations", "tu_choi_kem_trich_dan"),
                  ("Unknown citation IDs", "ma_nguon_la"), ("itinerary check failed", "kiem_lich"), ("weather numbers without source", "so_thoi_tiet"),
                  ("distance numbers without source", "so_khoang_cach"), ("lodging ", "gia_phong_luu_tru"))


def loai_loi_kiem(exc: Exception | None) -> str | None:
    """Mã loại của lỗi kiểm sau khi viết (`trace.citation_error`) — đọc từ đầu lời lỗi do chính code mình đặt; lời lạ ⇒ "khac"; không lỗi ⇒ None."""
    if exc is None:
        return None
    return next((ma for dau, ma in _LOAI_LOI_KIEM if str(exc).startswith(dau)), "khac")


def _copy_trace_metrics(trace: AnswerTrace, metrics: dict) -> None:
    if trace.sua is not None:  # sửa lịch bản 2: chỉ số đếm (số hành động, áp được, không đổi được, có thẻ chọn) — không chữ
        metrics["sua_lich"] = trace.sua
    metrics.update(
        search_ms=trace.search_ms, dense_ms=trace.dense_ms, context_ms=trace.context_ms,
        n_context_sources=None if trace.packed is None else len(trace.packed.sources),
        generation_ms=trace.generation_ms, citation_ms=trace.citation_ms,
        n_cited_sources=None if trace.cited is None else len(trace.cited),
        route=trace.route, usd=turn_usd(trace), n_llm_calls=len(trace.llm_calls), llm_calls=trace.llm_calls, tools=trace.tools,
        route_error=trace.route_error, emergency_by=trace.emergency_by, routing_ms=trace.routing_ms, n_history_turns=len(trace.history),
        hoi_lai=None if trace.clarify is None else {"loai": trace.clarify["loai"], "n": len(trace.clarify["truong"])},
        lich_trinh_ok=None if trace.lich is None else not trace.lich_kiem and trace.citation_error is None,
        lich_trinh_so_diem=None if trace.lich is None else len(trace.lich["nguon"]),
        lich_trinh_kiem=trace.lich_kiem, lich_trinh_buoc=[b["buoc"] for b in trace.buoc_lich] or None,
        today=None if trace.today is None else trace.today.split(", ")[-1].split(" ")[0],  # chỉ "dd/mm/yyyy"
        has_web_section=trace.web is not None and trace.web["outcome"] == "co_muc",
        web_outcome=None if trace.web is None else trace.web["outcome"], web_n_ket_qua=None if trace.web is None else trace.web["n_ket_qua"],
        web_n_ma=None if trace.web is None else trace.web["n_ma"], web_kiem=None if trace.web is None else trace.web["kiem"],
        thoi_tiet=_thoi_tiet_metrics(trace), loi_kiem=loai_loi_kiem(trace.citation_error),
        kiem_so_go=None if trace.kiem_so_go is None else {
            "nac": trace.kiem_so_go["nac"], "n_thoi_tiet": len(trace.kiem_so_go["thoi_tiet"]), "n_khoang_cach": len(trace.kiem_so_go["khoang_cach"]),
            "so_ky_tu_go": trace.kiem_so_go["so_ky_tu_go"]},
    )
    if trace.cuu_max_turns is not None:  # Đợt 1A (`cuu_max_turns`): tách riêng lượt cứu chạm trần để không trộn với lượt bình thường
        metrics["cuu_max_turns"] = trace.cuu_max_turns
    if trace.nhieu_y:  # cờ `cau_nhieu_y` + câu ≥ 2 vế hỏi ⇒ luật theo ý đã chạy; chi_y_thieu = chỉ còn dòng ý thiếu ⇒ đổi thành câu từ chối.
        # Khoá chỉ có khi luật chạy (câu một ý / cờ tắt ⇒ dòng log như cũ) — đọc log là biết câu có đi luật mới không (review E m-3).
        # n_y_thieu (21/11/2026): số dòng "Tư liệu chưa có thông tin về…" người dùng thấy ở lượt này — một con số, không chữ
        metrics.update(nhieu_y=True, chi_y_thieu=trace.chi_y_thieu, n_y_thieu=so_y_thieu(trace.answer or ""))
    if trace.lich_v2 is not None:  # "Lên kế hoạch" bản 2: khoá chỉ có ở lượt bản 2 (cờ tắt ⇒ dòng log như cũ); chỉ số đếm, không chữ
        v = trace.lich_v2
        metrics.update(lich_trinh_ok=not v["loi_khung"] and trace.citation_error is None, lich_trinh_so_diem=len(lt2.moi_muc(v["lich"])),
                       lich_trinh_kiem=v["loi_khung"], lich_v2={"so_cau_du_phong": v.get("so_cau_du_phong"), "loi_cau": v.get("loi_cau"),
                                                              "loi_model": v.get("loi_model"), "co_ngay_di": bool(v["lich"]["tham_so"]["ngay_di"])})
    if trace.generated is not None:
        # getattr như EvidenceRecorder: route chỉ đòi `generated.text`; thiếu trường usage thì log None, không đổi phản hồi (B68 m-4)
        metrics.update({field: getattr(trace.generated, field, None)
                        for field in ("model", "input_tokens", "output_tokens", "reasoning_tokens", "cache_write_tokens", "cached_tokens")})


# ---------- Route stream ----------

@router.post("/api/chat/stream")
async def chat_stream(body: ChatRequest, request: Request):
    """Lỗi trước luồng: chỉ còn "chưa sẵn sàng" (tìm kho / generator) ⇒ JSON mã + thân như `/api/chat`, dòng log ghi ở đây. Qua hết ⇒ mở
    luồng SSE; định tuyến + tìm kho chạy **trong** luồng (Phase 9 B1 D6 — đổi cố ý: lỗi Qdrant giữa lượt ⇒ sự kiện `error` mang đúng câu 503 cũ).
    `_answer_events` tự ghi dòng log ở `finally` của nó ⇒ vẫn đúng một dòng mỗi lần gọi."""
    _kiem_truong_v2(body, request.app.state)
    started = time.perf_counter()
    metrics = _so_do_moi(STREAM_METRIC_FIELDS)
    stream_opened = False
    try:
        query = body.query.strip()
        if not query:
            response = error_response(422, "invalid_request", "Yêu cầu không hợp lệ.")
            _set_outcome(response, metrics)
            return response
        state = request.app.state
        if body.bieu_mau and not _flags(state).lich_trinh_bieu_mau:
            response = _bieu_mau_off()
            _set_outcome(response, metrics)
            return response
        recorder = get_current_recorder()
        response = _retrieval_not_ready(state, recorder)
        if response is not None:
            _set_outcome(response, metrics)
            return response

        generator = _ready_generator(state)
        if generator is None:
            response = _error_response_for(GeneratorNotReadyError("generator is not ready"), recorder, metrics)
            _set_outcome(response, metrics)
            return response

        trace = AnswerTrace()
        conversation_id = _start_conversation(request, trace, metrics, query)
        raw_query = query
        query = _model_query(body, query, trace, metrics, state)
        flags = _flags(state)
        store = getattr(state, "conversations", None)
        need_lock = _can_khoa_cuoc(store, conversation_id, body, flags, query)
        conv_lock = store.lay_lock(conversation_id) if need_lock else None
        kho_cache = ban_luu = None

        def prep_turn():
            nonlocal kho_cache, ban_luu
            if need_lock and store is not None:
                trace.history = lich_su_cho_luot(store.history(conversation_id), raw_query)
            _nap_trang_thai_cuoc(request, conversation_id, body, trace, flags)
            kho_cache, ban_luu = _tra_cache(state, body, query, trace, metrics)
            return _luot_tu_cache() if ban_luu is not None else answer_turn_stream_parallel(
                query, state.retrieval_service, state.context_builder, generator, trace, flags, recorder, _tim_web(state))

        turn = None if conv_lock is not None else prep_turn()
        cau_goc = trace.search_query or query

        def remember() -> None:  # gọi trước khi phát `done` (hoặc ở `finally` khi chưa commit)
            _remember(request, conversation_id, query, trace, metrics["outcome"])
            if ban_luu is None and metrics["outcome"] == "success":
                _luu_cache(kho_cache, query, trace, metrics, flags.web_chi_khi_tu_choi)
            _luu_nhap_lap_lich_neu_can(request, conversation_id, trace, metrics["outcome"], flags)
            if flags.sua_lich_v2 and conversation_id is not None and metrics["outcome"] == "success":
                luu_lich_cua_luot(request.app.state.conversations, conversation_id, trace, flags)
                if flags.sua_lich_them_khong_the and trace.goi_y_moi:
                    request.app.state.conversations.luu_goi_y_sua(conversation_id, trace.goi_y_moi)


        response = StreamingResponse(
            _answer_events(turn, trace, metrics, started, remember, lambda: _new_turn_id(request, trace, metrics["outcome"]),
                           lambda: _lich_giao_dien_co_rev(trace, flags, cau_goc), _bai_ids(state),
                           ghi_vet=lambda: _ghi_vet(state, "chat_stream", metrics, trace, body.query, query),
                           luoi_cuoi=lambda: luoi_cuoi_bao(body.query, trace, flags),
                           sua_loi=lambda message: loi_bao_luoi_cuoi(body.query, message, flags, trace.history, trace.thoi_tiet_ctx),
                           commit_truoc_done=remember, conv_lock=conv_lock, prep_turn=prep_turn if conv_lock is not None else None),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
        _set_cookie(response, conversation_id)
        stream_opened = True
        return response
    except Exception:
        metrics["outcome"], metrics["status_code"] = "internal_error", 500
        raise
    finally:
        if not stream_opened:
            metrics["total_ms"] = elapsed_ms(started)
            logger.info("chat_metrics %s", json.dumps(metrics))


def _notice_event(trace: AnswerTrace) -> bytes:
    """Sự kiện `notice`. Ghi chú có câu bản tin chính thức + 112 (lưới cuối câu bão) được TÁCH riêng vào `an_toan`: giao diện vẽ nó đậm và, ở lượt có lịch,
    đặt lên ĐẦU khung lịch (người hỏi "có cảnh báo gì không" phải thấy trước lịch); `text` chỉ còn ghi chú thường ("có thể đã thay đổi"…), có thể rỗng."""
    if trace.luu_y_nguon and trace.luu_y_nguon in trace.notice:  # cờ `noi_dong_tam_ngung`: câu an toàn chép từ nguồn cũng vào `an_toan` (vẽ nổi)
        an_toan = [c for c in (tt.CAU_BAO_LU, trace.luu_y_nguon) if c in trace.notice]
        text = trace.notice
        for c in an_toan:
            text = text.replace(c, "", 1)
        return sse_event("notice", {"text": " ".join(text.split()), "an_toan": " ".join(an_toan)})
    if tt.CAU_BAO_LU not in trace.notice:
        return sse_event("notice", {"text": trace.notice})
    return sse_event("notice", {"text": trace.notice.replace(tt.CAU_BAO_LU, "", 1).strip(), "an_toan": tt.CAU_BAO_LU})


def _loi_trich_dan(trace: AnswerTrace) -> str:
    """Lời báo khi câu trả lời bị rút lại vì lỗi trích dẫn. Lượt bão / lũ: giao diện xoá hết chữ đã hiện, kể cả câu chỉ bản tin chính thức + 112 do code
    nối ⇒ lời báo mang câu đó đi cùng (soát khác hãng 18/11)."""
    loi = "Câu trả lời không đáp ứng yêu cầu trích dẫn."
    return f"{loi}\n\n{tt.CAU_BAO_LU}" if tt.CAU_BAO_LU in (trace.thoi_tiet_noi or "") else loi


def sse_event(event: str, data: dict | list) -> bytes:
    return format_sse_event(event=event, data_str=json.dumps(data, ensure_ascii=False))


class StreamEvents:
    """Dựng sự kiện SSE của một lượt stream và điền `outcome` / mốc thời gian vào `metrics` (spec §4.4, §4.6). Không gọi model ⇒ test
    được bằng chữ có sẵn; `_answer_events` chỉ nối nó với luồng model."""

    def __init__(self, metrics: dict, started: float, new_turn_id=None, lich=None, bai_ids=(), sua_loi=None) -> None:
        self.metrics = metrics
        self.sua_loi = sua_loi or (lambda message: message)  # lưới cuối câu bão: lời báo lỗi của lượt bão / lũ mang thêm câu 112
        self.bai_ids = bai_ids  # cổng D7: `bai_id` của nguồn
        self.started = started
        self.new_turn_id = new_turn_id  # B142: cấp mã lượt (đánh giá 👍 / 👎) ở `done` của lượt có câu trả lời cuối; None ⇒ `done` như cũ
        self.lich = lich  # B5: dựng dữ liệu sự kiện `lich_trinh` (link bản đồ + thẻ Sửa) khi lượt có lịch qua kiểm; None ⇒ không có sự kiện
        self.seq = 0
        self.shown: list[str] = []  # các mảnh chữ đã gửi

    def status(self, data: dict) -> bytes:
        if self.metrics["first_event_ms"] is None:
            self.metrics["first_event_ms"] = elapsed_ms(self.started)
        if "bai" in data:  # sự kiện `searched`: các bài đã tìm thấy ⇒ cùng khuôn với danh sách nguồn (`title`, `bai_id` mở trang Khám phá; không phải bài của cổng ⇒ null)
            data = {**data, "bai": [{"title": b["title"], "bai_id": b["source"] if b["source"] in self.bai_ids else None} for b in data["bai"]]}
        return sse_event("status", data)

    def delta(self, text: str) -> bytes:
        if self.metrics["first_text_ms"] is None:
            self.metrics["first_text_ms"] = elapsed_ms(self.started)
        self.shown.append(text)
        self.seq += 1
        return sse_event("delta", {"seq": self.seq, "text": text})

    def thay_chu(self, text: str) -> bytes:
        """Chữ đã hiện KHÔNG phải phần đầu của chữ cuối (code gỡ một câu sau khi kiểm) ⇒ một sự kiện mang CẢ chữ cuối; giao diện thay ô chữ bằng
        nó. Dùng chung cho mọi chỗ code sửa chữ model sau khi đã phát — không riêng phép kiểm số."""
        self.shown = [text]
        self.metrics["thay_chu"] = True
        return sse_event("thay_chu", {"text": text})

    def lich_v2(self, kind: str, data: dict) -> bytes:
        """"Lên kế hoạch" bản 2: `lich_khung` / `lich_cau` / `lich_xong` — mốc ms của khung hiện và đủ câu (plan đợt 1 §5: đo bằng hai mốc mới)."""
        if kind in ("lich_khung", "lich_xong"):
            self.metrics[f"{kind}_ms"] = elapsed_ms(self.started)
        return sse_event(kind, data)

    def done(self, answered: bool = False) -> bytes:
        data = {"outcome": self.metrics["outcome"]}
        if self.metrics.get("refusal") and self.metrics["outcome"] not in ("out_of_scope", "lam_thay"):  # câu nói thật giới hạn đã tự chỉ cách làm
            data["tu_choi_kho"] = True  # việc nhỏ (5) 08/11: kho không đủ ⇒ giao diện hiện gợi ý cách hỏi do code viết sẵn (không gọi model)
        if answered and self.new_turn_id is not None:
            data["turn_id"] = self.metrics["turn_id"] = self.new_turn_id()
        return sse_event("done", data)

    def fixed(self, trace: AnswerTrace) -> list[bytes]:
        """Câu cố định (khẩn cấp, ngoài phạm vi, từ chối khi ngữ cảnh không có nguồn) — chữ đã ra một `delta`; không kiểm citation."""
        self.metrics["outcome"] = trace.fixed_outcome
        self.metrics["refusal"] = chu_cua_model(trace).strip() in REFUSAL_ANSWERS  # trên chữ trước phần code nối (lượt bão / lũ chạm trần có câu 112 nối sau)
        self.metrics["delta_matches_final"] = "".join(self.shown).strip() == trace.answer.strip()
        if trace.lap_lich_nhap is not None:  # Đợt 9 Nhịp 2b: thẻ nháp xác nhận lập lịch tự do (chưa lưu lịch)
            return [sse_event("lap_lich_nhap", trace.lap_lich_nhap), self.done()]
        if trace.clarify is not None:  # B4 D8: lượt hỏi lại ⇒ thẻ nút, không chữ, không mã đánh giá
            return [sse_event("clarify", trace.clarify), self.done()]
        notice = [] if trace.notice is None else [_notice_event(trace)]  # câu cố định chỉ có dòng ghi chú khi lưới cuối câu bão đặt
        return [sse_event("sources", []), *self._web(trace), *notice, self.done(answered=True)]

    @staticmethod
    def _web(trace: AnswerTrace) -> list[bytes]:
        """B6 D6: mục web một sự kiện `web`, sau `sources` (chữ đã kiểm cuối — không stream từng chữ)."""
        payload = _web_payload(trace)
        return [] if payload is None else [sse_event("web", payload)]

    def finish(self, trace: AnswerTrace) -> list[bytes]:
        """Sau kiểm citation: qua ⇒ `sources` (chỉ nguồn được trích) [+ `notice` H4c]; hỏng ⇒ `error` để giao diện rút lại chữ (D3 (a))."""
        final = normalize_citations(trace.answer)
        self.metrics["refusal"] = normalize_citations(chu_cua_model(trace)).strip() in REFUSAL_ANSWERS  # review C m-1: trên chữ model
        # Lưới cuối (19/11): model phát nhiều khối chữ trong một lần trả lời mà khối đầu không phải `{"answer":"…"}` (hoặc answer rỗng) ⇒ bộ bóc
        # chữ không ra mảnh nào dù chữ cuối hợp lệ ⇒ lượt "success" không có chữ. Chưa phát mảnh nào ⇒ phát cả câu một lần, trước `sources`.
        # Soát khác hãng 20/11: khối đầu là một `{"answer":"…"}` NGẮN đã đóng, chữ cuối dài hơn ⇒ người dùng chỉ thấy khúc đầu (phần thiếu có thể là câu
        # cảnh báo của nguồn). Chữ đã phát là TIỀN TỐ của chữ cuối ⇒ phát nốt phần đuôi; không phải tiền tố ⇒ từ 21/11/2026 gửi `thay_chu` mang cả chữ
        # cuối (trước đó: không gửi gì, người dùng giữ bản đã hiện — 0 / 303 lượt thật 19–21/11 rơi vào đây; nay code có đường gỡ câu sau khi kiểm).
        da_phat_raw = "".join(self.shown)
        if trace.citation_error is not None or not final.strip():
            bu = []
        elif not da_phat_raw.strip():  # chưa phát mảnh nào, HOẶC mới phát toàn khoảng trắng (soát đợt sửa 20/11: khối đầu `{"answer":" "}` ⇒ ô trả lời trống mà lượt "success")
            bu = [self.delta(final)]
        elif final.startswith(da_phat_raw):
            bu = [self.delta(final[len(da_phat_raw):])] if len(final) > len(da_phat_raw) else []
        else:
            bu = [self.thay_chu(final)]
        self.metrics["delta_matches_final"] = "".join(self.shown).strip() == final.strip()
        if trace.citation_error is not None:
            logger.error("Citation integrity failed")
            self.metrics["outcome"] = "retracted"
            events = [sse_event("error", {"code": "citation_integrity_error",
                                          "message": self.sua_loi(_loi_trich_dan(trace)), "after_text": bool(self.shown)})]
        else:
            self.metrics["outcome"] = "success"
            events = bu + [sse_event("sources", [source.model_dump() for source in _source_responses(trace.cited, self.bai_ids)])]
            if trace.notice is not None:
                events.append(_notice_event(trace))
            lich = None if self.lich is None else self.lich()
            if lich is not None:  # B5 D11 / D12: dữ liệu có cấu trúc, sau `sources` (chỉ khi lịch qua kiểm)
                events.append(sse_event("lich_trinh", lich))
            luu_tru = luu_tru_cho_giao_dien(trace)
            if luu_tru is not None:
                events.append(sse_event("luu_tru", luu_tru))
            events += self._web(trace)
        return events + [self.done(answered=trace.citation_error is None)]

    def failure(self, exc: Exception) -> list[bytes]:
        """Lỗi sau khi luồng đã mở ⇒ `error` + `done`; đã hiện chữ thì giao diện xóa hết (D3 (b)). Lỗi tìm kho / ngữ cảnh giữa lượt (B1 D6)
        mang đúng mã + câu như JSON trước luồng hôm nay (`_error_response_for`)."""
        logger.error("Answer stream failed: %s", type(exc).__name__)  # chỉ tên lớp lỗi, không thông điệp (có thể chứa nội dung)
        if isinstance(exc, RetrievalDependencyError):
            code, message = "retrieval_unavailable", RETRIEVAL_UNAVAILABLE_MESSAGE
        elif isinstance(exc, (TimeoutError, AgentsException, OpenAIError, GenerationError, GeneratorNotReadyError)):
            code, message = "generation_unavailable", GENERATION_FAILURE_MESSAGE
        else:
            code, message = "internal_error", INTERNAL_ERROR_MESSAGE
        if self.shown:
            self.metrics["outcome"] = "stream_error_after_text"
        else:
            self.metrics["outcome"] = {"generation_unavailable": "generation_failed"}.get(code, code)
        return [sse_event("error", {"code": code, "message": self.sua_loi(message), "after_text": bool(self.shown)}), self.done()]


async def _answer_events(turn, trace: AnswerTrace, metrics: dict, started: float, remember=None, new_turn_id=None, lich=None, bai_ids=(),
                         ghi_vet=None, luoi_cuoi=None, sua_loi=None, commit_truoc_done=None, conv_lock=None, prep_turn=None):
    """Chuỗi sự kiện SSE của một lượt: đổi sự kiện của lõi (`answer_turn_stream`) ra `status … delta … sources | error [notice] … done`
    (spec streaming §4.1, §4.4). Tự bắt mọi `Exception` rồi phát `error` + `done`. Người dùng ngắt ⇒ không gửi gì thêm, raise lại.
    `finally`: đóng lõi **trong vùng che** (lõi ghi `llm_calls`, tự huỷ + đọc nốt có hạn giờ) rồi mới ghi dòng log — chỉ có `await` được che
    trước dòng log, nên ý spec streaming §4.5 (anyio không huỷ mất dòng log) giữ nguyên (C132 m-1)."""
    metrics["status_code"] = 200
    stream = StreamEvents(metrics, started, new_turn_id, lich, bai_ids, sua_loi)
    da_commit = False

    def _commit_once() -> None:
        nonlocal da_commit
        if da_commit:
            return
        fn = commit_truoc_done if commit_truoc_done is not None else remember
        if fn is not None:
            da_commit = True
            fn()

    lock_cm = conv_lock if conv_lock is not None else contextlib.nullcontext()
    async with lock_cm:
        try:
            if prep_turn is not None:
                turn = prep_turn()
            async for kind, data in turn:
                # `thay_chu` từ lõi (lượt chạy lại sau khi bị rút — cờ `nho_cau_tra_loi`): thay cả ô chữ đã hiện; đi qua `stream.thay_chu` để sổ chữ đã phát về đúng
                yield (stream.status(data) if kind == "status" else stream.delta(data) if kind == "delta" else stream.thay_chu(data) if kind == "thay_chu"
                       else stream.lich_v2(kind, data))
            if luoi_cuoi is not None:
                luoi_cuoi()  # lưới cuối câu bão: sau khi lõi xong, trước `sources` / `notice` / `done`
            an_toan_vao_ghi_chu(trace)  # lượt sửa lịch làm được thừa hưởng câu an toàn của bản lưu trước — trước khi phát `notice`
            tail = stream.fixed(trace) if trace.fixed_outcome is not None else stream.finish(trace)
            _commit_once()
            for event in tail:
                yield event
        except (asyncio.CancelledError, GeneratorExit):
            # Ngắt khi đang chờ model ⇒ CancelledError; ngắt đúng lúc đang đứng ở `yield` ⇒ Starlette bỏ dở, generator bị đóng ⇒ GeneratorExit.
            metrics["outcome"] = "client_disconnected"  # token để None: lần hủy không có usage (spec §4.5)
            raise
        except Exception as exc:
            trace.vet["loi"] = repr(exc)[:500]  # sổ vết debug (RAM); `chat_metrics` vẫn chỉ ghi tên lớp lỗi
            for event in stream.failure(exc):
                yield event
        finally:
            metrics["total_ms"] = elapsed_ms(started)  # như B0: thời gian người dùng thấy, chưa tính đọc nốt
            try:
                if turn is not None:
                    with anyio.CancelScope(shield=True):  # vùng che: anyio không huỷ lại lần chờ này khi người dùng ngắt (B105)
                        await turn.aclose()  # lõi dừng ở `yield` (ngắt lúc gửi) ⇒ `finally` của lõi ghi `llm_calls`, huỷ lần gọi model + đọc nốt
            finally:
                _copy_trace_metrics(trace, metrics)  # sau `aclose` để có `llm_calls` lõi vừa ghi (C132 m-1)
                metrics.update(n_tra_loi_bo=trace.n_tra_loi_bo, usd_bo=trace.usd_bo, bo_huy_giua=trace.bo_huy_giua)  # #6, chỉ đường stream
                logger.info("chat_metrics %s", json.dumps(metrics))
                try:
                    _commit_once()
                finally:
                    if ghi_vet is not None:  # sổ vết debug SAU việc nhớ lượt (review B m-2): công cụ debug không đứng trước việc của lượt
                        ghi_vet()
