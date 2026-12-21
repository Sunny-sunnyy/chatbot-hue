"""Chuyển khung sang `lich` v2, văn bản nguồn 'Lịch bạn đang có', hậu kiểm câu model và stream câu."""
import datetime as dt
import json
import re
import unicodedata
from collections.abc import Sequence
from urllib.parse import quote

from llm import itinerary_dining as ql
from llm import itinerary_lodging as ltl
from llm.citations import CITATION_PATTERN
from llm.currency_parser import tim_so_tien
from llm.itinerary_v1 import BUOI, CAU_CO_THE_DOI, CAU_KHONG_XEP, MAP_BASE, TIEU_DE_GHI_CHU, chuan_ten
from llm.itinerary_v2.catalog import (
    BUOI_NGAY,
    CAU_GHI_CHU,
    CAU_TOI,
    DONG_TIEN_VE_CHUA_CO,
    GHI_CHU_TOI_NHE,
    NHAN_BUOI,
    NHAN_KIEU_DI,
    NHAN_LOAI,
    NHAN_MUC,
    PHUT,
    TEN_CHANG,
    BangV2,
    bai_cua_diem,
    co_suat_dien,
    diem_ban_ngay,
    doc_gio,
    in_gio,
    in_thoi_luong,
    moi_muc,
    phut_di,
    phut_noi,
    ten_cua,
)
from llm.itinerary_v2.validator import cau_ngay_day, cau_ngay_khu, ngay_vuot_nhip

# 5c.6: câu model không được chứa giờ / thời lượng / tiền / đường dẫn
_GIO = re.compile(r"(?<!\w)\d{1,2}\s*(?:[:hg]\s*\d{2}|h(?!\w)|giờ|tiếng|phút)", re.IGNORECASE)
_THOI_LUONG = re.compile(r"(?<!\w)(?:\d+|một|hai|ba|nửa)\s*(?:giờ|tiếng|phút|ngày)(?!\w)", re.IGNORECASE)
_LINK = re.compile(r"https?://|www\.|\.(?:vn|com|net|org)(?!\w)", re.IGNORECASE)
_NOI_VE_TAI_LIEU = re.compile(
    r"(?:theo|trong) tài liệu|tài liệu (?:không|chưa|chỉ|được cung cấp)|đoạn trích"
    r"|nguồn (?:này |trên )?(?:không|chưa)"
    r"|không (?:cung cấp|đề cập|nhắc(?: đến| tới)?|có thông tin|nêu)"
    r"|nội dung (?:chỉ|không)|chỉ (?:mô tả|nói về)|thông tin (?:về .{0,40} )?(?:không|chưa) có",
    re.IGNORECASE,
)
_MO_DAU_CAU = re.compile(r"(?:^|[.!?…])\s*$")


def _han_che_khung(khung: dict) -> bool:
    ts = khung["tham_so"]
    return ts["tre_em"] >= 1 or bool(ts["lon_tuoi"])


def gio_toi_nhe(gio_toi: str | None) -> str | None:
    """Công tắc `toi_nhe`: giờ ghé buổi tối cho đoàn có trẻ nhỏ / người lớn tuổi (75 phút)."""
    if not gio_toi:
        return gio_toi
    m = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*[–-]\s*\d{1,2}:\d{2}\s*", gio_toi)
    if m:
        dau = int(m[1]) * 60 + int(m[2])
        return in_gio(dau, dau + PHUT["ngan"])
    m = re.match(r"(suất \d{1,2}:\d{2})(?:\s*/\s*\d{1,2}:\d{2})+(.*)", gio_toi)
    return f"{m[1]}{m[2]}" if m else gio_toi


def dong_minh_hieu_v2(ts: dict, ngay_di: str | None) -> str:
    """Dòng đầu lịch, dựng từ tham số thật."""
    phan = [f"{ts['so_ngay']} ngày"]
    if ts.get("nguoi_lon"):
        phan.append(f"{ts['nguoi_lon']} người lớn")
    if ts.get("tre_em"):
        phan.append(f"{ts['tre_em']} trẻ em")
    if ts.get("lon_tuoi"):
        phan.append("có người lớn tuổi")
    phan.append(f"đi {NHAN_KIEU_DI[ts['kieu_di']]}")
    if ts.get("so_thich"):
        phan.append("thích " + ", ".join(NHAN_LOAI[s] for s in ts["so_thich"]))
    if ngay_di:
        phan.append("đi từ " + "/".join(reversed(ngay_di.split("-"))))
    return "Mình hiểu: " + " · ".join(phan) + " — sai thì bấm **Sửa**."


def _gio_toi_hien(d: dict, han_che: bool) -> str | None:
    """Giờ buổi tối đồng nhất giữa thẻ lịch và nguồn lịch đang có."""
    return gio_toi_nhe(d.get("gio_toi")) if han_che else d.get("gio_toi")


def _build_day_items(
    bang: BangV2,
    khung: dict,
    ng: dict,
    ngay_that: str | None,
    nguon: dict[str, int],
    toa_do: dict | None,
    anh: dict | None,
) -> list[dict]:
    muc = []
    han_che = _han_che_khung(khung)
    for b in BUOI:
        for k, id_ in enumerate(ng["buoi"][b], start=1):
            d = bang.theo_id[id_]
            toi = b == "toi"
            lap_lai = toi and id_ in [
                x for ng0 in khung["ngay"] if ng0["ngay"] < ng["ngay"] for x in ng0["buoi"]["toi"]
            ]
            gio = _gio_toi_hien(d, han_che) if toi else khung.get("gio", {}).get(id_)
            ghi_chu = (
                "; ".join(x for x in (d.get("ghi_chu_toi"), GHI_CHU_TOI_NHE if han_che else None) if x) or None
                if toi
                else None
            )
            nhan = (
                (["ngoai_so_thich"] if id_ in khung["ngoai_so_thich"] else [])
                + (["co_the_di_lai"] if lap_lai else [])
                + (["kiem_lich_dien"] if toi and ngay_that is None and co_suat_dien(d) else [])
            )
            muc.append({
                "id_muc": f"n{ng['ngay']}-{b}-{k}",
                "buoi": b,
                "loai": "hoat_dong_toi" if toi else "tham_quan",
                "id_diem": id_,
                "ten": d["ten"],
                "gio": gio,
                "ghi_chu": ghi_chu,
                "nguon": nguon.get(id_),
                "anh": dict(anh[id_]) if anh and id_ in anh else None,
                "toa_do": list(toa_do[id_]) if toa_do and id_ in toa_do else None,
                "nhan": nhan,
                "map_url": MAP_BASE + quote(f"{d['ten']}, Huế"),
                "loai_diem": list(d["loai"]),
                "bai_id": bai_cua_diem(bang, id_),
            })
    if ng["ngay"] in khung.get("toi_nghi", {}):
        muc.append({
            "id_muc": f"n{ng['ngay']}-toi-1",
            "buoi": "toi",
            "loai": "nghi",
            "id_diem": None,
            "ten": CAU_TOI[khung["toi_nghi"][ng["ngay"]]],
            "gio": None,
            "nguon": None,
            "anh": None,
            "toa_do": None,
            "nhan": [],
        })
    khu = ng["ngay"] in (khung.get("khu_them") or ())
    for a, c in zip(muc, muc[1:]):
        if a["buoi"] != "toi" != c["buoi"] and a["id_diem"] and c["id_diem"]:
            da, dc = bang.theo_id[a["id_diem"]], bang.theo_id[c["id_diem"]]
            phut = phut_di(da, dc) if a["buoi"] == c["buoi"] else None
            if phut is None and khu and phut_di(da, dc) is None:
                phut = phut_noi(da, dc, True)
            if phut is not None:
                c["phut_di"] = phut
    return muc


def _build_notes(bang: BangV2, khung: dict, them_ghi_chu: list[dict], ts: dict) -> list[dict]:
    ghi_chu = [{"ma": "mua_mua", "cau": bang.nhac_mua_chung["cau"]}] if khung.get("mua_mua") else []
    du_thien_nhien = all(
        any("thien_nhien" in bang.theo_id[j]["loai"] for b in BUOI_NGAY for j in ng["buoi"][b])
        for ng in khung["ngay"]
    )
    for m in khung["gia_dinh"]:
        if m == "han_che_doi_kieu":
            cau = CAU_GHI_CHU[m].format(kieu=NHAN_KIEU_DI[ts["kieu_di"]])
        elif m == "so_thich" and not du_thien_nhien:
            cau = CAU_GHI_CHU["so_thich_khong_du"]
        else:
            cau = CAU_GHI_CHU[m]
        ghi_chu.append({"ma": m, "cau": cau})
    for ng in khung["ngay"]:
        ma = khung.get("toi_nghi", {}).get(ng["ngay"])
        if ma in ("da_bo", "het_nhe") or (ma == "xa" and "han_che_toi" in khung["gia_dinh"]):
            ghi_chu.append({"ma": f"toi_{ma}", "cau": CAU_TOI[ma], "ngay": ng["ngay"]})
    trong = {tuple(x) for x in khung.get("buoi_trong") or ()}
    ca_ngay = sorted(d for d in {d for d, _ in trong} if all((d, b) in trong for b in BUOI_NGAY))
    ghi_chu += [
        {"ma": "ngay_trong", "cau": f"Ban ngày của ngày {d} để trống — bạn đã bỏ các điểm của ngày này.", "ngay": d}
        for d in ca_ngay
    ]
    ghi_chu += [
        {
            "ma": "buoi_trong",
            "cau": f"Buổi {NHAN_BUOI[b].lower()} ngày {d} để trống — bạn đã bỏ điểm của buổi này.",
            "ngay": d,
        }
        for d, b in khung.get("buoi_trong") or ()
        if d not in ca_ngay
    ]
    if ts["tre_em"] or ts["lon_tuoi"]:
        ghi_chu += [
            {"ma": "bac_thang", "cau": CAU_GHI_CHU["bac_thang"].format(diem=bang.theo_id[j]["ten"])}
            for j in dict.fromkeys(diem_ban_ngay(khung))
            if bang.theo_id[j]["bac_thang"] == "nhieu"
        ]
    ghi_chu += [
        {"ma": "tam_dung_mua", "cau": CAU_GHI_CHU["tam_dung_mua"].format(diem=bang.theo_id[j]["ten"])}
        for j in khung.get("tam_dung_mua", [])
    ]
    ghi_chu += [
        {"ma": "day_them", "cau": cau_ngay_day(khung, d, bang)}
        for d in khung.get("day_them") or ()
        if ngay_vuot_nhip(
            bang,
            khung["tham_so"],
            next(x for x in khung["ngay"] if x["ngay"] == d),
            d in (khung.get("khu_them") or ()),
        )
    ]
    ghi_chu += [{"ma": "khu_them", "cau": cau_ngay_khu(bang, khung, d)} for d in khung.get("khu_them") or ()]
    ghi_chu += [{"ma": "du_bao", **c} for c in them_ghi_chu]
    ghi_chu += [
        {
            "ma": "thay_bac_thang",
            "cau": CAU_GHI_CHU["thay_bac_thang"].format(
                diem=bang.theo_id[x["diem"]]["ten"],
                thay=bang.theo_id[x["thay"]]["ten"],
            ),
        }
        for x in khung["thay_bac_thang"]
    ]
    ghi_chu += [
        {"ma": "thieu_uu_tien", "cau": CAU_GHI_CHU["thieu_uu_tien"].format(so_thich=NHAN_LOAI[s])}
        for s in khung["thieu_uu_tien"]
    ]
    loai_tru_ids = [i for i in (ts.get("loai_tru") or ()) if i in bang.theo_id]
    if loai_tru_ids:
        ten_loai = ", ".join(bang.theo_id[i]["ten"] for i in loai_tru_ids)
        ghi_chu.append({"ma": "loai_tru", "cau": f"Đã loại trừ theo yêu cầu: {ten_loai}."})
    if khung.get("loai_tru_thieu"):
        ngay_thieu = ", ".join(str(d) for d in khung["loai_tru_thieu"])
        ghi_chu.append({
            "ma": "loai_tru_thieu",
            "cau": (
                f"Danh sách loại trừ làm thiếu điểm hợp lệ cho ngày {ngay_thieu} — "
                "bạn có thể bớt điểm loại trừ hoặc giảm số ngày."
            ),
        })
    ghi_chu += [
        {"ma": k["ma_luat"], "cau": CAU_KHONG_XEP[k["ma_luat"]].format(diem=k["diem"])}
        for k in khung["khong_xep"]
    ]
    if khung.get("gio"):
        ghi_chu.append({
            "ma": "gio_goi_y",
            "cau": "Giờ trong lịch là giờ gợi ý theo thời lượng tham quan thường gặp. " + CAU_CO_THE_DOI,
        })
    return ghi_chu


def dung_lich(
    bang: BangV2,
    khung: dict,
    nguon: dict[str, int],
    ngay_di: str | None = None,
    them_ghi_chu: list[dict] = (),
    toa_do: dict | None = None,
    anh: dict | None = None,
) -> dict:
    """Khung đã có nguồn ⇒ `lich` phiên bản 2 (spec 5c.5)."""
    ngay = []
    for ng in khung["ngay"]:
        ngay_that = (khung.get("ngay_thang") or [None] * len(khung["ngay"]))[ng["ngay"] - 1]
        muc = _build_day_items(bang, khung, ng, ngay_that, nguon, toa_do, anh)
        chang = list(
            dict.fromkeys(
                TEN_CHANG.get(c, bang.cum[c].split(" (")[0])
                for c in (bang.theo_id[m["id_diem"]]["cum"] for m in muc if m["id_diem"] and m["buoi"] != "toi")
            )
        )
        ngay.append({
            "ngay": ng["ngay"],
            "ngay_thang": ngay_that,
            "chang": chang,
            "thu": None if ngay_that is None else dt.date.fromisoformat(ngay_that).weekday(),
            "muc": muc,
        })
    ts = khung["tham_so"]
    ghi_chu = _build_notes(bang, khung, them_ghi_chu, ts)
    if ts["tre_em"] >= 1 or ts["lon_tuoi"]:
        ts = {**ts, "kieu_di": "nhe_nhang"}
    ts = {k: v for k, v in ts.items() if k != "kieu_chua_chon"}
    return {
        "phien_ban": 2,
        "tham_so": {**ts, "ngay_di": ngay_di},
        "minh_hieu": dong_minh_hieu_v2(ts, ngay_di),
        "ngay": ngay,
        "o_dau": None,
        "ghi_chu": ghi_chu,
    }


def dong_lich_dang_co(bang: BangV2, luu: dict, sua_gan_nhat: Sequence[str] = ()) -> list[str]:
    """Trạng thái lịch đã lưu ⇒ các dòng của nguồn 'Lịch bạn đang có'."""
    khung = luu["khung"]
    gio_k = khung.get("gio", {})
    han_che = _han_che_khung(khung)
    an_theo_ngay: dict[int, list[dict]] = {}
    for a in luu.get("an") or ():
        if isinstance(a, dict) and isinstance(a.get("ngay"), int):
            an_theo_ngay.setdefault(a["ngay"], []).append(a)
    tham_so = (
        dong_minh_hieu_v2(luu["tham_so"], luu.get("ngay_di"))
        .removeprefix("Mình hiểu: ")
        .removesuffix(" — sai thì bấm **Sửa**.")
    )
    dong = [f"Tham số của lịch: {tham_so}."]
    khoang, tong, n_ngay_diem, n_toi = {}, {}, 0, 0
    for ng in khung["ngay"]:
        n = ng["ngay"]
        ban_ngay = [(b, j) for b in BUOI_NGAY for j in ng["buoi"][b] if j in bang.theo_id]
        toi = [j for j in ng["buoi"].get("toi") or [] if j in bang.theo_id]
        muc = [
            f"{NHAN_BUOI[b]} ({gio_k[j]}) {bang.theo_id[j]['ten']}"
            if j in gio_k
            else f"{NHAN_BUOI[b]} {bang.theo_id[j]['ten']}"
            for b, j in ban_ngay
        ]
        muc += [
            f"Tối ({gio_t}) {bang.theo_id[j]['ten']}"
            if (gio_t := _gio_toi_hien(bang.theo_id[j], han_che))
            else f"Tối {bang.theo_id[j]['ten']}"
            for j in toi
        ]
        dong.append(f"Ngày {n}: " + ("; ".join(muc) if muc else "chưa xếp điểm nào") + ".")
        n_ngay_diem += len(ban_ngay)
        n_toi += len(toi)
        so = [f"{len(ban_ngay)} điểm tham quan ban ngày"]
        gio = [doc_gio(gio_k.get(j)) for _, j in ban_ngay]
        if gio and all(gio):
            dau, cuoi = min(g[0] for g in gio), max(g[1] for g in gio)
            khoang[n], tong[n] = cuoi - dau, sum(g[1] - g[0] for g in gio)
            so += [
                f"bắt đầu {dau // 60}:{dau % 60:02d}",
                f"kết thúc mục ban ngày cuối {cuoi // 60}:{cuoi % 60:02d}",
                f"từ đầu tới cuối phần ban ngày {in_thoi_luong(khoang[n])}",
                f"tổng thời lượng tham quan ban ngày {in_thoi_luong(tong[n])} (chưa gồm đi lại, ăn nghỉ)",
            ]
        toi_txt = (
            ", ".join(
                f"{bang.theo_id[j]['ten']}"
                + (f" {gio_t}" if (gio_t := _gio_toi_hien(bang.theo_id[j], han_che)) else "")
                for j in toi
            )
            if toi
            else "không xếp hoạt động"
        )
        so.append(f"buổi tối: {toi_txt}")
        dong.append(f"Ngày {n} — số do hệ thống tính: " + "; ".join(so) + ".")
        if an_ngay := an_theo_ngay.get(n):
            dong.append(f"Ngày {n} — ăn uống gợi ý: " + "; ".join(ql.tom_tat_bua(a) for a in an_ngay) + ".")
    ca = [f"{n_ngay_diem} điểm tham quan ban ngày", f"{n_toi} hoạt động buổi tối"]
    if khoang and len(khoang) == len(khung["ngay"]):
        dai = max(khoang.values())
        ca += [
            f"tổng thời lượng tham quan ban ngày {in_thoi_luong(sum(tong.values()))} (chưa gồm đi lại, ăn nghỉ)",
            "ngày dài nhất (từ đầu tới cuối phần ban ngày): "
            + ", ".join(f"Ngày {n}" for n in khoang if khoang[n] == dai)
            + f" ({in_thoi_luong(dai)})",
        ]
    dong.append("Cả lịch — số do hệ thống tính: " + "; ".join(ca) + ".")
    dong_sua = [c for s in sua_gan_nhat[:5] if s and (c := " ".join(s.split()).rstrip("."))]
    if dong_sua:
        dong.append("Lần sửa lịch gần nhất đã áp dụng: " + "; ".join(dong_sua) + ".")
    dong.append(DONG_TIEN_VE_CHUA_CO)
    return dong


def tin_nhan_model(lich: dict, tai_lieu: str) -> str:
    """Tin nhắn user của lần gọi viết câu (5c.6)."""
    dong = ["Danh sách mục:"]
    dong += [f"- {m['id_muc']}: {m['ten']} (tài liệu [{m['nguon']}])" for m in moi_muc(lich)]
    return "\n".join(dong) + "\n\nTài liệu:\n" + tai_lieu.strip()


def kiem_cau(bang: BangV2, muc: dict, cau: str) -> str | None:
    """Kiểm cuối MỘT câu (5c.6) ⇒ mã lỗi hoặc None."""
    cau = cau.strip()
    if not any(ch.isalnum() for ch in CITATION_PATTERN.sub("", cau)):
        return "rong"
    if _NOI_VE_TAI_LIEU.search(unicodedata.normalize("NFC", cau)):
        return "noi_ve_tai_lieu"
    ma = [int(x) for x in CITATION_PATTERN.findall(cau)]
    if not ma:
        return "khong_ma"
    if any(x != muc["nguon"] for x in ma):
        return "ma_ngoai_nguon"
    if _GIO.search(cau) or _THOI_LUONG.search(cau):
        return "gio"
    if tim_so_tien(cau):
        return "tien"
    if _LINK.search(cau):
        return "link"
    chu = chuan_ten(cau)
    cua_minh = [chuan_ten(t) for t in ten_cua(bang.theo_id[muc["id_diem"]])]
    dau_minh = min(
        (m.start() for k in cua_minh for m in re.finditer(rf"(?<!\w){re.escape(k)}(?!\w)", chu)),
        default=None,
    )
    for d in bang.diem:
        if d["id"] == muc["id_diem"]:
            continue
        for t in ten_cua(d):
            k = chuan_ten(t)
            if any(k in m for m in cua_minh):
                continue
            for m in re.finditer(rf"(?<!\w){re.escape(k)}(?!\w)", chu):
                if dau_minh is None or m.start() < dau_minh or _MO_DAU_CAU.search(chu[: m.start()]):
                    return "ten_khac"
    return None


def cau_du_phong(bang: BangV2, muc: dict) -> str:
    """Câu do code khi câu model thiếu / lỗi."""
    loai = ", ".join(NHAN_LOAI[x] for x in bang.theo_id[muc["id_diem"]]["loai"])
    return f"{muc['ten']} — điểm {loai} [{muc['nguon']}]."


def chon_cau(bang: BangV2, lich: dict, tu_model: list[dict]) -> tuple[dict[str, str], dict[str, str]]:
    """Mảng `{id_muc, cau}` của model ⇒ (câu cuối theo id_muc, mã lỗi theo id_muc)."""
    muc = {m["id_muc"]: m for m in moi_muc(lich)}
    dau: dict[str, str] = {}
    for x in tu_model:
        if x.get("id_muc") in muc and x["id_muc"] not in dau:
            dau[x["id_muc"]] = x.get("cau") or ""
    cau, loi = {}, {}
    for id_muc, m in muc.items():
        ma = "thieu" if id_muc not in dau else kiem_cau(bang, m, dau[id_muc])
        cau[id_muc] = cau_du_phong(bang, m) if ma else dau[id_muc].strip()
        if ma:
            loi[id_muc] = ma
    return cau, loi


def ghep_chu(lich: dict, cau: dict[str, str]) -> str:
    """Trường `answer` chữ thuần — code ghép từ khung + câu."""
    dong = [lich["minh_hieu"]]
    for ng in lich["ngay"]:
        dong += ["", f"**Ngày {ng['ngay']}**"]
        for m in ng["muc"]:
            if m["loai"] == "nghi":
                continue
            gio = f" ({m['gio']})" if m["gio"] else ""
            them = "".join(f" ({NHAN_MUC[x]})" for x in m.get("nhan", ()) if x in NHAN_MUC)
            ghi = f" ({m['ghi_chu']})" if m.get("ghi_chu") else ""
            dong.append(f"- {NHAN_BUOI[m['buoi']]}{gio}: {m['ten']}{them}{ghi} — {cau[m['id_muc']]}")
    if lich["ghi_chu"]:
        dong += ["", TIEU_DE_GHI_CHU, *(f"- {g['cau']}" for g in lich["ghi_chu"])]
    if lich.get("o_dau"):
        dong += ltl.dong_chu(lich["o_dau"])
    if lich.get("an"):
        dong += ql.dong_chu(lich["an"])
    return "\n".join(dong)


class CauStream:
    """Bóc các phần tử `{id_muc, cau}` ĐÃ ĐÓNG từ luồng JSON `{"cau": [...]}` đang stream."""

    def __init__(self) -> None:
        self.raw = ""
        self.pos = None
        self.ra = 0

    def feed(self, delta: str) -> list[dict]:
        self.raw += delta
        if self.pos is None:
            m = re.match(r'\s*\{\s*"cau"\s*:\s*\[', self.raw)
            if m is None:
                return []
            self.pos = m.end()
        out = []
        dec = json.JSONDecoder()
        while True:
            m = re.match(r"\s*,?\s*", self.raw[self.pos :])
            start = self.pos + m.end()
            if start >= len(self.raw) or self.raw[start] != "{":
                return out
            try:
                obj, end = dec.raw_decode(self.raw, start)
            except json.JSONDecodeError:
                return out
            self.pos = end
            if isinstance(obj, dict):
                out.append(obj)
