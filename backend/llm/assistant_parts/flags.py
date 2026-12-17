"""Feature flags and table-loading configuration (`settings.yaml` -> `AssistantFlags`)."""

import dataclasses
import importlib.util
from dataclasses import dataclass, field
from pathlib import Path

from ingestion.source_state import discover_full_corpus_files

from llm import corpus_catalog as lk
from llm import distances as kc
from llm import events_by_date as sk
from llm import itinerary_dining as ql
from llm import itinerary_lodging as ltl
from llm import itinerary_v1 as lt
from llm import itinerary_v2 as lt2
from llm import place_cards as thn
from llm import weather_forecast as tt

BACKEND_DIR = Path(__file__).resolve().parents[2]  # đường dẫn trong settings tương đối theo `backend/`
MODEL_SEARCH_LIMIT = 2  # B2 D5: số lần MODEL gọi `tim_kho` được tìm thật; lần 3 ⇒ TOOL_LIMIT_TEXT
SEARCH_VARIANTS = ("v0", "v1", "v2", "v3")  # B2a: lần tìm đầu (plan D1)

# Các ô của biểu mẫu "Lên kế hoạch" bản 2 (spec §3.1); thứ tự = thứ tự trên biểu mẫu
O_BIEU_MAU_V2 = ("so_ngay", "nguoi_lon", "tre_em", "lon_tuoi", "kieu_di", "so_thich", "ngay_di", "ngan_sach")

_DEFAULT_SLIDE_DESIGNER_CFG = {
    "model": "gpt-6-luna",
    "use_llm": False,
    "max_retries": 1,
    "timeout_seconds": 30,
    "fallback_code_only": True,
    "reasoning_effort": "low",
}

_FLAG_REQUIRES: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("tinh_ve_tham_quan", ("tim_them",), "assistant.tinh_ve_tham_quan needs assistant.tim_them: true"),
    ("xuat_nang_cao", ("sua_lich_v2",), "assistant.xuat_nang_cao needs assistant.sua_lich_v2: true"),
    ("tra_web", ("router", "tim_them"), "assistant.tra_web needs assistant.router: true and assistant.tim_them: true"),
    ("ngay_lich", ("tim_them",), "assistant.ngay_lich needs assistant.tim_them: true (tool loop)"),
    ("khoang_cach_tinh_san", ("khoang_cach",), "assistant.khoang_cach_tinh_san needs assistant.khoang_cach: true"),
    ("so_tay", ("sua_lich_v2", "len_ke_hoach_v2", "the_noi"),
     "assistant.so_tay needs assistant.sua_lich_v2 (the saved schedule), "
     "assistant.len_ke_hoach_v2 and assistant.the_noi (the place-card table)"),
    ("bao_lu_cong_cu", ("thoi_tiet",), "assistant.bao_lu_cong_cu needs assistant.thoi_tiet: true"),
    ("sua_lich_v2", ("len_ke_hoach_v2",), "assistant.sua_lich_v2 needs assistant.len_ke_hoach_v2: true"),
    ("lap_lich_tu_do", ("len_ke_hoach_v2",), "assistant.lap_lich_tu_do needs assistant.len_ke_hoach_v2: true"),
    ("sua_lich_chua_ho_tro", ("sua_lich_v2",), "assistant.sua_lich_chua_ho_tro needs assistant.sua_lich_v2: true"),
    ("sua_lich_doi_cho_code", ("sua_lich_chua_ho_tro",),
     "assistant.sua_lich_doi_cho_code needs assistant.sua_lich_chua_ho_tro: true"),
    ("sua_lich_buoi_toi", ("sua_lich_chua_ho_tro",),
     "assistant.sua_lich_buoi_toi needs assistant.sua_lich_chua_ho_tro: true"),
    ("sua_lich_kem_hoi", ("sua_lich_chua_ho_tro",),
     "assistant.sua_lich_kem_hoi needs assistant.sua_lich_chua_ho_tro: true"),
    ("bo_toi_de_trong", ("sua_lich_v2",), "assistant.bo_toi_de_trong needs assistant.sua_lich_v2: true"),
    ("toi_goi_ten", ("bo_toi_hoi_lai",), "assistant.toi_goi_ten needs assistant.bo_toi_hoi_lai: true"),
    ("sua_lich_hoan_tac", ("sua_lich_v2",), "assistant.sua_lich_hoan_tac needs assistant.sua_lich_v2: true"),
    ("sua_lich_them_khong_the", ("sua_lich_v2",),
     "assistant.sua_lich_them_khong_the needs assistant.sua_lich_v2: true"),
    ("sua_lich_them_day", ("sua_lich_them_khong_the",),
     "assistant.sua_lich_them_day needs assistant.sua_lich_them_khong_the: true"),
    ("sua_lich_hoi_truoc", ("sua_lich_them_khong_the",),
     "assistant.sua_lich_hoi_truoc needs assistant.sua_lich_them_khong_the: true"),
    ("sua_lich_them_han_che", ("sua_lich_them_day",),
     "assistant.sua_lich_them_han_che needs assistant.sua_lich_them_day: true"),
    ("sua_lich_them_khu", ("sua_lich_them_day", "khoang_cach"),
     "assistant.sua_lich_them_khu needs assistant.sua_lich_them_day and assistant.khoang_cach: true"),
    ("lich_vao_hoi_thuong", ("sua_lich_v2", "tim_them"),
     "assistant.lich_vao_hoi_thuong needs assistant.sua_lich_v2: true and assistant.tim_them: true"),
    ("quan_trua_kho_truoc", ("quan_lich",), "assistant.quan_trua_kho_truoc needs assistant.quan_lich: true"),
)


def _validate_flag_requires(flags: "AssistantFlags") -> None:
    for name, reqs, msg in _FLAG_REQUIRES:
        if getattr(flags, name) and not all(getattr(flags, req) for req in reqs):
            raise ValueError(msg)


def _validate_table_deps(flags: "AssistantFlags") -> None:
    if flags.goi_y_luu_tru and not (flags.tim_them and flags.luu_tru_bang is not None):
        raise ValueError(
            "assistant.goi_y_luu_tru needs assistant.tim_them and the lodging table (assistant.lich_trinh_bang_luu_tru)"
        )
    if flags.goi_y_mua_nang and not (
        flags.tim_them and flags.thoi_tiet and flags.du_bao is not None and flags.bang_lich_v2 is not None
    ):
        raise ValueError(
            "assistant.goi_y_mua_nang needs assistant.tim_them, assistant.thoi_tiet and "
            "assistant.len_ke_hoach_v2 (the v2 schedule table)"
        )
    if flags.so_sanh_diem_den and not (flags.tim_them and flags.bang_lich_v2 is not None):
        raise ValueError(
            "assistant.so_sanh_diem_den needs assistant.tim_them and assistant.len_ke_hoach_v2 (the v2 schedule table)"
        )
    if flags.lich_trinh and (not flags.tim_them or flags.bang_lich is None):
        raise ValueError(
            "assistant.lich_trinh needs assistant.tim_them: true and the itinerary table (assistant.lich_trinh_bang)"
        )
    if flags.lich_trinh_bieu_mau and flags.bang_lich is None:
        raise ValueError("assistant.lich_trinh_bieu_mau needs the itinerary table (assistant.lich_trinh_bang)")
    if flags.ban_do_lich and (flags.bang_lich is None or flags.toa_do_lich is None):
        raise ValueError("assistant.ban_do_lich needs the itinerary table and assistant.lich_trinh_toa_do")
    if flags.khoang_cach and (not flags.tim_them or flags.khoang_cach_bang is None):
        raise ValueError(
            "assistant.khoang_cach needs assistant.tim_them: true and the distance table (assistant.khoang_cach_bang)"
        )
    if flags.gan_diem and not (flags.khoang_cach and flags.quan_bang is not None and flags.quan_toa_do is not None):
        raise ValueError(
            "assistant.gan_diem needs assistant.khoang_cach: true, the restaurant table "
            "(assistant.lich_trinh_bang_quan) and the point coordinates (assistant.lich_trinh_toa_do) "
            "— both are loaded with assistant.len_ke_hoach_v2"
        )


def _validate_extra_deps(flags: "AssistantFlags") -> None:
    if flags.thoi_tiet and (not flags.tim_them or flags.du_bao is None):
        raise ValueError("assistant.thoi_tiet needs assistant.tim_them: true and a forecast function")
    if flags.liet_ke_bai and (not flags.tim_them or flags.muc_luc is None):
        raise ValueError(
            "assistant.liet_ke_bai needs assistant.tim_them: true and the article index "
            "(loaded from the knowledge base)"
        )
    if flags.ho_so_chu_de and not (flags.liet_ke_bai and flags.the_noi and flags.muc_luc is not None):
        raise ValueError(
            "assistant.ho_so_chu_de needs assistant.liet_ke_bai (the article index) and "
            "assistant.the_noi (the place-card table)"
        )
    if flags.len_ke_hoach_v2 and (not flags.lich_trinh_bieu_mau or flags.bang_lich_v2 is None):
        raise ValueError(
            "assistant.len_ke_hoach_v2 needs assistant.lich_trinh_bieu_mau: true and "
            "the v2 table (assistant.lich_trinh_bang_v2)"
        )
    if flags.anh_lich and (not flags.len_ke_hoach_v2 or flags.anh_lich_bang is None):
        raise ValueError(
            "assistant.anh_lich needs assistant.len_ke_hoach_v2: true and "
            "the photo table (assistant.lich_trinh_bang_anh)"
        )
    if flags.luu_tru_lich and (not flags.len_ke_hoach_v2 or flags.luu_tru_bang is None):
        raise ValueError(
            "assistant.luu_tru_lich needs assistant.len_ke_hoach_v2: true and "
            "the lodging table (assistant.lich_trinh_bang_luu_tru)"
        )
    if flags.quan_lich and (not flags.len_ke_hoach_v2 or flags.quan_bang is None):
        raise ValueError(
            "assistant.quan_lich needs assistant.len_ke_hoach_v2: true and "
            "the restaurant table (assistant.lich_trinh_bang_quan)"
        )


def _validate_values(flags: "AssistantFlags") -> None:
    if flags.slide_designer and (not flags.sua_lich_v2 or importlib.util.find_spec("pptx") is None):
        raise ValueError(
            "assistant.slide_designer needs assistant.sua_lich_v2: true and the python-pptx package (uv sync)"
        )
    if flags.xuat_pptx and (not flags.sua_lich_v2 or importlib.util.find_spec("pptx") is None):
        raise ValueError("assistant.xuat_pptx needs assistant.sua_lich_v2: true and the python-pptx package (uv sync)")
    if flags.lan_tim_dau not in SEARCH_VARIANTS:
        raise ValueError(f"assistant.lan_tim_dau must be one of {SEARCH_VARIANTS}")
    if flags.lan_tim_dau in ("v1", "v3") and not flags.router:
        raise ValueError(
            "assistant.lan_tim_dau v1 / v3 needs assistant.router: true (search text is written by the router)"
        )
    if flags.toi_nhe and (flags.bang_lich_v2 is None or not flags.bang_lich_v2.toi_nhe):
        raise ValueError(
            "assistant.toi_nhe needs assistant.len_ke_hoach_v2: true and "
            "a schedule table that carries the `toi_nhe` list"
        )
    if flags.bo_toi_hoi_lai and (
        flags.bo_toi_de_trong
        or not (
            flags.sua_lich_v2
            and flags.sua_lich_chua_ho_tro
            and flags.sua_lich_buoi_toi
            and flags.sua_lich_kem_hoi
            and flags.sua_lich_them_khong_the
        )
    ):
        raise ValueError(
            "assistant.bo_toi_hoi_lai needs sua_lich_v2, sua_lich_chua_ho_tro, sua_lich_buoi_toi, sua_lich_kem_hoi and "
            "sua_lich_them_khong_the on, and bo_toi_de_trong off"
        )
    if flags.cong_cong_cu not in ("tu_khoa", "luon", "linh_hoat"):
        raise ValueError(f"cong_cong_cu must be 'tu_khoa', 'luon' or 'linh_hoat', got {flags.cong_cong_cu!r}")
    if not set(flags.len_ke_hoach_o_hien) <= set(O_BIEU_MAU_V2):
        raise ValueError(f"assistant.len_ke_hoach_o_hien must be a subset of {O_BIEU_MAU_V2}")
    if flags.ho_so_muc_reasoning not in ("low", "medium"):
        raise ValueError(f"assistant.ho_so_muc_reasoning must be 'low' or 'medium', got {flags.ho_so_muc_reasoning!r}")
    if flags.planner_engine not in lt2.VALID_PLANNER_ENGINES:
        raise ValueError(
            f"assistant.planner_engine must be one of {lt2.VALID_PLANNER_ENGINES}, got {flags.planner_engine!r}"
        )


def _load_schedule_tables(config: dict, values: dict[str, bool]) -> dict:
    bang = nap_bang_lich({"assistant": config}) if values["lich_trinh"] or values["lich_trinh_bieu_mau"] else None
    need_v2 = (
        values["len_ke_hoach_v2"]
        or values["goi_y_mua_nang"]
        or values["so_sanh_diem_den"]
        or values["tinh_ve_tham_quan"]
        or values["goi_y_luu_tru"]
    )
    bang_v2 = lt2.nap_bang_v2(BACKEND_DIR / config["lich_trinh_bang_v2"]) if need_v2 else None
    if bang_v2 is not None and not values["toi_nhe"]:
        bang_v2 = dataclasses.replace(bang_v2, toi_nhe=())
    bang_toa_do = bang_v2 or bang
    toa_do = (
        lt.nap_toa_do(BACKEND_DIR / config["lich_trinh_toa_do"], bang_toa_do)
        if values["ban_do_lich"] and bang_toa_do is not None
        else None
    )
    return {
        "bang_lich": bang,
        "bang_lich_v2": bang_v2,
        "toa_do_lich": toa_do,
        "anh_lich_bang": (
            lt2.nap_bang_anh(BACKEND_DIR / config["lich_trinh_bang_anh"], bang_v2)
            if values["anh_lich"] and bang_v2
            else None
        ),
        "luu_tru_bang": (
            ltl.nap_bang_luu_tru(BACKEND_DIR / config["lich_trinh_bang_luu_tru"], bang_v2.cum)
            if (values["luu_tru_lich"] or values["goi_y_luu_tru"]) and bang_v2
            else None
        ),
        "quan_bang": (
            ql.nap_bang_quan(BACKEND_DIR / config["lich_trinh_bang_quan"], bang_v2.cum)
            if (values["quan_lich"] or values["gan_diem"]) and bang_v2
            else None
        ),
        "quan_toa_do": (
            lt.nap_toa_do(BACKEND_DIR / config["lich_trinh_toa_do"], bang_v2)
            if (values["quan_lich"] or values["gan_diem"]) and bang_v2
            else None
        ),
    }


def _load_tool_tables(settings: dict, config: dict, values: dict[str, bool], bang_v2) -> dict:
    need_index = values["liet_ke_bai"] or values["the_noi"]
    muc_luc = lk.nap_muc_luc(*discover_full_corpus_files(settings)) if need_index else None
    path_td = BACKEND_DIR / config["lich_trinh_toa_do"] if config.get("lich_trinh_toa_do") else None
    bang_kc = (
        kc.nap_bang(
            BACKEND_DIR / config["khoang_cach_bang"],
            BACKEND_DIR / config["lich_trinh_bang_v2"],
            path_toa_do=path_td,
        )
        if values["khoang_cach"]
        else None
    )
    phut_khu = (
        lt2.bu_phut_khu(bang_v2, kc.bang_phut(bang_kc))
        if values["sua_lich_them_khu"] and bang_kc is not None and bang_v2 is not None
        else None
    )
    lt2.dat_phut_khu(phut_khu)
    return {
        "du_bao": tt.lay_du_bao if values["thoi_tiet"] else None,
        "khoang_cach_bang": bang_kc,
        "su_kien_bang": sk.nap_bang(BACKEND_DIR / config["su_kien_bang"]) if values["su_kien_theo_ngay"] else None,
        "muc_luc": muc_luc if values["liet_ke_bai"] else None,
        "the_noi_bang": thn.dung_bang(muc_luc) if values["the_noi"] else None,
    }


@dataclass(frozen=True)
class AssistantFlags:
    """Cờ từng phần (`settings.yaml` khối `assistant:`); tắt hết ⇒ chuỗi gửi model tối giản như B0."""

    router: bool = False
    today_line: bool = False
    may_have_changed_notice: bool = False
    lan_tim_dau: str = "v0"
    cong_cong_cu: str = "tu_khoa"
    so_lan_tim_kho: int = MODEL_SEARCH_LIMIT
    tim_them: bool = False
    nho_hoi_thoai: bool = False
    nho_cau_tra_loi: bool = True
    nho_dap_cuoc_co_lich: bool = False
    lich_trinh: bool = False
    bang_lich: "lt.Bang | None" = field(default=None, compare=False, repr=False)
    lich_trinh_bieu_mau: bool = False
    ban_do_lich: bool = False
    toa_do_lich: "dict | None" = field(default=None, compare=False, repr=False)
    song_song_tra_loi: bool = False
    tra_web: bool = False
    thoi_tiet: bool = False
    bao_lu_cong_cu: bool = False
    ngay_lich: bool = False
    het_luot_bo_cong_cu: bool = False
    tach_cau_tim_model: bool = False
    het_luot_viet_lai: bool = False
    giu_chu_toi_kiem: bool = False
    so_vet: bool = False
    cau_nhieu_y: bool = False
    noi_dong_tam_ngung: bool = False
    noi_that_lam_thay: bool = False
    danh_sach_noi_that: bool = False
    len_lich_dan_trang: bool = False
    web_cau_noi_tiep: bool = False
    web_chi_khi_tu_choi: bool = False
    tim_theo_ve: bool = False
    tim_ve_bo_cut: bool = False
    nho_ten_goi_y: bool = False
    cache_cau_tra_loi: bool = False
    len_ke_hoach_v2: bool = False
    planner_engine: str = "greedy_v2"
    len_ke_hoach_o_hien: tuple[str, ...] = ()
    bang_lich_v2: "lt2.BangV2 | None" = field(default=None, compare=False, repr=False)
    len_ke_hoach_so_thich_an: tuple[str, ...] = ()
    anh_lich: bool = False
    sua_lich_v2: bool = False
    sua_lich_chua_ho_tro: bool = False
    sua_lich_doi_cho_code: bool = False
    sua_lich_buoi_toi: bool = False
    sua_lich_doi_cho_ngay: bool = False
    sua_lich_kem_hoi: bool = False
    sua_lich_them_khong_the: bool = False
    sua_lich_them_day: bool = False
    sua_lich_them_khu: bool = False
    sua_lich_them_han_che: bool = False
    sua_lich_hoi_truoc: bool = False
    sua_lich_hoan_tac: bool = False
    toi_nhe: bool = False
    bo_toi_de_trong: bool = False
    bo_toi_hoi_lai: bool = False
    toi_goi_ten: bool = False
    lich_vao_hoi_thuong: bool = False
    luu_tru_lich: bool = False
    luu_tru_bang: "dict | None" = field(default=None, compare=False, repr=False)
    quan_lich: bool = False
    quan_trua_kho_truoc: bool = False
    quan_bang: "dict | None" = field(default=None, compare=False, repr=False)
    quan_toa_do: "dict | None" = field(default=None, compare=False, repr=False)
    anh_lich_bang: "dict | None" = field(default=None, compare=False, repr=False)
    du_bao: "object | None" = field(default=None, compare=False, repr=False)
    khoang_cach: bool = False
    khoang_cach_bang: "kc.BangKhoangCach | None" = field(default=None, compare=False, repr=False)
    vong_cuoi_chi_viet: bool = False
    khoang_cach_trang_thai: bool = False
    su_kien_theo_ngay: bool = False
    su_kien_bang: "tuple[dict, ...] | None" = field(default=None, compare=False, repr=False)
    liet_ke_bai: bool = False
    muc_luc: "tuple[lk.Bai, ...] | None" = field(default=None, compare=False, repr=False)
    the_noi: bool = False
    the_noi_bang: "thn.Bang | None" = field(default=None, compare=False, repr=False)
    khoang_cach_tinh_san: bool = False
    gan_diem: bool = False
    gan_diem_gio: bool = False
    xuat_pptx: bool = False
    so_tay: bool = False
    ho_so_chu_de: bool = False
    chu_de_trang_chu: bool = False
    chong_lap_cong_cu: bool = False
    cuu_max_turns: bool = False
    siet_tro_chuyen: bool = False
    goi_y_mua_nang: bool = False
    so_sanh_diem_den: bool = False
    kiem_du_bang_chung: bool = False
    canh_bao_vong_con_lai: bool = False
    toi_uu_dot2_va_viet_lai: bool = False
    kiem_trich_dan_cau: bool = False
    xuat_nang_cao: bool = False
    slide_designer: bool = False
    slide_designer_cfg: dict | None = field(default=None, compare=False, repr=False)
    tinh_ve_tham_quan: bool = False
    goi_y_luu_tru: bool = False
    dinh_tuyen_gpt6: bool = False
    tro_ly_cau_noi_gpt6: bool = False
    noi_dung_dai_gpt6: bool = False
    ho_so_muc_reasoning: str = "low"
    lap_lich_tu_do: bool = False

    def __post_init__(self) -> None:
        _validate_flag_requires(self)
        _validate_table_deps(self)
        _validate_extra_deps(self)
        _validate_values(self)

    @classmethod
    def from_settings(cls, settings: dict) -> "AssistantFlags":
        config = settings.get("assistant") or {}
        values = {name: bool(config.get(name, cls.__dataclass_fields__[name].default)) for name in BOOL_FIELDS}
        sched = _load_schedule_tables(config, values)
        tools = _load_tool_tables(settings, config, values, sched["bang_lich_v2"])
        sinh = settings.get("full_corpus_generation") or {}
        cong = (sinh.get("bedrock") or {}) if sinh.get("provider") == "bedrock" else config
        slide_cfg = (
            settings.get("slide_designer_cfg")
            or config.get("slide_designer_cfg")
            or _DEFAULT_SLIDE_DESIGNER_CFG
        )
        raw_engine = config.get("planner_engine")
        return cls(
            **values,
            lan_tim_dau=str(config.get("lan_tim_dau", "v0")),
            cong_cong_cu=str(cong.get("cong_cong_cu", "tu_khoa")),
            so_lan_tim_kho=int(config.get("so_lan_tim_kho", MODEL_SEARCH_LIMIT)),
            ho_so_muc_reasoning=str(config.get("ho_so_muc_reasoning", "low")),
            planner_engine="greedy_v2" if raw_engine is None else str(raw_engine),
            len_ke_hoach_o_hien=tuple(config.get("len_ke_hoach_o_hien") or ()),
            len_ke_hoach_so_thich_an=tuple(config.get("len_ke_hoach_so_thich_an") or ()),
            slide_designer_cfg=dict(slide_cfg),
            **sched,
            **tools,
        )

    @property
    def so_thich_hien(self) -> tuple[str, ...]:
        """Sở thích hiện trên biểu mẫu bản 2: loại đủ điểm trong bảng (≥ 4) trừ loại dưới sàn mô phỏng."""
        if self.bang_lich_v2 is None:
            return ()
        return tuple(s for s in self.bang_lich_v2.loai_hien if s not in self.len_ke_hoach_so_thich_an)

    @property
    def uses_tools(self) -> bool:
        """Tuyến `tro_ly_hue` đi vòng công cụ (trợ lý có `tim_kho`) thay vì sinh một lần."""
        return self.lan_tim_dau == "v2" or self.tim_them


def nap_bang_lich(settings: dict) -> "lt.Bang":
    """Bảng điểm lịch trình (B5 D2) từ `assistant.lich_trinh_bang` (tương đối theo `backend/`)."""
    return lt.nap_bang(BACKEND_DIR / settings["assistant"]["lich_trinh_bang"])


_NON_BOOL_FIELDS = frozenset({
    "lan_tim_dau", "cong_cong_cu", "so_lan_tim_kho", "ho_so_muc_reasoning", "bang_lich", "toa_do_lich",
    "du_bao", "len_ke_hoach_o_hien", "bang_lich_v2", "len_ke_hoach_so_thich_an", "anh_lich_bang",
    "luu_tru_bang", "quan_bang", "quan_toa_do", "khoang_cach_bang", "su_kien_bang", "muc_luc",
    "the_noi_bang", "slide_designer_cfg", "planner_engine",
})

BOOL_FIELDS = tuple(name for name in AssistantFlags.__dataclass_fields__ if name not in _NON_BOOL_FIELDS)
