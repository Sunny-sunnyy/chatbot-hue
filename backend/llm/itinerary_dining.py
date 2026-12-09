"""Quán ăn gợi ý trong lịch bản 2 (plan `docs/superpowers/plans/2026-11-14-quan-trong-lich-plan.md`).

Mọi thứ do code: mỗi ngày, bữa trưa gần điểm cuối buổi sáng (không có sáng ⇒ điểm đầu buổi chiều),
bữa tối gần điểm buổi tối (không có ⇒ điểm cuối buổi chiều); ≤ 2 quán CÙNG CỤM với điểm đó và ≤ 2 km tới điểm,
quán ăn trước cà phê, trong cùng loại quán kho trước rồi tới nguồn chưa kiểm, gần điểm nhất, không lặp quán.
Model không chọn, không thấy tên quán (khối này không vào tin nhắn gửi model; an toàn này dựa cả vào
`nho_cau_tra_loi: false`). Không giờ / giá / điện thoại (nguồn mở không có ngày kiểm).
Bảng: `data/phase_9/lich_trinh/bang_quan_lich_v2.json`. Cụm thiếu quán ⇒ không có dòng.
"""
import json
import math
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote

from core.constants import MAP_BASE  # link do code dựng từ toạ độ, chỉ mở khi người dùng bấm

LOAI = {"quan_an": "quán ăn", "ca_phe": "cà phê"}
NHAN = {"du_lieu_mo": "Theo dữ liệu mở của thành phố", "osm": "Theo bản đồ mở"}  # kho ⇒ không nhãn
NGUON = ("kho", "du_lieu_mo", "osm")
SO_QUAN = 2
# "gần" = ≤ 2 km đường chim bay tới điểm: điểm không có toạ độ ⇒ không kiểm được ⇒ không dòng.
KM_TOI_DA = 2.0
TEN_TOI_DA = 80
# Ghi chú ăn uống cho điểm mà kho nói rõ không có quán để gợi ý (chữ theo kho).
GHI_CHU_AN = {
    ("aeon_mall", "toi"): (
        "AEON Mall có khu ăn uống ở tầng 1 và các nhà hàng ở tầng 4 — có thể ăn tối ngay tại đây."
    ),
    ("bach_ma", "trua"): (
        "Mang theo đồ ăn trưa khô và nước uống — khu Ngũ Hồ và đỉnh núi không có hàng quán bán đồ ăn."
    ),
    ("thac_nhi_ho", "toi"): "Điểm thường mở cửa tới 17:30 — ăn tối sau khi về nơi nghỉ.",
    ("dam_lap_an", "trua"): (
        "Dọc đường ven đầm có nhiều nhà hàng hải sản, hàu là đặc sản của đầm — có thể ăn ngay tại đây."
    ),
    ("dam_lap_an", "toi"): (
        "Dọc đường ven đầm có nhiều nhà hàng hải sản, hàu là đặc sản của đầm — có thể ăn ngay tại đây."
    ),
    ("deo_hai_van", "trua"): "Chân đèo phía bắc là khu Lăng Cô — ven đầm Lập An có nhiều nhà hàng hải sản.",
    ("deo_hai_van", "toi"): "Chân đèo phía bắc là khu Lăng Cô — ven đầm Lập An có nhiều nhà hàng hải sản.",
    ("lang_non_tay_ho", "trua"): (
        "Chưa có gợi ý quán gần làng (cách trung tâm khoảng 12 km) — "
        "nên ăn ở trung tâm trước hoặc sau khi ghé làng."
    ),
    ("lang_non_tay_ho", "toi"): (
        "Chưa có gợi ý quán gần làng (cách trung tâm khoảng 12 km) — "
        "nên ăn ở trung tâm trước hoặc sau khi ghé làng."
    ),
    ("pha_tam_giang", "trua"): (
        "Quán ăn dân dã ven đầm ở Đan Điền và Thuận An có bánh khoái cá kình — món đặc trưng của phá."
    ),
    ("pha_tam_giang", "toi"): (
        "Bữa tối: ven phá có sàn bè phục vụ hải sản tươi; "
        "quán dân dã ở Đan Điền, Thuận An có bánh khoái cá kình."
    ),
}
_ANH = re.compile(r"quan/[a-z0-9_]{1,40}")
_BAN = re.compile(r"[\x00-\x1f\x7f]|https?:|www\.|//|\]\(|[<>]")


GIO_TOI_DA = 160  # ký tự của `gio_kho`
BUA = {"trua", "toi"}  # hai bữa lịch gợi ý quán; `khong_bua` là tập con khác rỗng của tập này


def _ten_sach(ten: str) -> bool:
    return not _BAN.search(ten) and not any(unicodedata.category(ch) == "Cf" for ch in ten)


def nap_bang_quan(path: str | Path, cum_diem) -> dict:
    """Lúc khởi động (cờ `quan_lich`): mỗi quán đủ tên, loại đã biết, cụm trong bảng điểm, toạ độ, nguồn.

    Sai một dòng ⇒ không khởi động. Trả `{cum: [quán…]}`.
    """
    rows = json.loads(Path(path).read_text(encoding="utf-8"))["quan"]
    theo_cum: dict[str, list[dict]] = {}
    for q in rows:
        ten = q.get("ten")
        ok = (
            isinstance(ten, str)
            and 0 < len(ten.strip()) <= TEN_TOI_DA
            and _ten_sach(ten)
            and q.get("loai") in LOAI
            and q.get("cum") in cum_diem
            and q.get("nguon") in NGUON
            and isinstance(q.get("toa"), list)
            and len(q["toa"]) == 2
            and all(isinstance(x, (int, float)) for x in q["toa"])
            and (q["nguon"] != "kho" or isinstance(q.get("bai_id"), str))
            and (q["nguon"] != "osm" or str(q.get("link", "")).startswith("https://www.openstreetmap.org/"))
            and (
                q.get("anh") is None
                or (q["nguon"] != "kho" and isinstance(q["anh"], str) and _ANH.fullmatch(q["anh"]))
            )
            and (
                q.get("khong_bua") is None
                or (isinstance(q["khong_bua"], list) and q["khong_bua"] and set(q["khong_bua"]) <= BUA)
            )
            and (
                q.get("gio_kho") is None
                or (
                    isinstance(q["gio_kho"], str)
                    and 0 < len(q["gio_kho"].strip()) <= GIO_TOI_DA
                    and _ten_sach(q["gio_kho"])
                )
            )
        )
        if not ok:
            raise ValueError(f"bảng quán lịch: dòng không hợp lệ ({str(ten)[:40]!r})")
        theo_cum.setdefault(q["cum"], []).append(q)
    return theo_cum


def _km(a, b) -> float:
    """Khoảng cách theo đường chim bay (km) — chỉ để xếp quán gần trước, không in ra."""
    dlat, dlon = math.radians(b[0] - a[0]), math.radians(b[1] - a[1])
    h = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(dlon / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


haversine_km = _km


def _chon(
    ds: list[dict],
    toa_diem,
    da_dung: set,
    bua: str,
    da_dung_ten: set[str] | None = None,
) -> list[dict]:
    # bỏ quán giờ hoạt động không phủ bữa này (`khong_bua`); bữa chính ⇒ quán ăn trước, cà phê khi không có quán ăn
    ten_bo = da_dung_ten or ()
    gan = [
        (q, _km(toa_diem, q["toa"]))
        for q in ds
        if (q["ten"], tuple(q["toa"])) not in da_dung
        and q["ten"] not in ten_bo
        and bua not in q.get("khong_bua", ())
    ]
    gan = [(q, km) for q, km in gan if km <= KM_TOI_DA]
    xep = [q for q, _ in sorted(gan, key=lambda x: (x[0]["loai"] != "quan_an", NGUON.index(x[0]["nguon"]), x[1]))]
    an = [q for q in xep if q["loai"] == "quan_an"]
    return (an or xep)[:SO_QUAN]


def _hien(q: dict) -> dict:
    return {
        "ten": q["ten"],
        "loai": LOAI[q["loai"]],
        "nhan": NHAN.get(q["nguon"]),
        "bai_id": q.get("bai_id"),
        "anh": q.get("anh"),
        "map_url": MAP_BASE + quote(f"{q['toa'][0]},{q['toa'][1]}"),
    }


def _neo_bua_khong_doi(
    khung_cu: dict | None,
    khung: dict,
    an_cu: list[dict] | None,
) -> tuple[dict[tuple[int, str], dict], set[str]]:
    """Tách các bữa của ngày KHÔNG ĐỔI buổi để neo giữ quán ăn cũ + tập tên quán đã dùng."""
    giu_bua: dict[tuple[int, str], dict] = {}
    da_dung_ten: set[str] = set()
    if khung_cu is None or not an_cu:
        return giu_bua, da_dung_ten
    ngay_cu_map = {ng["ngay"]: ng["buoi"] for ng in khung_cu.get("ngay", ())}
    nguyen = {ng["ngay"] for ng in khung.get("ngay", ()) if ngay_cu_map.get(ng["ngay"]) == ng["buoi"]}
    for muc in an_cu:
        if muc.get("ngay") in nguyen:
            giu_bua[(muc["ngay"], muc["bua"])] = {**muc, "quan": [dict(q) for q in muc.get("quan", ())]}
            da_dung_ten.update(q["ten"] for q in muc.get("quan", ()) if q.get("ten"))
    return giu_bua, da_dung_ten


def an_uong(
    theo_cum: dict,
    bang,
    khung: dict,
    toa_do: dict | None,
    kho_truoc: bool = False,
    *,
    khung_cu: dict | None = None,
    an_cu: list[dict] | None = None,
) -> list[dict]:
    """`[{ngay, bua: "trua" | "toi", gan: tên điểm, quan: [...]}]` theo khung của bộ xếp.

    Bữa không có quán cùng cụm ⇒ không có mục, trừ điểm có `GHI_CHU_AN`.
    `kho_truoc`: bữa TRƯA ưu tiên điểm có quán CÓ BÀI TRONG KHO theo đường người đi.
    `khung_cu` + `an_cu`: neo giữ quán ăn của các ngày KHÔNG ĐỔI buổi khi sửa lịch (chống trôi quán ngoài ý muốn).
    """
    da_dung: set = set()
    giu_bua, da_dung_ten = _neo_bua_khong_doi(khung_cu, khung, an_cu)
    ra = []
    for ng in khung["ngay"]:
        sang, chieu = ng["buoi"].get("sang", []), ng["buoi"].get("chieu", [])
        toi = [j for j in ng["buoi"].get("toi", []) if j in bang.theo_id]
        trua = list(dict.fromkeys(sang[::-1] + chieu[:1]))
        for bua, ung_vien in (("trua", trua), ("toi", [toi[0]] if toi else chieu[-1:])):
            neo = giu_bua.get((ng["ngay"], bua))
            if neo is not None:
                ra.append(neo)
                continue
            if not ung_vien:
                continue

            def chon_o(j: str) -> list[dict]:
                toa = (toa_do or {}).get(j)
                return _chon(theo_cum.get(bang.theo_id[j]["cum"], []), toa, da_dung, bua, da_dung_ten) if toa else []

            diem, chon = ung_vien[0], []
            for j in ung_vien:
                chon = chon_o(j)
                if chon or (j, bua) in GHI_CHU_AN:
                    diem = j
                    break
            if kho_truoc and bua == "trua" and chon and not any(q["nguon"] == "kho" for q in chon):
                for j in dict.fromkeys(sang[-1:] + chieu[:1] + sang[::-1]):
                    c = chon_o(j)
                    if any(q["nguon"] == "kho" for q in c):
                        diem, chon = j, c
                        break
            d = bang.theo_id[diem]
            if chon:
                da_dung |= {(q["ten"], tuple(q["toa"])) for q in chon}
                ra.append({"ngay": ng["ngay"], "bua": bua, "gan": d["ten"], "quan": [_hien(q) for q in chon]})
            elif (diem, bua) in GHI_CHU_AN:
                ra.append({
                    "ngay": ng["ngay"],
                    "bua": bua,
                    "gan": d["ten"],
                    "quan": [],
                    "ghi_chu": GHI_CHU_AN[(diem, bua)],
                })
    return ra


def tom_tat_bua(a: dict) -> str:
    """Dòng mô tả một bữa ăn gợi ý (dùng chung cho lịch chữ và nguồn lịch đang có)."""
    ds = a.get("ghi_chu") or " · ".join(
        q["ten"] + (f" ({q['nhan']})" if q.get("nhan") else "")
        for q in (a.get("quan") or ())
        if isinstance(q, dict) and q.get("ten")
    )
    bua = "trưa" if a.get("bua") == "trua" else "tối"
    gan = a.get("gan")
    return f"ăn {bua} gần {gan}: {ds}" if gan else f"ăn {bua}: {ds}"


def dong_chu(an: list[dict]) -> list[str]:
    """Khối chữ thuần cho `ghep_chu` (nút chép / tải, lịch sử chat)."""
    if not an:
        return []
    dong = ["", "**Ăn uống gợi ý (gần điểm tham quan)**"]
    for a in an:
        dong.append(f"- Ngày {a['ngay']}, {tom_tat_bua(a)}")
    dong.append("Quán gợi ý theo vị trí. Hãy xem giờ mở cửa và giá trước khi đi.")
    return dong
