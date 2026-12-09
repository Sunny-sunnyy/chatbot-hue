"""Công tắc `so_tay` — SỔ TAY CHO CHUYẾN ĐI dựng từ lịch đang lưu của cuộc.

Chia việc code ↔ model (luật nền: thứ phải luôn đúng do code làm):
- DÀN Ý do code lấy từ lịch: mỗi điểm một mục, mỗi ngày một mục ăn uống, cuối cùng "Trước khi đi".
- ĐỊA CHỈ / GIỜ MỞ CỬA / GIÁ VÉ do code chép từ bảng "thẻ nơi" (`the_noi.Bang`); ăn uống = đúng quán gợi ý
  của lịch (`lich["an"]`). Model KHÔNG viết giờ / giá: ý nào của model chứa giờ hoặc giá bị bỏ (`loc_y`).
- Model chỉ viết hai danh sách ngắn cho mỗi điểm ("Nên xem", "Lưu ý") và một danh sách "Đi lại", mỗi ý kèm số nguồn;
  code giữ ĐỘ DÀI và bỏ ý không có nguồn hợp lệ.
- Ô thiếu là MỘT khuôn do code đặt (`kieu: "thieu"`). Model không tự viết câu thiếu.

Module thuần (không đọc cấu hình, không SDK, không mạng); route `api/routes/so_tay.py` nối tìm kho + model.
"""
import math
import re
import unicodedata

from llm import place_cards as thn
from llm.full_corpus_prompt import MAY_HAVE_CHANGED_NOTICE

TRAN_Y = {"nen_xem": 4, "luu_y": 3, "di_lai": 4}   # số ý nhiều nhất mỗi danh sách
TRAN_KY_TU = 200                                    # một ý dài hơn ⇒ bỏ (lời dặn xin dưới 30 từ)
SO_DOAN_BANG_CHUNG = 8                              # số đoạn kho đưa cho model ở một mục
NHAN = {"nen_xem": "Nên xem", "luu_y": "Lưu ý", "di_lai": "Đi lại"}
NHAN_BUA = {"trua": "Bữa trưa", "toi": "Bữa tối"}
MUC_QUAN = "Quán gợi ý của lịch (theo vị trí điểm tham quan)"
CAU_TIM_DIEM = "{ten}: những điểm đáng xem và lưu ý khi tham quan"
# cụm để xếp các đoạn TRONG bài của một điểm khi lần tìm chung mang về ít đoạn của bài đó
CUM_TRONG_BAI = (
    "điểm đáng xem nổi bật kiến trúc công trình cảnh quan trải nghiệm tham quan lưu ý quy tắc ứng xử trang phục"
)
SO_DOAN_TU_TIM = 4   # nhiều nhất chừng này đoạn của bài lấy theo thứ hạng của lần tìm
# Hai chỗ dành riêng cho đoạn LỜI DẶN, xếp bằng cụm riêng
CUM_LOI_DAN = "lưu ý du khách trang phục ứng xử quy tắc nên không được giữ yên lặng xin phép an toàn giày"
SO_DOAN_LOI_DAN = 2
CAU_TIM_DI_LAI = "Đi lại giữa các điểm tham quan ở Huế: taxi, xe máy, xe đạp, xích lô, thuyền"
# Một VẾ câu của model NÓI VỀ giờ mở cửa hoặc giá ⇒ vế đó bị gỡ (`go_ve_gio_gia`)
_SO_TIEN = re.compile(
    r"\d[\d.,]*\s*(?:đồng|đ\b|vnd|vnđ|k\b)|\d[\d.,]*\s*(?:nghìn|ngàn|triệu)"
    r"(?!\s*(?:lượt|người|khách|m\b|m²|m2|km|ha|năm))"
)
_SO_NGHIN = re.compile(r"\d{2,3}\.\d{3}")
_TU_VE = re.compile(r"\bvé\b|\bphí\b|người lớn|trẻ em")
_KHONG_THU = re.compile(
    r"không (?:thu|mất) (?:phí|tiền)|không bán vé|vào (?:cửa|cổng) tự do|không niêm yết|giờ mở cửa|ngừng bán vé"
)
_MIEN_PHI_VE = re.compile(
    r"miễn phí[^,;.]*(?:\bvé\b|vào cửa|vào cổng|tham quan)|(?:\bvé\b|vào cửa|vào cổng|tham quan)[^,;.]*miễn phí"
)
_MO_DONG = re.compile(
    r"mở cửa|đóng cửa|giờ mở|mở từ|mở (?:cho|đón) khách|đón khách|hoạt động từ|nghỉ trưa|tham quan được từ"
)
_MOC_GIO = re.compile(
    r"\d{1,2}\s*(?:h|g|:)\s*\d{0,2}(?!\w)|\b\d{1,2}\s*giờ\b|thứ (?:hai|ba|tư|năm|sáu|bảy)|"
    r"chủ nhật|hằng ngày|hàng ngày|cả ngày|cả tuần"
)


_PHU_THUOC = re.compile(r"(?:trừ|ngoại trừ|kể cả|riêng|trong đó|sau đó)\b", re.IGNORECASE)
_TIEN_KHONG_SO = re.compile(r"miễn phí|\bgiảm\b|phụ thu|trả thêm", re.IGNORECASE)


def noi_gio_gia(ve: str) -> bool:
    """Một vế câu có nói giờ mở cửa hoặc giá không."""
    v = _nfc(ve).casefold()
    return bool(
        _SO_TIEN.search(v)
        or (_SO_NGHIN.search(v) and _TU_VE.search(v))
        or _KHONG_THU.search(v)
        or _MIEN_PHI_VE.search(v)
        or (_MO_DONG.search(v) and _MOC_GIO.search(v))
    )


_TU = re.compile(r"[^\W_]+", re.UNICODE)
DIA_CHI_DAI = 120   # dòng địa chỉ dài hơn ⇒ cắt ở dấu ngoặc đầu
_MA = re.compile(r"\s*\[\s*(?:nguồn\s*)?\d+\s*\]", re.IGNORECASE)
_NHAN_DIA_CHI = re.compile(r"^(địa chỉ[^:]{0,25}|khu vực)\s*:\s*", re.IGNORECASE)
_NHAN_GIO = re.compile(r"^giờ (mở cửa|hoạt động)[^:]{0,25}:\s*", re.IGNORECASE)
NHOM_CO_VE = "heritages/"   # chỉ di tích mới có ô "Giá vé"


def _nfc(chu: str) -> str:
    return unicodedata.normalize("NFC", chu or "")


def dan_y(lich: dict) -> list[dict]:
    """Lịch ⇒ các mục của sổ tay theo thứ tự in (`id_diem` để route lấy bài / thẻ nơi)."""
    muc, an = [], {}
    for a in lich.get("an") or ():
        an.setdefault(a["ngay"], []).append(a)
    for ng in lich["ngay"]:
        for m in ng["muc"]:
            if not m.get("id_diem"):
                continue  # tối nghỉ: dòng do code của lịch, không có gì để viết
            anh = {"src": m["anh"]["src"]} if m.get("anh") and m["anh"].get("src") else None
            muc.append({
                "id": m["id_muc"],
                "loai": "diem",
                "ngay": ng["ngay"],
                "buoi": m["buoi"],
                "ten": m["ten"],
                "gio": m.get("gio"),
                "bai_id": m.get("bai_id"),
                "anh": anh,
                "id_diem": m["id_diem"],
            })
        if an.get(ng["ngay"]):
            muc.append({
                "id": f"n{ng['ngay']}-an",
                "loai": "an_uong",
                "ngay": ng["ngay"],
                "buoi": None,
                "ten": f"Ăn uống ngày {ng['ngay']}",
                "gio": None,
                "bai_id": None,
                "anh": None,
                "an": an[ng["ngay"]],
            })
    muc.append({
        "id": "truoc-khi-di",
        "loai": "truoc_khi_di",
        "ngay": None,
        "buoi": None,
        "ten": "Trước khi đi",
        "gio": None,
        "bai_id": None,
        "anh": None,
    })
    o_dau = lich.get("o_dau")
    if isinstance(o_dau, dict) and o_dau.get("co_so"):
        muc.append({
            "id": "noi-o-goi-y",
            "loai": "luu_tru",
            "ngay": None,
            "buoi": None,
            "ten": "Nơi ở gợi ý trong lịch",
            "gio": None,
            "bai_id": None,
            "anh": None,
            "o_dau": o_dau,
        })
    return muc


def muc_luu_tru(o_dau: dict) -> tuple[list[dict], list[dict]]:
    """Mục 'Nơi ở gợi ý trong lịch' (0 USD, chép trực tiếp từ `lich['o_dau']`, không gọi LLM, không nêu giá phòng)."""
    if not isinstance(o_dau, dict):
        return [], []
    from llm.itinerary_lodging import TEN_KHU

    blocks: list[dict] = []
    khu_raw = (o_dau.get("ten_khu") or o_dau.get("khu") or "").strip()
    khu = TEN_KHU.get(khu_raw, khu_raw)
    if khu:
        khu = khu[:1].upper() + khu[1:]
    ly_do = (o_dau.get("ly_do") or "").strip()
    if khu:
        mo_ta = f"{khu} — {ly_do}" if ly_do else khu
        blocks.append({"nhan": "Khu vực thuận tiện", "kieu": "chu", "chu": mo_ta, "gach": None})
    gach: list[str] = []
    for cs in (o_dau.get("co_so") or ())[:5]:
        ten = (cs.get("ten") or "").strip()
        if not ten:
            continue
        sao = cs.get("sao")
        hang = f" ({sao} sao)" if isinstance(sao, int) and sao > 0 else (f" ({cs['hang']})" if cs.get("hang") else "")
        dia_chi = (cs.get("dia_chi") or "").strip()
        dong = f"{ten}{hang}" + (f" — {dia_chi}" if dia_chi else "")
        gach.append(dong)
    if gach:
        blocks.append({"nhan": "Gợi ý lưu trú tham khảo", "kieu": "gach", "chu": None, "gach": gach})
    blocks.append({
        "nhan": None,
        "kieu": "chu",
        "chu": "Gợi ý theo vị trí và hạng sao. Hãy xem giá và phòng còn trống trên trang đặt phòng.",
        "gach": None,
    })
    return blocks, []


def ra_giao_dien(muc: dict) -> dict:
    return {k: muc[k] for k in ("id", "loai", "ngay", "buoi", "ten", "gio", "bai_id", "anh")}


def _gia_ve_str(x: str) -> str | None:
    if re.fullmatch(r"[\d.]+", x):
        return f"{x} đồng"
    return x.lower() if x else None


def _ve_chu(hang: str) -> str | None:
    """Hàng bảng vé lẻ ⇒ 'người lớn ... · trẻ em 7–12 tuổi ...'."""
    o = [x.strip() for x in hang.strip().strip("|").split("|")]
    if len(o) < 2:
        return None
    lon, tre = _gia_ve_str(o[-2]), _gia_ve_str(o[-1])
    parts = (
        f"người lớn {lon}" if lon else None,
        f"trẻ em 7–12 tuổi {tre}" if tre else None,
    )
    return " · ".join(p for p in parts if p) or None


def du_kien(noi: "thn.Noi | None", bang_the: "thn.Bang | None", bai_id: str | None) -> tuple[list[dict], list[dict]]:
    """Các dòng dữ kiện của MỘT điểm do code chép NGUYÊN từ bài kho (bảng thẻ nơi): `(đoạn, nguồn)`.

    KHÔNG lấy giờ từ bảng điểm của lịch (`gio_mo_cua`).
    """
    doan, nguon = [], []

    def them_nguon(title: str, rel: str, muc: str, trich: list[str]) -> int:
        nguon.append({
            "id": len(nguon) + 1,
            "title": title,
            "bai_id": rel or None,
            "heading_path": [muc],
            "excerpts": trich,
        })
        return len(nguon)

    dia_chi = next((d for d in (noi.dong if noi else ()) if _NHAN_DIA_CHI.match(d)), None)
    gio = next((d for d in (noi.dong if noi else ()) if _NHAN_GIO.match(d)), None)
    so_the = them_nguon(noi.ten, noi.rel, thn.MUC_THE, [d for d in (dia_chi, gio) if d]) if (dia_chi or gio) else None
    if dia_chi:
        chu = _NHAN_DIA_CHI.sub("", dia_chi).strip()
        if len(chu) > DIA_CHI_DAI and " (" in chu:
            chu = chu.split(" (", 1)[0].rstrip(" ,;")
        doan.append({"nhan": "Địa chỉ", "kieu": "van", "chu": f"{chu} [{so_the}]", "gach": None})
    if gio:
        chu_gio = f"{_NHAN_GIO.sub('', gio).strip()} [{so_the}]"
        doan.append({"nhan": "Giờ mở cửa", "kieu": "van", "chu": chu_gio, "gach": None})
    else:
        doan.append({"nhan": "Giờ mở cửa", "kieu": "thieu", "chu": None, "gach": None})
    ve = _ve_chu(noi.ve) if noi and noi.ve else None
    if ve:
        trich_ve = [d for d in (bang_the.ve_dau, noi.ve) if d]
        so_ve = them_nguon(bang_the.ve_tieu_de, bang_the.ve_rel, thn.MUC_VE, trich_ve)
        doan.append({"nhan": "Giá vé", "kieu": "van", "chu": f"{ve[:1].upper()}{ve[1:]} [{so_ve}]", "gach": None})
    elif (bai_id or "").startswith(NHOM_CO_VE):
        doan.append({"nhan": "Giá vé", "kieu": "thieu", "chu": None, "gach": None})
    return doan, nguon


VE_CON_LAI_NGAN = 25   # sau khi gỡ vế nói giờ / giá, phần còn lại ngắn hơn chừng này ký tự ⇒ bỏ cả ý


def go_ve_gio_gia(chu: str) -> str | None:
    """Ý có vế nói giờ mở cửa / giá: gỡ đúng các vế đó, giữ phần còn lại khi còn đủ dài; không còn gì ⇒ None."""
    ve = re.split(r"[,;]\s+", chu)
    giu = [v for v in ve if not noi_gio_gia(v)]
    if len(giu) == len(ve):
        return chu
    con = re.sub(r"^(?:và|nhưng|còn|song)\s+", "", ", ".join(giu).strip(" .,;"), flags=re.IGNORECASE)
    if len(con) < VE_CON_LAI_NGAN or _PHU_THUOC.match(con) or _TIEN_KHONG_SO.search(con):
        return None
    return con[:1].upper() + con[1:] + ("" if con.endswith((".", "!", "?")) else ".")


def loc_y(
    y_model: list[dict],
    hop_le: set[int],
    tran: int,
    cam_gio_gia: bool = True,
    tran_ky_tu: int = TRAN_KY_TU,
    nguon_uu_tien: frozenset = frozenset(),
) -> tuple[list[str], dict]:
    """Các ý model trả (`{chu, nguon}`) ⇒ các dòng gạch `chữ [n][m]` đã qua luật + số đếm lý do bỏ."""
    # `chu`: (lý do, chữ) của từng ý bị bỏ — route ghi log để soát bỏ oan
    giu, bo = [], {"khong_nguon": 0, "qua_dai": 0, "gio_gia": 0, "qua_tran": 0, "chu": []}
    for y in y_model or ():
        chu = " ".join(_MA.sub("", _nfc(str(y.get("chu") or ""))).split())
        so = [n for n in dict.fromkeys(y.get("nguon") or ()) if isinstance(n, int) and n in hop_le]
        if not chu:
            continue
        con = go_ve_gio_gia(chu) if cam_gio_gia else chu
        if not so:
            ly_do = "khong_nguon"
        elif len(chu) > tran_ky_tu:
            ly_do = "qua_dai"
        elif con is None:
            ly_do = "gio_gia"
        elif len(giu) >= tran and not nguon_uu_tien & set(so):
            ly_do = "qua_tran"
        else:
            ly_do = None
        if ly_do is None and con != chu:  # gỡ một phần: ý vẫn được giữ, ghi lại chữ gốc để soát
            bo["chu"].append(("gio_gia_cat", chu))
            chu = con
        if ly_do:
            bo[ly_do] += 1
            bo["chu"].append((ly_do, chu))
        else:
            giu.append(chu + " " + "".join(f"[{n}]" for n in so))
    return giu, bo


def khoi_model(
    ten_khoi: str,
    y_model: list[dict],
    hop_le: set[int],
    cam_gio_gia: bool = True,
    nguon_uu_tien: frozenset = frozenset(),
) -> tuple[dict, dict]:
    """Một danh sách của model ⇒ MỘT đoạn: `gach` khi còn ý sau khi lọc, không thì `thieu`."""
    giu, bo = loc_y(y_model, hop_le, TRAN_Y[ten_khoi], cam_gio_gia, nguon_uu_tien=nguon_uu_tien)
    if giu:
        return {"nhan": NHAN[ten_khoi], "kieu": "gach", "chu": None, "gach": giu}, bo
    return {"nhan": NHAN[ten_khoi], "kieu": "thieu", "chu": None, "gach": None}, bo


def nguon_da_dung(doan: list[dict], nguon: list[dict]) -> list[dict]:
    """Chỉ giữ nguồn có số xuất hiện trong chữ của mục (số giữ nguyên)."""
    co = {
        int(n)
        for d in doan
        for chu in ([d["chu"]] if d.get("chu") else []) + list(d.get("gach") or ())
        for n in re.findall(r"\[(\d+)\]", chu)
    }
    return [s for s in nguon if s["id"] in co]


def tach_ma(doan: list[dict]) -> list[dict]:
    """Gỡ mã [n] khỏi chữ, đưa số nguồn thành `so` và `gach_so` (song song với `gach`)."""
    def tach(chu: str) -> tuple[str, list[int]]:
        return " ".join(_MA.sub("", chu).split()), [int(n) for n in dict.fromkeys(re.findall(r"\[(\d+)\]", chu))]

    ra = []
    for d in doan:
        chu, so = tach(d["chu"]) if d.get("chu") else (d.get("chu"), [])
        cap = [tach(g) for g in d.get("gach") or ()]
        ra.append({
            "nhan": d["nhan"],
            "kieu": d["kieu"],
            "chu": chu,
            "so": so,
            "gach": [c for c, _ in cap] if d.get("gach") is not None else None,
            "gach_so": [s for _, s in cap] if d.get("gach") is not None else None,
        })
    return ra


def muc_an_uong(an: list[dict], bang_the: "thn.Bang | None" = None) -> tuple[list[dict], list[dict]]:
    """Mục ăn uống của một ngày = đúng quán gợi ý của lịch (`quan_lich.an_uong`), không gọi model."""
    the = {n.rel: n for n in (bang_the.noi if bang_the else ())}
    doan, nguon = [], []
    for a in an:
        bua_nhan = NHAN_BUA.get(a["bua"], a["bua"])
        nhan = f"{bua_nhan} — gần {a['gan']}" if a.get("gan") else bua_nhan
        if a.get("ghi_chu"):
            doan.append({"nhan": nhan, "kieu": "gach", "chu": None, "gach": [a["ghi_chu"]]})
            continue
        gach = []
        for q in a.get("quan") or ():
            chu = q["ten"] + (f" ({q['loai']})" if q.get("loai") else "") + (f" — {q['nhan']}" if q.get("nhan") else "")
            if q.get("bai_id"):
                noi = the.get(q["bai_id"])
                dong_noi = noi.dong if noi else ()
                dia_chi = next((_NHAN_DIA_CHI.sub("", d).strip() for d in dong_noi if _NHAN_DIA_CHI.match(d)), None)
                gio = next((_NHAN_GIO.sub("", d).strip() for d in dong_noi if _NHAN_GIO.match(d)), None)
                if dia_chi and len(dia_chi) > DIA_CHI_DAI and " (" in dia_chi:
                    dia_chi = dia_chi.split(" (", 1)[0].rstrip(" ,;")
                chu += "".join(f" · {n_lbl}: {x.rstrip('.')}" for n_lbl, x in (("địa chỉ", dia_chi), ("giờ", gio)) if x)
                muc_ten = MUC_QUAN if not (dia_chi or gio) else thn.MUC_THE
                nguon.append({
                    "id": len(nguon) + 1,
                    "title": q["ten"],
                    "bai_id": q["bai_id"],
                    "heading_path": [muc_ten],
                    "excerpts": [d for d in dong_noi if _NHAN_DIA_CHI.match(d) or _NHAN_GIO.match(d)],
                })
                chu += f" [{len(nguon)}]"
            gach.append(chu)
        item = (
            {"nhan": nhan, "kieu": "gach", "chu": None, "gach": gach}
            if gach
            else {"nhan": nhan, "kieu": "thieu", "chu": None, "gach": None}
        )
        doan.append(item)
    return doan, nguon


def doan_chung(lich: dict, an_toan: str | None) -> list[dict]:
    """Các dòng do code của mục "Trước khi đi" (đứng SAU khối "Đi lại" của model)."""
    cau_an_toan = [an_toan] if an_toan else []
    cau_mua = [g["cau"] for g in lich.get("ghi_chu") or () if g.get("ma") == "mua_mua"]
    doan = [{"nhan": None, "kieu": "an_toan", "chu": c, "gach": None} for c in cau_an_toan + cau_mua]
    doan.append({"nhan": "Lưu ý chung", "kieu": "van", "chu": MAY_HAVE_CHANGED_NOTICE, "gach": None})
    return doan


# CẢNH BÁO AN TOÀN của bài phải đi theo sổ tay.
MAU_CANH_BAO = tuple(re.compile(m, re.IGNORECASE) for m in (
    r"cấm tắm|không (?:được |nên )?(?:tắm|bơi|ra bờ)|tránh leo|"
    r"tạm (?:dừng|ngừng) (?:bơi|tắm|đón khách|hoạt động|tham quan)",
    r"biển động|sóng (?:lớn|to)|dòng chảy xa bờ|nước xiết|chảy xiết|xoáy",
    r"lũ quét|sạt lở|lũ ống|ngập lụt|nước dâng",
    r"đuối nước|nguy hiểm|tai nạn|cảnh báo|áo phao",
    r"mùa mưa (?:bão|lũ)|mùa lũ|mưa bão|bão lũ|áp thấp nhiệt đới|[dg]i?ông (?:sét|lốc)",
    r"trơn trượt|trơn trợt|dốc đứng",
))
_MUC_AN_TOAN = re.compile(
    r"an toàn|cảnh báo|rủi ro|lưu ý|mùa mưa (?:bão|lũ)|mùa (?:bão|lũ)|dành cho du khách",
    re.IGNORECASE,
)
_LOI_DAN_CANH_BAO = re.compile(
    r"\bnên\b|\bkhông\b|\bcấm\b|tránh|hạn chế|tuyệt đối|\bphải\b|bắt buộc|cẩn thận|lưu ý|tạm (?:dừng|ngừng|ngưng)",
    re.IGNORECASE,
)
CAU_TRO_AN_TOAN = "Bài của điểm này có phần lưu ý an toàn ở mục «{muc}» — mở bài để đọc trước khi đi."
CAU_TRO_AN_TOAN_CHUNG = "Bài của điểm này có phần lưu ý an toàn — mở bài để đọc trước khi đi."


def _muc_cuoi(doan) -> str:
    return (doan.metadata.get("heading_path") or [""])[-1]


def doan_canh_bao(doan_bai: list):
    """Đoạn cảnh báo an toàn của MỘT bài (thêm vào bằng chứng): phải có câu cấm / tạm dừng, hoặc ≥ 2 nhóm dấu hiệu."""
    tot, diem_tot = None, 0
    for d in doan_bai:
        chu = f"{' '.join(d.metadata.get('heading_path') or ())} {d.text or ''}"
        so_nhom, khop_cam = sum(bool(m.search(chu)) for m in MAU_CANH_BAO), bool(MAU_CANH_BAO[0].search(chu))
        muc_dan = bool(_MUC_AN_TOAN.search(_muc_cuoi(d)))
        diem = so_nhom + 2 * muc_dan + bool(_LOI_DAN_CANH_BAO.search(d.text or ""))
        if (khop_cam or so_nhom >= 2 or (muc_dan and so_nhom)) and diem > diem_tot:
            tot, diem_tot = d, diem
    return tot


def muc_tro_an_toan(doan) -> str | None:
    """Dòng trỏ do code thêm (khi mục không có ý cảnh báo nào) được nói gì về đoạn cảnh báo `doan`."""
    muc = _muc_cuoi(doan)
    if _MUC_AN_TOAN.search(muc):
        return muc
    return "" if MAU_CANH_BAO[0].search(doan.text or "") else None


def cau_tro_an_toan(doan) -> str | None:
    """Câu trỏ của SỔ TAY cho đoạn cảnh báo `doan` (None ⇒ không thêm dòng trỏ)."""
    muc = muc_tro_an_toan(doan)
    return None if muc is None else CAU_TRO_AN_TOAN.format(muc=muc) if muc else CAU_TRO_AN_TOAN_CHUNG


def la_y_canh_bao(dong: str, nguon_canh_bao) -> bool:
    """Một ý đã qua lọc là ý CẢNH BÁO khi nó dẫn một đoạn cảnh báo VÀ chữ của nó là lời cảnh báo."""
    if nguon_canh_bao is not None and not {int(n) for n in re.findall(r"\[(\d+)\]", dong)} & set(nguon_canh_bao):
        return False  # `nguon_canh_bao=None`: chỉ xét chữ của ý, không xét nó dẫn đoạn nào
    khop = [bool(m.search(dong)) for m in MAU_CANH_BAO]
    return khop[0] or sum(khop) >= 2 or (any(khop) and bool(_LOI_DAN_CANH_BAO.search(dong)))


def _tu(chu: str) -> list[str]:
    return _TU.findall(_nfc(chu).casefold())


def xep_trong_bai(doan_bai: list, cum: str = CUM_TRONG_BAI, chi_khop: bool = False) -> list:
    """Các đoạn của MỘT bài xếp theo điểm từ khoá (BM25 tính riêng trong bài) với `cum`."""
    chu = [_tu(" ".join([" ".join(d.metadata.get("heading_path") or ()), d.text or ""])) for d in doan_bai]
    n, tb = len(doan_bai), (sum(len(t) for t in chu) / len(doan_bai)) if doan_bai else 1.0
    co = {}
    for t in chu:
        for w in set(t):
            co[w] = co.get(w, 0) + 1
    hoi = set(_tu(cum))

    def diem(t: list[str]) -> float:
        return sum(
            math.log(1 + (n - co[w] + 0.5) / (co[w] + 0.5))
            * t.count(w)
            * 2.2
            / (t.count(w) + 1.2 * (0.25 + 0.75 * len(t) / (tb or 1.0)))
            for w in hoi
            if w in co and w in t
        )

    ranked = sorted(((-round(diem(t), 6), i, d) for i, (t, d) in enumerate(zip(chu, doan_bai))), key=lambda x: x[:2])
    return [d for am_diem, _, d in ranked if not chi_khop or am_diem < 0]


def chon_bang_chung(
    ket_qua_tim: list,
    doan_bai: list,
    bai_id: str | None,
    k: int = SO_DOAN_BANG_CHUNG,
    ten_rieng: str | None = None,
) -> list:
    """Bằng chứng cho mục của một điểm, nhiều nhất `k` đoạn (thêm cảnh báo an toàn ngoài trần)."""
    if not bai_id or not doan_bai:
        return list(ket_qua_tim)[:k]
    if ten_rieng:
        # điểm KHÔNG có bài riêng: chỉ các đoạn của bài trỏ tới CÓ NHẮC tên điểm
        ten = " ".join(_tu(ten_rieng))
        return [d for d in xep_trong_bai(doan_bai, ten_rieng) if ten in " ".join(_tu(d.text or ""))][:SO_DOAN_TU_TIM]
    chon = [d for d in ket_qua_tim if d.metadata.get("source") == bai_id][:SO_DOAN_TU_TIM]
    buoc_xep = (
        (xep_trong_bai(doan_bai, CUM_LOI_DAN, chi_khop=True), SO_DOAN_LOI_DAN),
        (xep_trong_bai(doan_bai), k),
    )
    for xep, so in buoc_xep:
        da_co = {d.id for d in chon}
        chon += [d for d in xep if d.id not in da_co][:so]
    chon = chon[:k]
    canh_bao = doan_canh_bao(doan_bai)  # thêm NGOÀI trần `k`: không đẩy đoạn nào ra
    return chon if canh_bao is None or canh_bao.id in {d.id for d in chon} else [*chon, canh_bao]
