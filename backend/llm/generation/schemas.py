"""Structured output schemas, constants, and validation helpers for generation."""

from dataclasses import dataclass
from typing import Any, Literal, TypeVar

from core.schema import GenerationError
from pydantic import BaseModel, ConfigDict, Field

from llm.full_corpus_prompt import ROUTER_SEARCH_V1, ROUTER_SEARCH_V3
from llm.schedule_edit import (
    MAX_HANH_DONG,
    HanhDong,
    HanhDongCHT,
    HanhDongHoi,
    HanhDongToi,
    HanhDongToiHoi,
    HanhDongToiHoiBo,
)

# Cổng đợt 1 D3 — X1c của C (V5, bộ phát triển: 0 / 16 từ chối, chữ đầu p95 4,75 s):
# mức suy luận của RIÊNG lần gọi lượt biểu mẫu.
BIEU_MAU_REASONING = "low"
ASSISTANT_MAX_TURNS = 4  # B2 D5 (A quyết (b)): <= 2 lần tìm thật + lần 3 "đã hết lượt" + 1 lượt viết
MAX_VONG_CONG_CU_TOI_DA = 6  # Đợt 2: ghim trần vòng tối đa thay vì cộng +1 tuyến tính khi bật nhiều công cụ

TModel = TypeVar("TModel", bound=BaseModel)


class StrictOutput(BaseModel):
    """Base model forbidding unexpected fields in LLM structured outputs."""

    model_config = ConfigDict(extra="forbid")


class AnswerOutput(StrictOutput):
    answer: str


class WebSectionOutput(StrictOutput):
    """Đợt 8 Mũi 8.2 + Phần 2: Structured Output cho mục web (tự kiểm đủ thông tin + sức khoẻ)."""

    answer: str
    suc_khoe: bool
    du_thong_tin: bool


class CauMuc(StrictOutput):
    id_muc: str  # không ràng buộc giá trị ở khuôn — code kiểm (plan đợt 1 ý 4)
    cau: str


class CauLichOutput(StrictOutput):
    """"Lên kế hoạch" bản 2 (5c.6): mảng câu theo mục của khung code đã xếp."""

    cau: list[CauMuc]


class RouteOutput(StrictOutput):
    """Đầu ra định tuyến (Phase 9 B1 D3): đúng một trong 4 tuyến, strict."""

    route: Literal["tro_chuyen", "tro_ly_hue", "ngoai_pham_vi", "khan_cap"]


class RouteSearchOutput(StrictOutput):
    """B2 V1 (plan D2): tuyến + một câu tìm kho đứng một mình."""

    route: Literal["tro_chuyen", "tro_ly_hue", "ngoai_pham_vi", "khan_cap"]
    cau_tim: str


class RouteSplitOutput(StrictOutput):
    """B2 V3 (plan D2): tuyến + 1–3 câu tìm (schema gửi `maxItems` 3; API thật có nhận không kiểm ở pilot)."""

    route: Literal["tro_chuyen", "tro_ly_hue", "ngoai_pham_vi", "khan_cap"]
    cau_tim: list[str] = Field(max_length=3)


ROUTER_OUTPUTS = {"v1": (RouteSearchOutput, ROUTER_SEARCH_V1), "v3": (RouteSplitOutput, ROUTER_SEARCH_V3)}


class YSoTay(StrictOutput):
    """Công tắc `so_tay` (bản thử): một ý của sổ tay + số các nguồn đỡ nó — code kiểm số nguồn, độ dài, giờ / giá (`llm/so_tay.loc_y`)."""

    chu: str
    nguon: list[int]


class MucDiemSoTayOutput(StrictOutput):
    nen_xem: list[YSoTay]
    luu_y: list[YSoTay]


class DiLaiSoTayOutput(StrictOutput):
    di_lai: list[YSoTay]


class MucDanYHoSo(StrictOutput):
    tieu_de: str
    bai: list[int]


class DanYHoSoOutput(StrictOutput):
    """Công tắc `ho_so_chu_de` (bản thử): dàn ý — model gom các bài đã chọn thành mục; code kiểm lại (`llm/ho_so_chu_de.kiem_dan_y`)."""

    muc: list[MucDanYHoSo]


class MucHoSoOutput(StrictOutput):
    y: list[YSoTay]


SO_TAY_OUTPUTS = {
    "diem": MucDiemSoTayOutput,
    "di_lai": DiLaiSoTayOutput,
    "ho_so_dan_y": DanYHoSoOutput,
    "ho_so_muc": MucHoSoOutput,
}


class SuaLichOutput(StrictOutput):
    """Sửa lịch bản 2: `ly_do_ngan` đứng đầu để lập luận trước khi chọn hành động; tối đa `MAX_HANH_DONG` hành động; `cau_hoi_kem` giữ câu hỏi phụ nếu có."""

    ly_do_ngan: str = Field(default="", max_length=160)
    hanh_dong: list[HanhDong] = Field(default_factory=list, max_length=MAX_HANH_DONG)
    cau_hoi_kem: str | None = Field(default=None, max_length=300)


class SuaLichOutputCHT(SuaLichOutput):
    """Cờ `sua_lich_chua_ho_tro`: như `SuaLichOutput`, hành động có thêm `chua_ho_tro`."""

    hanh_dong: list[HanhDongCHT] = Field(default_factory=list, max_length=MAX_HANH_DONG)


class SuaLichOutputToi(SuaLichOutput):
    """Cờ `sua_lich_buoi_toi`: như `SuaLichOutputCHT`, `buoi` nhận thêm "toi"."""

    hanh_dong: list[HanhDongToi] = Field(default_factory=list, max_length=MAX_HANH_DONG)


class SuaLichOutputHoi(SuaLichOutput):
    """Cờ `sua_lich_kem_hoi`: như `SuaLichOutputCHT`, thêm hành động `hoi_them` (không tính vào `MAX_HANH_DONG` ⇒ danh sách dài hơn một phần tử;
    số hành động SỬA vẫn bị chặn ở `hieu_sua`)."""

    hanh_dong: list[HanhDongHoi] = Field(default_factory=list, max_length=MAX_HANH_DONG + 1)


class SuaLichOutputToiHoi(SuaLichOutput):
    """Hai cờ `sua_lich_buoi_toi` + `sua_lich_kem_hoi`."""

    hanh_dong: list[HanhDongToiHoi] = Field(default_factory=list, max_length=MAX_HANH_DONG + 1)


class SuaLichOutputToiHoiBo(SuaLichOutput):
    """Công tắc `bo_toi_hoi_lai` (cần cả hai cờ trên): hành động có thêm trường `cach_toi`."""

    hanh_dong: list[HanhDongToiHoiBo] = Field(default_factory=list, max_length=MAX_HANH_DONG + 1)


# Khuôn hợp nhất chuẩn cho toàn bộ đường sửa lịch (giữ các lớp cũ làm tương thích ngược cho test).
SuaLichOutputChuan = SuaLichOutputToiHoiBo


@dataclass(frozen=True)
class GeneratedText:
    text: str
    response_id: str | None
    model: str
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    latency_ms: int
    finish_reason: str | None = None
    # phần token suy luận nằm trong output_tokens (usage.output_tokens_details); để log số đo /api/chat
    reasoning_tokens: int | None = None
    # phần của input_tokens đọc lại từ đệm / ghi vào đệm (usage.input_tokens_details) — giá khác nhau (User 30/10, B95)
    cached_tokens: int | None = None
    cache_write_tokens: int | None = None
    # mỗi lần gọi model trong lượt (`CallLog.calls`): token, ms, USD — log Phase 9 (plan B0 D5)
    llm_calls: tuple[dict, ...] = ()
    # B2 D5: lượt trợ lý chạm `max_turns` ⇒ handler trả câu từ chối; lõi đọc cờ này để đặt `outcome="max_turns"`
    hit_max_turns: bool = False
    # cờ `vong_cuoi_chi_viet`: dòng báo "bước kế không còn công cụ" ĐÃ được nối vào một kết quả công cụ của lượt
    bao_vong_cuoi: bool = False
    # B5 D15 (đường B4 D8): công cụ `lich_trinh` thiếu số ngày ⇒ lượt dừng, trả thẻ hỏi lại
    clarify: dict | None = None
    # Đợt 8 Mũi 8.2 (`WebSectionOutput`): cờ sức khoẻ và cờ đủ thông tin từ `web_agent`
    suc_khoe: bool = False
    du_thong_tin: bool = True


def max_turns_for(
    ngay_lich_fn,
    khoang_cach_fn=None,
    base: int = ASSISTANT_MAX_TURNS,
    liet_ke_fn=None,
    gan_diem_fn=None,
    mua_nang_fn=None,
    so_sanh_fn=None,
    tinh_ve_fn=None,
    goi_y_luu_tru_fn=None,
) -> int:
    """T1 + công cụ tra cứu thêm 1 vòng mỗi công cụ có mặt, ghim trần `MAX_VONG_CONG_CU_TOI_DA` (6)."""
    extra_fns = (
        ngay_lich_fn, khoang_cach_fn, liet_ke_fn, gan_diem_fn,
        mua_nang_fn, so_sanh_fn, tinh_ve_fn, goi_y_luu_tru_fn,
    )
    so_phu = sum(fn is not None for fn in extra_fns)
    if so_phu == 0:
        return base
    return min(base + so_phu, max(MAX_VONG_CONG_CU_TOI_DA, base + 1))


def validate_model_output(final_output: Any, expected_type: type[TModel], error_message: str) -> TModel:
    """Validate an agent `final_output` (instance, JSON string, or dict) into `expected_type`."""
    try:
        if isinstance(final_output, expected_type):
            return final_output
        if isinstance(final_output, str):
            return expected_type.model_validate_json(final_output)
        return expected_type.model_validate(final_output)
    except Exception as exc:
        raise GenerationError(error_message) from exc


def parse_cau_lich(final_output: Any) -> list[dict]:
    """Đầu ra của lần gọi viết câu ⇒ danh sách `{id_muc, cau}`; sai khuôn ⇒ `GenerationError`."""
    parsed = validate_model_output(final_output, CauLichOutput, "Invalid itinerary sentences from OpenAI agent")
    return [x.model_dump() for x in parsed.cau]


def validate_structured_model(final_output: Any, expected_type: type[TModel]) -> TModel:
    """Strictly validate an agent output against `expected_type` with field-level error messages."""
    if isinstance(final_output, expected_type):
        return final_output
    if isinstance(final_output, dict):
        try:
            return expected_type.model_validate(final_output)
        except Exception as exc:
            raise GenerationError("Invalid structured output dictionary from OpenAI agent") from exc
    if isinstance(final_output, str):
        try:
            return expected_type.model_validate_json(final_output)
        except Exception as exc:
            raise GenerationError("Invalid structured output JSON string from OpenAI agent") from exc
    raise GenerationError("Invalid or missing structured final_output from OpenAI agent")


def parse_structured_output(final_output: Any, expected_type: type[BaseModel]) -> str:
    """Strictly validate and extract non-empty `.answer` text from structured agent output."""
    parsed = validate_structured_model(final_output, expected_type)
    val = getattr(parsed, "answer", None)
    if not val or not str(val).strip():
        raise GenerationError("OpenAI generation returned empty structured content")
    return str(val).strip()
