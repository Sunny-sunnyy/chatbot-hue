"""Bảng dữ liệu, hằng số và hàm tiện ích thuần của bộ xếp lịch v2."""
import datetime as dt
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from llm.distances import uoc_tinh_haversine
from llm.itinerary_v1 import BUOI, CUM_KE, LOAI_DIEM

BUOI_NGAY = ("sang", "chieu")
PHUT = {"ngan": 75, "nua_buoi": 150}  # 5c.3: phút tham quan
DI_CUNG_CUM, DI_CUM_KE = 15, 30  # 5c.3: phút đi giữa hai điểm trong một buổi
QUY = {"nhe_nhang": None, "can_bang": 210, "kham_pha": 240}  # None = đúng 1 điểm / buổi
KIEU_DI_MAC_DINH = "can_bang"
TOI_DA_BUOI = 2
# công tắc `sua_lich_them_khu`: một chặng giữa hai khu KHÔNG kề dài nhất bấy nhiêu phút
# (đếm 23/11 trên 108 lịch: giữ 907 / 916 lệnh làm được; chặng dài nhất 130 phút)
TRAN_PHUT_KHU = 60
# "a|b" ⇒ phút đi giữa hai ĐIỂM, lấy từ bảng khoảng cách (`khoang_cach.bang_phut`);
# nơi dựng cờ nạp lúc khởi động khi công tắc `sua_lich_them_khu` bật.
# None ⇒ dấu `khu_them` của khung không có tác dụng (`phut_di` trả None cho hai khu không kề).
_PHUT_KHU: dict[str, int] | None = None

GIO_KET_SANG_DAY = 13 * 60 + 30  # công tắc `sua_lich_them_day`: buổi sáng kết muộn nhất lúc này
GIO_KET_CHIEU_DAY = 18 * 60  # công tắc `sua_lich_them_day`: buổi chiều kết muộn nhất lúc này
# Công tắc `sua_lich_them_han_che`: đoàn có trẻ nhỏ / người lớn tuổi TỰ XIN thêm điểm
# thì ngày đó được vượt mức 1 điểm/buổi, 2 điểm/ngày tới các trần dưới.
HAN_CHE_BUOI_DAY, HAN_CHE_NGAY_DAY = 2, 3
# 23/11/2026: buổi sáng 8:00–13:30 với trẻ nhỏ là nặng nên chốt trần 13:00 / 17:00.
HAN_CHE_KET_SANG, HAN_CHE_KET_CHIEU = 13 * 60, 17 * 60
NGHI_TRUA = 60  # phút ăn trưa + đi sang điểm chiều
CAU_CHUA_DU_BAO = "Ngày này chưa có dự báo thời tiết nên lịch chưa xét mưa."
SO_NGAY_TOI_DA = 7
NGUONG_LOAI = 4  # spec §8 câu 4: loại có < 4 điểm trong bảng ⇒ ô sở thích đó không hiện
TRONG_NHA = {"trong_nha", "ngoai_troi", "ca_hai"}
COT_V8 = {"thoi_luong", "trong_nha", "bac_thang", "uu_tien"}  # 5c.1: thiếu ⇒ không khởi động khi cờ bật
LOAI_DIEM_THU_TU = ("di_tich", "am_thuc", "thien_nhien", "le_hoi_nghe_thuat", "chup_anh")

# 5c.3 giờ gợi ý (phút từ 0:00): sáng 8:00 · chiều 13:30; khám phá nhiều 7:30 · 13:00
GIO_BAT_DAU = {"kham_pha": {"sang": 450, "chieu": 780}, "khac": {"sang": 480, "chieu": 810}}
# Phân bờ sông Hương theo cụm (dùng cho phạt/đếm số lần qua cầu):
# bờ bắc gồm Kinh thành và Kim Long (Thiên Mụ, An Hiên, Điện Hòn Chén); các cụm còn lại ở bờ nam/đông/nam xa.
BO_BAC_CUM = frozenset({"kinh_thanh", "kim_long"})
BO_NAM_CUM = frozenset({"bo_nam", "an_cuu", "thuy_xuan", "lang_xa", "dong_bien", "nam_xa"})
# 5c.4: hoạt động tối chỉ ở khu trung tâm (kinh_thanh, bo_nam, an_cuu — AEON Mall cách trung tâm ~5 phút).
CUM_TOI = ("bo_nam", "kinh_thanh", "an_cuu")
CAU_TOI = {
    "xa": "Tối nghỉ sau chuyến đi xa.",
    "tre_em": "Để trống — đi cùng trẻ nhỏ nên lịch chỉ xếp buổi sáng và chiều.",
    "lon_tuoi": "Để trống — đi cùng người lớn tuổi nên lịch chỉ xếp buổi sáng và chiều.",
    "khong_co": "Tối tự do — chưa có hoạt động buổi tối phù hợp cho ngày này.",
    # `da_bo` (dấu `toi_trong`): người dùng bỏ hoạt động tối hoặc bỏ hết điểm ban ngày của ngày đi xa
    "da_bo": "Tối tự do — buổi tối của ngày này để trống.",
    "het_nhe": "Tối nghỉ — các hoạt động tối nhẹ gần trung tâm đã có ở những tối khác.",
}
# Công tắc `toi_nhe`: dòng lý do nối vào ghi chú mục buổi tối khi đoàn có trẻ nhỏ / người lớn tuổi
GHI_CHU_TOI_NHE = "hoạt động nhẹ, nên về sớm — đoàn mệt thì bỏ qua"

NGUONG_MUA = 60  # = `thoi_tiet.NGUONG_MUA` (không thêm ngưỡng mới — spec 5c.2)
# Xếp lại lịch khi mưa cần THÊM lượng mưa dự báo ≥ 6 mm / ngày (QCVN 84:2024).
MM_MUA_XEP = 6
THU_TU_MUA = {"trong_nha": 0, "ca_hai": 1, "ngoai_troi": 2}

ANH_SRC = "/anh/lich/"  # ảnh lịch tự host (frontend/public/anh/lich/) — CSP img-src 'self' không đổi
ANH_TRANG = "https://commons.wikimedia.org/"
FRONTEND_PUBLIC = Path(__file__).resolve().parents[3] / "frontend" / "public"

MUC_HAN_CHE = "mức nhẹ nhàng dành cho đoàn có trẻ nhỏ / người lớn tuổi"
KHE_TOI = 60  # buổi chiều kết cách giờ đầu mục buổi tối dưới 60 phút ⇒ dòng báo nhắc

NHAN_LOAI = {
    "di_tich": "di tích",
    "am_thuc": "ẩm thực",
    "thien_nhien": "thiên nhiên",
    "le_hoi_nghe_thuat": "lễ hội, nghệ thuật",
    "chup_anh": "chụp ảnh",
}
NHAN_BUOI = {"sang": "Sáng", "trua": "Trưa", "chieu": "Chiều", "toi": "Tối"}
NHAN_KIEU_DI = {"nhe_nhang": "nhẹ nhàng", "can_bang": "cân bằng", "kham_pha": "khám phá nhiều"}
NHAN_MUC = {"co_the_di_lai": "có thể đi lại", "kiem_lich_dien": "kiểm lịch diễn trước khi đi"}
CAU_MUC_TOI_DA = 30  # từ / câu (5c.6) — chỉ đếm để báo, không thay câu
CAU_GHI_CHU = {
    "kieu_di": "Chưa chọn kiểu đi nên mình xếp mức cân bằng.",
    "han_che_doi_kieu": (
        "Bạn chọn đi {kieu}, nhưng đoàn có trẻ em hoặc người lớn tuổi nên lịch này được xếp ở mức nhẹ nhàng."
    ),
    "han_che": "Đi cùng trẻ em hoặc người lớn tuổi nên mình xếp nhẹ nhàng: mỗi buổi một điểm, không xếp buổi tối.",
    "han_che_toi": (
        "Đi cùng trẻ em hoặc người lớn tuổi nên mình xếp nhẹ nhàng: "
        "mỗi buổi một điểm; buổi tối chỉ một hoạt động nhẹ gần trung tâm, nên về sớm."
    ),
    "so_thich": "Chưa chọn sở thích nên mình gợi ý điểm tiêu biểu, thêm một điểm thiên nhiên mỗi ngày.",
    "so_thich_khong_du": "Chưa chọn sở thích nên mình gợi ý các điểm tiêu biểu.",
    "thay_bac_thang": "{diem} có nhiều bậc thang nên mình xếp {thay} cùng khu thay vào.",
    "thieu_uu_tien": (
        "Lịch này chưa xếp được điểm tiêu biểu nhất cho sở thích {so_thich}"
        " — thêm ngày thì mình xếp được nhiều điểm hơn."
    ),
    "tam_dung_mua": "{diem} đang tạm dừng đón khách vào thời gian này trong năm nên mình chưa xếp.",
    "bac_thang": "{diem} có nhiều bậc thang — cân nhắc khi đi cùng trẻ nhỏ hoặc người lớn tuổi.",
}
TEN_CHANG = {
    "kinh_thanh": "Kinh thành",
    "bo_nam": "Bờ nam sông Hương",
    "an_cuu": "An Cựu",
    "thuy_xuan": "Thủy Xuân — lăng và đồi thông",
    "kim_long": "Kim Long",
    "lang_xa": "Lăng xa thượng nguồn",
    "dong_bien": "Đầm phá và biển",
    "nam_xa": "Phía nam xa",
}

NGUON_LICH_SOURCE = "lich-dang-co"  # `source` của nguồn — không phải bài kho (không `bai_id`)
TIEU_DE_NGUON_LICH = "Lịch bạn đang có"
MUC_NGUON_LICH = "Lịch tham quan đã lưu của cuộc trò chuyện này (hệ thống tính)"
DONG_TIEN_VE_CHUA_CO = (
    "Tiền vé của lịch: chưa có bảng giá theo từng điểm nên chưa tính được tổng; giá từng điểm xem bài vé."
)
_KHOANG_GIO = re.compile(r"(\d{1,2}):(\d{2}) – (\d{1,2}):(\d{2})")


def phut_khu() -> dict[str, int] | None:
    """Đọc bảng phút đi giữa các khu không kề hiện hành (tôn trọng cả monkeypatch trực tiếp lên `PHUT_KHU`)."""
    pkg = sys.modules.get("llm.itinerary_v2")
    if pkg is not None and "PHUT_KHU" in pkg.__dict__:
        return pkg.__dict__["PHUT_KHU"]
    if "PHUT_KHU" in globals():
        return globals()["PHUT_KHU"]
    return _PHUT_KHU


def __getattr__(name: str) -> Any:
    if name == "PHUT_KHU":
        return phut_khu()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def dat_phut_khu(bang_phut: dict[str, int] | None) -> None:
    """Cập nhật bảng phút đi giữa các khu không kề ở một nguồn duy nhất."""
    global _PHUT_KHU
    _PHUT_KHU = bang_phut
    globals().pop("PHUT_KHU", None)
    pkg = sys.modules.get("llm.itinerary_v2")
    if pkg is not None:
        pkg.__dict__.pop("PHUT_KHU", None)


@dataclass(frozen=True)
class BangV2:
    diem: tuple[dict, ...]
    theo_id: dict
    cum: dict
    uu_tien: dict  # sở thích | "chung" ⇒ danh sách id theo thứ tự 1–4
    loai_hien: tuple[str, ...]  # sở thích đủ điểm để hiện trên biểu mẫu (thứ tự như `LOAI_DIEM_THU_TU`)
    nhac_mua_chung: dict | None
    # Công tắc `toi_nhe`: id các hoạt động tối NHẸ cho đoàn có trẻ nhỏ / người lớn tuổi.
    toi_nhe: tuple[str, ...] = ()
    # Bảng v13: thứ tự CHỌN hoạt động buổi tối (`thu_tu_toi`).
    thu_tu_toi: tuple[str, ...] = ()


@dataclass(frozen=True)
class ThamSoV2:
    so_ngay: int
    tre_em: int = 0
    lon_tuoi: bool = False
    kieu_di: str | None = None  # None ⇒ `KIEU_DI_MAC_DINH`, có dòng giả định
    so_thich: tuple[str, ...] = ()
    nguoi_lon: int | None = None  # chỉ vào lời văn / dòng "Mình hiểu"; không vào bộ xếp
    ngan_sach: str | None = None  # mức chỗ ở: chỉ đổi ô "Nơi ở"; không vào bộ xếp, không vào "Mình hiểu"
    # Công tắc `bo_toi_de_trong`: các NGÀY người dùng đã bỏ hoạt động buổi tối ⇒ tối đó để trống sau đó.
    toi_trong: tuple[int, ...] = ()
    # Công tắc `bo_toi_hoi_lai`: (ngày, id) hoạt động buổi tối được GHIM sau lệnh đổi hoạt động tối ngày N.
    toi_chon: tuple[tuple[int, str], ...] = ()
    # Kiểu đi của lịch là mức MẶC ĐỊNH, người dùng chưa chọn (theo khung qua mọi lượt sửa).
    kieu_chua_chon: bool = False
    # Danh sách id điểm khách yêu cầu loại trừ (không đi / bỏ qua / tránh) ngay khi lập lịch.
    loai_tru: tuple[str, ...] = ()

    @property
    def han_che(self) -> bool:
        return self.tre_em >= 1 or self.lon_tuoi


def tu_truong(moi: dict) -> ThamSoV2:
    """Giá trị biểu mẫu khuôn mới (`hoi_lai.doi_sang_moi` đã áp cho giá trị cũ) ⇒ tham số bộ xếp."""
    so_thich = moi.get("so_thich") or ()
    raw_lt = moi.get("loai_tru") or ()
    loai_tru = tuple(dict.fromkeys(str(x).strip() for x in raw_lt if isinstance(x, str) and str(x).strip()))
    return ThamSoV2(
        so_ngay=int(moi["so_ngay"]),
        tre_em=moi.get("tre_em") or 0,
        lon_tuoi=bool(moi.get("lon_tuoi")),
        kieu_di=moi.get("kieu_di"),
        so_thich=tuple([so_thich] if isinstance(so_thich, str) else so_thich),
        nguoi_lon=moi.get("nguoi_lon"),
        ngan_sach=moi.get("ngan_sach"),
        loai_tru=loai_tru,
    )


def _validate_place_row(d: dict, theo_id: dict, cum: dict) -> None:
    req = {"id", "ten", "cum", "loai", "gio_mo_cua", "nguon", "buoi", "quan_the", "luu_y", "ten_khac"} | COT_V8
    missing = req - set(d)
    if missing:
        raise ValueError(f"bảng điểm v2: {d.get('id')} thiếu {sorted(missing)}")
    bad = (
        d["id"] in theo_id
        or d["cum"] not in cum
        or not d["loai"]
        or not set(d["loai"]) <= LOAI_DIEM
        or d["thoi_luong"] not in PHUT
        or d["trong_nha"] not in TRONG_NHA
        or d["bac_thang"] not in ("nhieu", "vua", None)
        or not d["buoi"]
        or not set(d["buoi"]) <= set(BUOI)
    )
    if bad:
        raise ValueError(f"bảng điểm v2: {d['id']} sai giá trị")
    mo_ta = d.get("doan_mo_ta")
    if mo_ta is not None and not (isinstance(mo_ta, str) and mo_ta.startswith(d["nguon"] + "#")):
        raise ValueError(
            f"bảng điểm v2: {d['id']} doan_mo_ta phải là chunk_id của chính file nguồn ({d['nguon']}#<số>)"
        )


def nap_bang_v2(path: str | Path) -> BangV2:
    """Đọc + kiểm bảng v8 lúc khởi động; sai khuôn ⇒ `ValueError`."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    cum, diem = data["cum"], data["diem"]
    theo_id: dict[str, dict] = {}
    for d in diem:
        _validate_place_row(d, theo_id, cum)
        theo_id[d["id"]] = d
    uu_tien = data["uu_tien_theo_so_thich"]
    for khoa, ids in uu_tien.items():
        if khoa != "chung" and khoa not in LOAI_DIEM:
            raise ValueError(f"bảng điểm v2: ưu tiên của sở thích lạ {khoa}")
        for id_ in ids:
            if id_ not in theo_id or (khoa != "chung" and khoa not in theo_id[id_]["loai"]):
                raise ValueError(f"bảng điểm v2: ưu tiên {khoa} trỏ tới {id_} không có / không hợp sở thích")
    if "chung" not in uu_tien:
        raise ValueError("bảng điểm v2: thiếu danh sách ưu tiên 'chung'")
    loai_hien = tuple(loai for loai in LOAI_DIEM_THU_TU if sum(loai in d["loai"] for d in diem) >= NGUONG_LOAI)
    toi_nhe = tuple(data.get("toi_nhe") or ())
    bad_nhe = any(
        i not in theo_id
        or "toi" not in theo_id[i]["buoi"]
        or theo_id[i]["cum"] not in CUM_TOI
        or theo_id[i].get("ngay_hoat_dong")
        for i in toi_nhe
    )
    if bad_nhe:
        raise ValueError("bảng điểm v2: `toi_nhe` phải là hoạt động buổi tối diễn mọi tối ở hai cụm trung tâm")
    thu_tu_toi = tuple(data.get("thu_tu_toi") or ())
    if len(set(thu_tu_toi)) != len(thu_tu_toi) or any(
        i not in theo_id or "toi" not in theo_id[i]["buoi"] for i in thu_tu_toi
    ):
        raise ValueError("bảng điểm v2: `thu_tu_toi` phải là các hoạt động buổi tối của bảng, không lặp")
    return BangV2(tuple(diem), theo_id, cum, uu_tien, loai_hien, data.get("nhac_mua_chung"), toi_nhe, thu_tu_toi)


def nap_bang_anh(path: str | Path, bang: BangV2) -> dict[str, dict]:
    """Bảng ảnh lịch (`bang_anh_v1.json`) ⇒ {id_diem: {src, tac_gia, giay_phep, trang[, chu_thich]}}."""
    out = {}
    for a in json.loads(Path(path).read_text(encoding="utf-8"))["anh"]:
        id_, src = a.get("id_diem"), a.get("src") or ""
        if id_ not in bang.theo_id or id_ in out:
            raise ValueError(f"bảng ảnh: {id_} không có trong bảng điểm hoặc lặp")
        valid_file = (
            src.startswith(ANH_SRC)
            and "/" not in src[len(ANH_SRC) :]
            and src.endswith(".jpg")
            and (FRONTEND_PUBLIC / src.lstrip("/")).is_file()
        )
        if not valid_file:
            raise ValueError(f"bảng ảnh: {id_} src phải là file có thật dưới {ANH_SRC}")
        trang = str(a.get("trang") or "")
        hop_le = (
            (a.get("tac_gia") and a.get("giay_phep"))
            if trang.startswith(ANH_TRANG)
            else (
                (a.get("nguon") == "web" and trang.startswith("https://"))
                or (a.get("nguon") == "user" and not trang)
            )
        )
        if not hop_le:
            raise ValueError(
                f"bảng ảnh: {id_} thiếu tác giả / giấy phép (ảnh Commons), "
                "nguồn web + trang https (ảnh web) hoặc nguồn user không kèm trang"
            )
        out[id_] = {k: a[k] for k in ("src", "tac_gia", "giay_phep", "trang", "chu_thich", "doi", "nguon") if a.get(k)}
    return out


def kiem_doan_mo_ta(bang: BangV2, lay_doan) -> None:
    """Lúc khởi động: mọi `doan_mo_ta` của bảng phải có trong chỉ mục đang chạy."""
    can = {d["id"]: d["doan_mo_ta"] for d in bang.diem if d.get("doan_mo_ta")}
    co = lay_doan(list(can.values()))
    thieu = sorted(f"{i}: {c}" for i, c in can.items() if c not in co)
    if thieu:
        raise ValueError(
            f"bảng điểm v2: {len(thieu)} doan_mo_ta không có trong chỉ mục "
            f"(dựng lại chỉ mục ⇒ cập nhật bảng): {'; '.join(thieu)}"
        )


def bu_phut_khu(bang: BangV2, phut: dict[str, int]) -> dict[str, int]:
    """Bảng phút đủ cho MỌI cặp điểm ban ngày ở hai khu không kề."""
    ngay = [d for d in bang.diem if set(d["buoi"]) & set(BUOI_NGAY)]
    xa: dict[tuple[str, str], int] = {}
    for a in ngay:
        for b in ngay:
            m = phut.get(f"{a['id']}|{b['id']}")
            if m is not None:
                xa[(a["cum"], b["cum"])] = max(m, xa.get((a["cum"], b["cum"]), 0))
    du = dict(phut)
    for a in ngay:
        for b in ngay:
            if a["id"] != b["id"] and f"{a['id']}|{b['id']}" not in du and (a["cum"], b["cum"]) in xa:
                du[f"{a['id']}|{b['id']}"] = xa[(a["cum"], b["cum"])]
    return du


def phut_di(a: dict, b: dict) -> int | None:
    if a["cum"] == b["cum"]:
        return DI_CUNG_CUM
    return DI_CUM_KE if b["cum"] in CUM_KE.get(a["cum"], ()) else None


def phut_noi(a: dict, b: dict, khu: bool) -> int | None:
    """Phút đi giữa hai điểm liền nhau; ngày `khu` lấy từ bảng khoảng cách nếu không kề."""
    di = phut_di(a, b)
    pk = phut_khu()
    if di is None and khu and pk is not None:
        return pk.get(f"{a['id']}|{b['id']}")
    return di


def la_qua_song(a: dict, b: dict) -> bool:
    """True nếu đi giữa `a` và `b` chuyển giữa hai cụm khác bờ sông Hương."""
    ca, cb = a.get("cum"), b.get("cum")
    if not ca or not cb or ca == cb:
        return False
    return (ca in BO_BAC_CUM) != (cb in BO_BAC_CUM)


def _la_so_huu_han(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val)


def _toa_do_hop_le(val: Any) -> tuple[float, float] | None:
    if isinstance(val, (tuple, list)) and len(val) == 2 and _la_so_huu_han(val[0]) and _la_so_huu_han(val[1]):
        return float(val[0]), float(val[1])
    return None


def phut_di_thuc(
    a: dict,
    b: dict,
    *,
    phut_bang: dict[str, int] | None = None,
    toa_do: dict[str, tuple[float, float] | None] | None = None,
    bu_cum: bool = True,
) -> int | None:
    """Phút đi thực tế `a -> b` theo OSRM (`phut_khu()` / `bang_phut()`), dự phòng Haversine rồi cụm.

    Không thay đổi `phut_di()` để giữ nguyên 100% tương thích ngược cho `greedy_v2` và `schedule_edit`.
    Lưu ý: trên `diem_toa_do_v12.json`, `kg_le_ba_dang` hiện để `vi_do/kinh_do = null` ("không đoán") nên
    chỉ kích hoạt Haversine khi có toạ độ hợp lệ; nếu không sẽ dùng giá trị bù cụm trong `bu_phut_khu` hoặc `phut_di`.
    """
    id_a, id_b = a["id"], b["id"]
    if id_a == id_b:
        return 0
    bang = phut_khu() if phut_bang is None else phut_bang
    if bang is not None:
        m = bang.get(f"{id_a}|{id_b}")
        if m is None:
            m = bang.get(f"{id_b}|{id_a}")
        if m is not None:
            return int(m)
    if toa_do is not None:
        pa, pb = _toa_do_hop_le(toa_do.get(id_a)), _toa_do_hop_le(toa_do.get(id_b))
        if pa is not None and pb is not None:
            _, phut_raw = uoc_tinh_haversine(pa[0], pa[1], pb[0], pb[1])
            return -(-phut_raw // 5) * 5
    return phut_di(a, b) if bu_cum else None


def nghi_trua(a: dict, b: dict, khu: bool) -> int | None:
    """Khoảng nghỉ giữa điểm cuối sáng `a` và đầu chiều `b` của ngày được dày."""
    if phut_di(a, b) is not None or not khu:
        return NGHI_TRUA
    m = phut_noi(a, b, True)
    return None if m is None else NGHI_TRUA + m


def ra_phut(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def in_gio(a: int, b: int) -> str:
    return f"{a // 60}:{a % 60:02d} – {b // 60}:{b % 60:02d}"


def dat_gio(d: dict, t: int) -> tuple[int, int] | None:
    """Lần ghé bắt đầu sớm nhất lúc `t` ⇒ (bắt đầu, kết thúc) nằm gọn trong một khung `gio_mo`."""
    dai = PHUT[d["thoi_luong"]]
    if not d.get("gio_mo"):
        return t, t + dai
    for mo, dong in d["gio_mo"]:
        s = max(t, ra_phut(mo))
        if s + dai <= ra_phut(dong):
            return s, s + dai
    return None


def doc_gio(chuoi: str | None) -> tuple[int, int] | None:
    """Ngược của `in_gio`: '8:00 – 10:30' ⇒ (480, 630) phút."""
    m = _KHOANG_GIO.fullmatch(chuoi or "")
    if m is None:
        return None
    a, b = int(m[1]) * 60 + int(m[2]), int(m[3]) * 60 + int(m[4])
    return (a, b) if a < b and int(m[2]) < 60 and int(m[4]) < 60 else None


def in_thoi_luong(phut: int) -> str:
    gio, le = divmod(phut, 60)
    return f"{gio} giờ {le} phút" if gio and le else f"{gio} giờ" if gio else f"{le} phút"


def tam_dung(d: dict, ngay: dt.date | None) -> bool:
    """5c.2 (i): điểm tạm dừng đón khách theo mùa, ngày đó rơi vào tháng dừng."""
    m = d.get("mua_luu_y") or {}
    return ngay is not None and bool(m.get("bo_khoi_lich")) and ngay.month in m.get("thang", ())


def dung_thu(d: dict, ngay: dt.date | None) -> bool:
    """Thứ hoạt động (`ngay_hoat_dong`) và thứ đóng cửa (`dong_cua_thu`) theo ngày thực."""
    if ngay is not None and ngay.weekday() in (d.get("dong_cua_thu") or ()):
        return False
    thu = d.get("ngay_hoat_dong") or []
    return not thu or (ngay is not None and ngay.weekday() in thu)


def diem_v2(khung: dict) -> list[str]:
    return [j for ng in khung["ngay"] for b in BUOI for j in ng["buoi"][b]]


def diem_ban_ngay(khung: dict) -> list[str]:
    """Điểm tham quan sáng / chiều (không gồm hoạt động tối)."""
    return [j for ng in khung["ngay"] for b in BUOI_NGAY for j in ng["buoi"][b]]


def moi_muc(lich: dict) -> list[dict]:
    """Mục model viết câu (tham quan, hoạt động tối); mục 'nghỉ' là dòng do code."""
    return [m for ng in lich["ngay"] for m in ng["muc"] if m["loai"] != "nghi"]


def co_suat_dien(diem: dict) -> bool:
    """Điểm tối là buổi diễn ⇒ cần nhãn 'kiểm lịch diễn' khi chưa có ngày đi."""
    return "le_hoi_nghe_thuat" in diem["loai"]


def bai_cua_diem(bang: BangV2, id_: str) -> str | None:
    """Đường dẫn bài kho để TÊN ĐIỂM trên thẻ lịch bấm mở — chỉ dòng đứng trước giữ link khi dùng chung bài."""
    nguon = bang.theo_id[id_]["nguon"]
    return nguon if next(d["id"] for d in bang.diem if d["nguon"] == nguon) == id_ else None


def ten_cua(diem: dict) -> list[str]:
    return [diem["ten"], *diem["ten_khac"]]
