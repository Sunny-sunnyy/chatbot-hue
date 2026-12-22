"""Action schemas, constants, Vietnamese UI strings, and pure frame/state models."""

import datetime as dt
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from llm import itinerary_v2 as v2
from llm.clarify_form import SO_THICH_TOI_DA

MAX_AP = 2
MAX_HANH_DONG = 3  # ý thứ 3 trở đi ⇒ "Chưa làm"
MAX_LUA_CHON = 3
MAX_CHO_HOI = 4
MAX_TEN_XEP_LAI = 6

CAU_TU_XEP = "bạn tự xếp giúp mình"
CHUA_HO_TRO = "chua_ho_tro"
HOI_THEM = "hoi_them"
NGOAI_HUE = "ngoai_hue"
VIEC_KHAC = "viec_khac"

CAU_NGOAI_HUE = (
    "Mình chỉ lập và sửa lịch tham quan tại Huế — chưa hỗ trợ thêm hoặc xếp điểm ngoài Huế vào lịch trình."
)

CAU_HOI_THEM = (
    "Chưa làm: phần câu hỏi trong tin này mình chưa trả lời — lượt này mình chỉ sửa lịch. "
    "Bạn gửi riêng câu hỏi đó, mình trả lời ngay."
)
NHAN_HANH_DONG = {
    "bo_diem": "bỏ điểm", "them_diem": "thêm điểm", "thay_diem": "thay điểm", "doi_buoi": "dời buổi",
    "doi_so_ngay": "đổi số ngày", "doi_tham_so": "đổi kiểu lịch",
    "doi_hang_o": "đổi hạng chỗ ở", "doi_ngay_di": "đổi ngày đi",
}
CAU_VIEC_KHAC = (
    "Chưa làm: đổi chỗ, gộp hay tách các ngày — mình chưa sửa được kiểu này trên lịch. "
    "Mình sửa được từng điểm (bỏ, thêm, thay, dời sang buổi / ngày khác); bạn nói cụ thể điểm muốn đổi nhé."
)
CAU_CHUA_HO_TRO = (
    "Chưa làm: việc này mình chưa sửa được trên lịch — lịch giữ nguyên. "
    "Mình sửa được từng điểm (bỏ, thêm, thay, dời sang buổi / ngày khác) hoặc đổi số ngày, kiểu đi, "
    "sở thích, ngày đi, hạng chỗ ở; bạn nói cụ thể nhé."
)
NHAN_BUOI = {"sang": "sáng", "chieu": "chiều", "toi": "tối"}
NHAC_NUT = "bấm một nút dưới đây hoặc nhắn đủ câu"
NHAN_HOAN_TAC = "Hoàn tác lần sửa này"
NHAN_TRUONG = {
    "so_ngay": "số ngày", "kieu_di": "kiểu đi", "so_thich": "sở thích",
    "tre_em": "số trẻ em", "lon_tuoi": "người lớn tuổi", "ngan_sach": "hạng chỗ ở",
}
THU = ("thứ Hai", "thứ Ba", "thứ Tư", "thứ Năm", "thứ Sáu", "thứ Bảy", "Chủ nhật")

MA_LUAT_KHU = {"cum_khong_ke", "qua_2_cum", "ghep_khong_ke", "cum_xa", "khu_qua_xa"}
MA_LUAT_KIN = {"qua_day_buoi", "vuot_quy", "sang_chong_chieu", "gio_chong", "han_che_qua_day", "day_qua_gio"}
CAU_LY_DO = {
    "khu": "một ngày sẽ phải đi hai khu không liền nhau",
    "kin": "lịch sẽ có buổi quá kín hoặc quá giờ",
    "gio_mo": "điểm sẽ rơi ngoài giờ mở cửa",
    "khu_xa": "điểm ở khu xa trung tâm chỉ xếp được thành một ngày riêng, từ ngày thứ hai của lịch ba ngày trở lên",
    "chang_xa": f"chặng đi giữa hai khu không liền nhau sẽ dài hơn {v2.TRAN_PHUT_KHU} phút",
    "doan_nhe": f"ngày đó sẽ quá {v2.HAN_CHE_NGAY_DAY} điểm — mức nhiều nhất cho đoàn có trẻ nhỏ / người lớn tuổi",
    "ban_ngay": "đây là điểm tham quan ban ngày, còn buổi tối lịch chỉ xếp hoạt động buổi tối",
}
CAU_LY_DO_NGAY = {
    "xa_ngay_dau": "ngày 1 sẽ có điểm ở khu xa trung tâm, mà lịch không xếp khu xa vào ngày đầu",
    "khong_giu_cho": (
        "với ngày đi của lịch (thứ trong tuần, dự báo mưa) có điểm không đứng được ở buổi của nó sau khi đổi"
    ),
}
CAU_KHONG_DOI = {
    "ngoai_bang": "“{diem}” chưa có trong danh sách điểm của lịch.",
    "khong_co_trong_lich": "{diem} không có trong lịch hiện tại.",
    "da_co_trong_lich": "{diem} đã có trong lịch.",
    "thu_chua_co_ngay_di": "{cau}",
    "thu_ngoai_chuyen": "{cau}",
    "thu_mau_thuan": "{cau}",
    "sai_vi_tri_diem": "{cau}",
    "khong_buoi_hop_le": "{diem} không đi được vào buổi đó.",
    "khong_hop_luat": (
        "{diem} đặt ở chỗ đó sẽ làm lịch phạm luật xếp (giờ mở cửa / cụm xa / quá dày) nên mình chưa đổi."
    ),
    "thieu_cho": "Chưa rõ ngày / buổi để dời {diem}.",
    "toi_chua_xep": (
        "Mình chưa đặt được {diem} vào buổi tối theo ý bạn — hoạt động buổi tối do lịch tự chọn. "
        "Bạn có thể bỏ hoạt động tối đang có, lịch sẽ tự chọn một hoạt động khác."
    ),
    "toi_dang_o": "{diem} đang ở buổi tối ngày {ngay} rồi.",
    "ban_ngay_khong_toi": (
        "{diem} không xếp được vào buổi tối vì đây là điểm tham quan ban ngày, "
        "còn buổi tối lịch chỉ xếp hoạt động buổi tối."
    ),
    "toi_chua_thay": (
        "Mình chưa thay được hoạt động buổi tối theo ý bạn — hoạt động buổi tối do lịch tự chọn. "
        "Bạn có thể bỏ {diem}, lịch sẽ tự chọn một hoạt động tối khác."
    ),
    "toi_chua_xep_trong": "Mình chưa đặt được {diem} vào buổi tối theo ý bạn — hoạt động buổi tối do lịch tự chọn.",
    "toi_chua_xep_hoi": (
        "Mình chưa đặt được {diem} vào buổi tối theo ý bạn — hoạt động buổi tối do lịch tự chọn. "
        "Muốn tối nào đổi sang hoạt động khác, bạn nhắn “đổi hoạt động tối ngày …” kèm số ngày."
    ),
    "toi_ten_thieu_ngay": (
        "Bạn muốn {diem} vào buổi tối ngày nào? Bấm một nút dưới đây, hoặc nhắn kèm số ngày, "
        "ví dụ “tối ngày 2 đi {diem}”."
    ),
    "toi_doi_cho_hoi": (
        "{diem} đang ở buổi tối ngày {ngay_kia}, còn buổi tối ngày {ngay} đang có {diem_kia}. "
        "Đặt {diem} vào tối ngày {ngay} thì {diem_kia} chuyển sang tối ngày {ngay_kia}. "
        "Bạn đồng ý thì bấm nút dưới đây — lịch chưa đổi gì."
    ),
    "toi_ten_ban_ngay": "{diem} đang là điểm ban ngày của lịch nên chưa đặt được vào buổi tối.",
    "toi_ten_han_che": (
        "Đi cùng trẻ em hoặc người lớn tuổi nên lịch này không xếp hoạt động buổi tối — {diem} chưa đặt được."
    ),
    "toi_ten_khong_nhe": (
        "Đi cùng trẻ em hoặc người lớn tuổi nên buổi tối của lịch chỉ nhận hoạt động nhẹ gần trung tâm — "
        "{diem} chưa đặt được."
    ),
    "toi_ten_ngay_xa": (
        "Ngày {ngay} đi xa nên buổi tối để nghỉ — {diem} chưa đặt được vào tối đó; bạn chọn tối của ngày khác nhé."
    ),
    "toi_ten_theo_thu": (
        "{diem} chỉ có vào một số tối trong tuần — tối ngày {ngay} của lịch không rơi vào hôm đó, "
        "hoặc lịch chưa có ngày đi."
    ),
    "toi_chua_thay_hoi": (
        "Mình chưa thay được hoạt động buổi tối theo ý bạn — hoạt động buổi tối do lịch tự chọn. "
        "Bạn có thể bấm một nút dưới đây, hoặc nhắn “đổi {diem} sang hoạt động tối khác” để lịch chọn "
        "một hoạt động khác cho tối đó, hoặc “bỏ {diem}, để trống”."
    ),
    "toi_chua_thay_trong": (
        "Mình chưa thay được hoạt động buổi tối theo ý bạn — hoạt động buổi tối do lịch tự chọn. "
        "Bạn có thể bỏ {diem} để tối đó trống."
    ),
    "van_cho_cu": "{diem} vẫn ở chỗ cũ — bạn nói lại từng điểm một nhé.",
    "het_diem_thay": "Không còn điểm phù hợp để thay {diem} (đặt được vào đúng chỗ đó) nên mình giữ nguyên.",
    "tham_so_chua_ro": "Mình chưa rõ bạn muốn {diem} thành gì — bạn nói cụ thể hơn nhé.",
    "tham_so_dang_dung": "Lịch đang đúng như vậy rồi ({diem}).",
    "hang_chua_ro": (
        "chỗ ở — bạn muốn hạng nào: 1 sao / đạt chuẩn, 2–3 sao hay 4–5 sao? "
        "Nói hạng thì mình đưa gợi ý chỗ ở hạng đó vào lịch."
    ),
    "hang_dang_dung": "Lịch đang gợi ý chỗ ở hạng {diem} rồi.",
    "hang_khong_co": "Khu chỗ ở của lịch này chưa có cơ sở hạng {diem} trong danh mục nên mình giữ nguyên.",
    "khong_muc_o": "Lịch này không có mục gợi ý chỗ ở (lịch 1 ngày) nên không có hạng để đổi.",
    "ngay_chua_ro": "ngày đi — bạn nói một ngày cụ thể (ví dụ 20/12, hoặc thứ Bảy tuần sau) thì mình đổi.",
    "ngay_khong_co": "Ngày bạn nêu không có trong lịch nên mình chưa đổi ngày đi.",
    "ngay_ngoai_han": "Mình chỉ xếp được ngày đi từ hôm nay tới 180 ngày nữa nên chưa đổi sang {diem}.",
    "ngay_dang_dung": "Lịch đang đi từ ngày {diem} rồi.",
    "ngay_pham_luat": "Đi từ {diem} thì lịch không xếp được đúng luật (giờ mở cửa / cụm xa) nên mình giữ ngày cũ.",
}

SoThich = Literal["di_tich", "am_thuc", "thien_nhien", "le_hoi_nghe_thuat", "chup_anh"]


class HanhDong(BaseModel):
    """Một hành động sửa. `ten` = điểm bị chạm (bỏ / thêm / thay / dời); `ten_moi` = điểm thay vào; `ngay` / `buoi` = chỗ muốn đặt.
    `doi_tham_so` chỉ mang trường người dùng nói muốn đổi. `doi_hang_o` (plan 2026-11-15-sua-lich-hang-cho-o): `ngan_sach` = mức hạng chỗ ở
    người dùng NÊU RÕ; xin đổi hạng mà không nêu hạng ⇒ để trống ⇒ code nói "bạn nói rõ hạng" (không đoán mức).
    `doi_ngay_di` (plan 2026-11-15-sua-lich-ngay-di) KHÔNG có trường: ngày do code đọc từ chữ người dùng (`ngay_di_moi`) — model không viết ngày."""

    model_config = ConfigDict(extra="forbid")
    ly_do_ngan: str = Field(default="", max_length=160)
    loai: Literal[
        "bo_diem", "them_diem", "thay_diem", "doi_buoi", "doi_so_ngay", "doi_tham_so", "doi_hang_o", "doi_ngay_di"
    ]
    ten: str | None = Field(default=None, max_length=80)
    ten_moi: str | None = Field(default=None, max_length=80)
    ngay: int | None = Field(default=None, ge=1, le=v2.SO_NGAY_TOI_DA)
    buoi: Literal["sang", "chieu"] | None = None
    so_ngay: int | None = Field(default=None, ge=1, le=v2.SO_NGAY_TOI_DA)
    kieu_di: Literal["nhe_nhang", "can_bang", "kham_pha"] | None = None
    so_thich: list[SoThich] | None = Field(default=None, max_length=SO_THICH_TOI_DA)
    tre_em: int | None = Field(default=None, ge=0, le=6)
    lon_tuoi: bool | None = None
    ngan_sach: Literal["binh_dan", "vua", "cao", "homestay"] | None = None


class HanhDongCHT(HanhDong):
    """Cờ `sua_lich_chua_ho_tro` (plan 2026-11-17-chua-ho-tro-plan.md): thêm `chua_ho_tro` — MODEL nhận "câu sửa lịch mà bộ hành động chưa làm
    được" (đổi chỗ / gộp / tách ngày, dời giờ cả lịch…). Không trường nào: câu hiện ra do code viết. Cờ tắt ⇒ khuôn `HanhDong` cũ (giống byte)."""

    loai: Literal[
        "bo_diem", "them_diem", "thay_diem", "doi_buoi", "doi_so_ngay",
        "doi_tham_so", "doi_hang_o", "doi_ngay_di", "chua_ho_tro",
    ]


class HanhDongToi(HanhDongCHT):
    """Cờ `sua_lich_buoi_toi` (21/11/2026): `buoi` có thêm "toi" để model NÓI LẠI ĐƯỢC điều người dùng nói. Khuôn chỉ có sáng / chiều ⇒ câu "dời X sang
    buổi tối" không có cách ghi đúng: Sonnet để trống buổi (người dùng thấy "Chưa rõ ngày / buổi" dù họ nói rõ — 5 / 9 lượt thật), luna đổi thành
    "chiều" (2 / 9). Xếp được vào buổi tối hay không vẫn do CODE quyết và trả lời (`ap`). Cờ tắt ⇒ khuôn `HanhDongCHT` cũ (giống byte)."""

    buoi: Literal["sang", "chieu", "toi"] | None = None


class HanhDongHoi(HanhDongCHT):
    """Cờ `sua_lich_kem_hoi` (21/11/2026): thêm `hoi_them` — MODEL báo "ngoài ý sửa lịch, tin này còn hỏi một thông tin". Không trường nào: hành động này
    không sửa gì, code chỉ dùng nó để thêm MỘT dòng cố định vào khối thay đổi (`CAU_HOI_THEM`). Vì sao: người dùng mô phỏng 21/11 — 4 / 4 tin vừa sửa
    lịch vừa hỏi, cả hai model: lịch được sửa, phần hỏi bị bỏ không một lời, người dùng phải hỏi tới lần ba. Cờ tắt ⇒ khuôn `HanhDongCHT` cũ (giống byte)."""

    loai: Literal[
        "bo_diem", "them_diem", "thay_diem", "doi_buoi", "doi_so_ngay",
        "doi_tham_so", "doi_hang_o", "doi_ngay_di", "chua_ho_tro", "hoi_them",
    ]


class HanhDongToiHoi(HanhDongToi):
    """Hai cờ `sua_lich_buoi_toi` + `sua_lich_kem_hoi` cùng bật: khuôn buổi tối có thêm `hoi_them`."""

    loai: Literal[
        "bo_diem", "them_diem", "thay_diem", "doi_buoi", "doi_so_ngay",
        "doi_tham_so", "doi_hang_o", "doi_ngay_di", "chua_ho_tro", "hoi_them",
    ]


class HanhDongToiHoiBo(HanhDongToiHoi):
    """Công tắc `bo_toi_hoi_lai` (23/11/2026; chủ dự án: bỏ hoạt động tối thì "nên hỏi lại người dùng đổi hoạt động hay là để trống"): `cach_toi` để
    model NÓI LẠI ĐƯỢC người dùng muốn gì với BUỔI TỐI vừa bị bỏ — "doi" = đổi sang hoạt động tối khác, "de_trong" = để trống tối đó; họ không nói ⇒
    trường để trống ⇒ CODE hỏi lại (`ap`), không tự chọn. Chỉ có nghĩa với `bo_diem` một hoạt động buổi tối. Công tắc tắt ⇒ khuôn cũ (giống byte)."""

    cach_toi: Literal["doi", "de_trong"] | None = None


@dataclass(frozen=True)
class EditOptions:
    """Feature flags and user-confirmation context passed into `ap`."""

    luu_tru: dict | None = None
    ngay_moi: dict | None = None
    them_khong_the: bool = False
    them_day: bool = False
    them_khu: bool = False
    them_han_che: bool = False
    bo_toi_de_trong: bool = False
    bo_toi_hoi_lai: bool = False
    toi_goi_ten: bool = False
    them_hoi_truoc: bool = False
    tu_xep: bool = False
    dong_y_doi_toi: bool = False
    dong_y_chen: bool = False
    chen_da_hoi: tuple = ()
    dong_y_doi_cho: frozenset = frozenset()
    cau: str | None = None


@dataclass
class EditState:
    """Mutable turn state threaded across up to `MAX_AP` edit handlers."""

    bang: v2.BangV2
    luu: dict
    khung: dict
    loai: list[str]
    ts: v2.ThamSoV2
    kq: dict
    opts: EditOptions
    tu_doi: set[str]
    da_hoi_mo_ho: set[tuple] = field(default_factory=set)
    truoc_doi: dict | None = None

    def reject(self, ten: str | None, ma: str, **extra) -> None:
        self.kq["khong_doi"].append({"diem": ten or "?", "ma_luat": ma, **extra})

    def name(self, i: str) -> str:
        return ten_cua_diem(self.bang, i)

    def noi_nhip(self) -> bool:
        return self.opts.them_day and (not self.ts.han_che or self.opts.them_han_che)

    def noi_khu(self) -> bool:
        return self.opts.them_khu and self.opts.them_day and not self.ts.han_che and v2.PHUT_KHU is not None


def ten_cua_diem(bang: v2.BangV2, id_: str) -> str:
    """Return display name of a place by ID."""
    return bang.theo_id[id_]["ten"]


def ten_muc_o(ngan_sach: str) -> str:
    """Return display label for a lodging budget tier."""
    if ngan_sach == "homestay":
        return "Homestay"
    return v2.ltl.TEN_MUC[v2.ltl.MUC_NGAN_SACH[ngan_sach]]


def loai_ly_do(ma) -> str | None:
    """Map `kiem_khung_v2` error codes to one reason key (`khu` > `kin` > `gio_mo`)."""
    ma = set(ma)
    return "khu" if ma & MA_LUAT_KHU else "kin" if ma & MA_LUAT_KIN else "gio_mo" if "ngoai_gio_mo" in ma else None


def loai_ly_do_cho(ma, noi_khu: bool) -> str | None:
    """Map `kiem_khung_v2` codes for slot-level add attempts, including far-zone and long-leg reasons."""
    ma = set(ma)
    if "cum_xa" in ma or (noi_khu and "qua_2_cum" in ma):
        return "khu_xa"
    if noi_khu and ma & {"khu_qua_xa", "ghep_khong_ke"}:
        return "chang_xa"
    if "han_che_qua_day" in ma and not ma & MA_LUAT_KHU:
        return "doan_nhe"
    return loai_ly_do(ma)


def gia_tri(f: str, v) -> str:
    """Format a trip parameter field value into Vietnamese display text."""
    if f == "tre_em":
        return f"{v} trẻ em"
    if f == "lon_tuoi":
        return "có" if v else "không"
    if f == "so_ngay":
        return f"{v} ngày"
    if f == "ngan_sach":
        return ten_muc_o(v)
    if f == "kieu_di":
        return {"nhe_nhang": "nhẹ nhàng", "can_bang": "cân bằng", "kham_pha": "khám phá nhiều"}.get(v, str(v))
    return ", ".join(v2.NHAN_LOAI.get(x, x) for x in v) or "không chọn"


def dd_mm(ngay: dt.date, hom_nay: dt.date | None = None) -> str:
    """Format date as d/m (or d/m/YYYY when year differs from `hom_nay`)."""
    return f"{ngay.day}/{ngay.month}" + (f"/{ngay.year}" if hom_nay is not None and ngay.year != hom_nay.year else "")


def ngay_goc_tu_luu(ngay_di: str | None) -> dt.date | None:
    """Parse ISO departure date from saved state, returning None if missing or malformed."""
    if not ngay_di:
        return None
    try:
        return dt.date.fromisoformat(str(ngay_di))
    except ValueError:
        return None


def nhan_thu_ngay(ngay_di: str | None, ngay_so: int) -> str | None:
    """Format calendar weekday + dd/mm for itinerary day `ngay_so` (e.g. 'Thứ Hai 28/12')."""
    goc = ngay_goc_tu_luu(ngay_di)
    if goc is None:
        return None
    d = goc + dt.timedelta(days=ngay_so - 1)
    thu_raw = THU[d.weekday()]
    thu = thu_raw[0].upper() + thu_raw[1:]
    return f"{thu} {d.day:02d}/{d.month:02d}"


def nhan_ngay_day_du(ngay_di: str | None, ngay_so: int, *, hoa: bool = False) -> str:
    """Format itinerary day number with optional weekday/date suffix."""
    goc_txt = ("Ngày " if hoa else "ngày ") + str(ngay_so)
    suffix = nhan_thu_ngay(ngay_di, ngay_so)
    return f"{goc_txt} ({suffix})" if suffix else goc_txt


def ts_from_dict(tham_so: dict) -> v2.ThamSoV2:
    """Reconstruct `ThamSoV2` from serialized dict state."""
    return v2.ThamSoV2(
        so_ngay=tham_so["so_ngay"], tre_em=tham_so["tre_em"], lon_tuoi=tham_so["lon_tuoi"],
        kieu_di=tham_so["kieu_di"], so_thich=tuple(tham_so["so_thich"]), nguoi_lon=tham_so.get("nguoi_lon"),
        ngan_sach=tham_so.get("ngan_sach"), toi_trong=tuple(tham_so.get("toi_trong") or ()),
        toi_chon=tuple((int(n), j) for n, j in tham_so.get("toi_chon") or ()),
        kieu_chua_chon=bool(tham_so.get("kieu_chua_chon")),
        loai_tru=tuple(dict.fromkeys(tham_so.get("loai_tru") or ())),
    )


def vi_tri(khung: dict) -> dict[str, tuple[int, str]]:
    """Map daytime place IDs in `khung` to `(day_number, session)`."""
    return {i: (ng["ngay"], b) for ng in khung["ngay"] for b in v2.BUOI_NGAY for i in ng["buoi"][b]}


def ngay_toi(khung: dict) -> dict[str, list[int]]:
    """Map evening activity IDs in `khung` to list of day numbers."""
    out: dict[str, list[int]] = {}
    for ng in khung["ngay"]:
        for i in ng["buoi"]["toi"]:
            out.setdefault(i, []).append(ng["ngay"])
    return out


def so_cho(cu: dict, moi: dict) -> dict:
    """Diff two frames across all sessions: `doi_cho`, `ra`, `vao`."""

    def cho(k: dict) -> dict[str, set]:
        out: dict[str, set] = {}
        for ng in k["ngay"]:
            for bu in v2.BUOI:
                for j in ng["buoi"][bu]:
                    out.setdefault(j, set()).add((ng["ngay"], bu))
        return out

    vt, vt_moi = cho(cu), cho(moi)
    return {
        "doi_cho": sorted(j for j in vt if j in vt_moi and vt_moi[j] != vt[j]),
        "ra": sorted(set(vt) - set(vt_moi)),
        "vao": sorted(set(vt_moi) - set(vt)),
    }


def sau_diem_chen(k: dict, i: str, cho: tuple[int, str]) -> list[str]:
    """Return place IDs placed after `i` within the same session `cho`."""
    buoi = next(x for x in k["ngay"] if x["ngay"] == cho[0])["buoi"][cho[1]]
    return buoi[buoi.index(i) + 1 :]


def cau_chen(bang: v2.BangV2, i: str, k: dict, cho: tuple[int, str]) -> str:
    """Build deterministic button/memory command string for insert-before confirmation."""
    sau = ten_cua_diem(bang, sau_diem_chen(k, i, cho)[0])
    return f"thêm {ten_cua_diem(bang, i)} vào buổi {NHAN_BUOI[cho[1]]} ngày {cho[0]}, đặt trước {sau}"


def cau_doi_cho(bang: v2.BangV2, i: str, cho: tuple[int, str], kia: str) -> str:
    """Build deterministic button/memory command string for swap-two-places confirmation."""
    return (
        f"dời {ten_cua_diem(bang, i)} sang buổi {NHAN_BUOI[cho[1]]} ngày {cho[0]}, "
        f"đổi chỗ với {ten_cua_diem(bang, kia)}"
    )


def hang_o_sau_cung(hanh_dong: list[HanhDong]) -> list[HanhDong]:
    """Extract misplaced `ngan_sach` into `doi_hang_o` and move all `doi_hang_o` actions last."""
    khac, hang = [], []
    for h in hanh_dong:
        if h.loai != "doi_hang_o" and h.ngan_sach is not None:
            hang.append(HanhDong(loai="doi_hang_o", ngan_sach=h.ngan_sach))
            h = h.model_copy(update={"ngan_sach": None})
            empty_params = all(getattr(h, f) is None for f in ("kieu_di", "so_thich", "tre_em", "lon_tuoi"))
            if h.loai == "doi_tham_so" and empty_params:
                continue
        (hang if h.loai == "doi_hang_o" else khac).append(h)
    return khac + hang


def tin_day(khung: dict, ngay: int, bang: v2.BangV2 | None = None) -> dict:
    """Build dense-day reporting payload for `ngay` from `khung['gio']`."""
    ng = next(x for x in khung["ngay"] if x["ngay"] == ngay)
    buoi = {
        b: {
            "so": len(ng["buoi"][b]),
            "tu": khung["gio"][ng["buoi"][b][0]].split("–")[0].strip(),
            "den": khung["gio"][ng["buoi"][b][-1]].split("–")[1].strip(),
        }
        for b in v2.BUOI_NGAY if ng["buoi"][b]
    }
    ts = khung["tham_so"]
    sat = v2.chieu_sat_toi(bang, khung, ngay) if bang is not None else None
    return {
        "ngay": ngay, "kieu_di": ts["kieu_di"], "buoi": buoi,
        **({"han_che": True} if ts["tre_em"] >= 1 or ts["lon_tuoi"] else {}),
        **({"chua_chon": True} if ts.get("kieu_chua_chon") else {}),
        **({"sat_toi": sat} if sat else {}),
    }


def chang_khu(bang: v2.BangV2, khung: dict, ngay: int) -> dict:
    """Build cross-zone leg summary for `ngay`."""
    so_khu, chang = v2.chang_khu(bang, next(x for x in khung["ngay"] if x["ngay"] == ngay))
    return {"ngay": ngay, "so_khu": so_khu, "chang": chang, "phut": max((c[2] for c in chang), default=0)}
