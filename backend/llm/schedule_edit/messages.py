"""Vietnamese user-facing message formatters and model prompt context builders."""

import datetime as dt
import itertools

from llm import itinerary_v2 as v2
from llm.schedule_edit import buttons as btn
from llm.schedule_edit import models as m
from llm.schedule_edit.parser import khop_ten


def cau_toi_xep_lai(bang: v2.BangV2, xep_toi: list[dict]) -> str:
    """Format full evening schedule summary when evening slots shifted."""
    parts = [
        f"ngày {x['ngay']} " + (" và ".join(
            m.ten_cua_diem(bang, j) + (" (mới thêm)" if j in x["moi_them"] else "") for j in x["diem"]
        ) or "không có hoạt động tối")
        for x in xep_toi
    ]
    return " Buổi tối xếp lại: " + ", ".join(parts) + "."


def cau_khu(d: dict, van: bool = False) -> str:
    """Format cross-zone travel note (`van=True` when day already crossed zones)."""
    chang = "; ".join(f"từ {a} sang {b} là hai khu không liền nhau, đi mất khoảng {v} phút" for a, b, v in d["chang"])
    tail = f": {chang}." if chang else " trong một ngày (lịch tự xếp chỉ đi nhiều nhất hai khu)."
    return f" Ngày {d['ngay']} {'vẫn' if van else 'nay'} đi qua {d['so_khu']} khu" + tail


def cau_day(d: dict) -> str:
    """Format dense-day pacing note."""
    nh = f"nhịp {v2.NHAN_KIEU_DI[d['kieu_di']]} {'của lịch' if d.get('chua_chon') else 'bạn chọn'}"
    muc = v2.MUC_HAN_CHE if d.get("han_che") else nh
    buoi_txt = "; ".join(f"buổi {m.NHAN_BUOI[b]} {x['so']} điểm, {x['tu']} – {x['den']}" for b, x in d["buoi"].items())
    sat_txt = v2.cau_sat_toi(d["sat_toi"]) if d.get("sat_toi") else ""
    return f" Ngày {d['ngay']} nay {'dày hơn' if d.get('han_che') else 'có buổi dày hơn'} {muc}: {buoi_txt}.{sat_txt}"


def gia_cach(k: dict, g: dict) -> str:
    """Format pacing/zone trade-off note for a candidate add slot."""
    nhip = "nhịp của lịch" if k.get("chua_chon") else "nhịp bạn chọn"
    if g.get("khu"):
        return f" (ngày đó sẽ có buổi dày hơn {nhip} và phải đi sang một khu không liền kề)"
    if g.get("day") and k.get("han_che"):
        return f" (ngày đó sẽ dày hơn {v2.MUC_HAN_CHE})"
    return f" (ngày đó sẽ có buổi dày hơn {nhip})" if g.get("day") else ""


def _format_cho(g: dict) -> str:
    return f"buổi {m.NHAN_BUOI[g['buoi']]} ngày {g['ngay']}"


def _noi_va_vuong(k: dict) -> tuple[str | None, str]:
    ngay, buoi = k["dich"]
    noi = (f"buổi {m.NHAN_BUOI[buoi]} ngày {ngay}" if ngay is not None and buoi is not None
           else f"ngày {ngay}" if ngay is not None else f"buổi {m.NHAN_BUOI[buoi]}" if buoi is not None else None)
    cv = k.get("ly_do_cho") or []
    vuong = m.CAU_LY_DO[cv[0]] if len(cv) == 1 else ", ".join(f"có buổi thì {m.CAU_LY_DO[r]}" for r in cv)
    return noi, vuong


def cau_them(bang: v2.BangV2, k: dict) -> str:
    """Format unapplied add/replace message when `sua_lich_them_khong_the` is active."""
    x, (ngay, buoi) = k["diem"], k["dich"]
    noi, vuong = _noi_va_vuong(k)
    moi = "ly_do_cho" in k

    def cach(g: dict, kem_cho: bool) -> str:
        gia = gia_cach(k, g)
        if not moi:
            return btn.cau_cach(bang, x, g, kem_cho or bool(g.get("day"))) + gia
        cho_suffix = f" ({_format_cho(g)})" if kem_cho and g["thay"] is not None else ""
        return f"“{btn.cau_cach(bang, x, g, False)}”{cho_suffix}{gia}"

    if k["ma_luat"] == "them_can_thay":
        ro = ngay is not None and buoi is not None
        vi = f"thêm vào đó thì {m.CAU_LY_DO[k['ly_do']]}" if k["ly_do"] else "không xếp thêm được một điểm nữa"
        o = (f"{noi} đang có {' và '.join(k['dang_co'])}; {vi}" if ro and k["dang_co"]
             else f"đặt vào {noi} thì vướng: {vuong}" if vuong and noi
             else f"đặt vào buổi nào cũng vướng: {vuong}" if vuong
             else f"{noi or 'lịch'} đang kín, không xếp thêm được một điểm nữa")
        choices = " hoặc ".join(cach(g, not ro) for g in k["cach"])
        return f"Chưa làm: thêm {x} — {o}. Muốn đổi, bạn {m.NHAC_NUT if moi else 'nhắn đủ câu'}: {choices}."

    mac_dinh = ("vì đặt vào đó lịch sẽ phạm luật xếp (giờ mở cửa / cụm xa / quá dày)"
                if noi or k["ma_luat"] == "thay_bi_chan"
                else "vì đặt vào buổi nào lịch cũng phạm luật xếp (giờ mở cửa / cụm xa / quá dày)")
    vi = (f"vì {m.CAU_LY_DO[k['ly_do']]}" if k["ly_do"] else f"vì {vuong}" if vuong and noi
          else f"vì đặt vào buổi nào cũng vướng: {vuong}" if vuong else mac_dinh)
    dau = (f"Chưa làm: thay {k['cu']} bằng {x} — {vi}." if k["ma_luat"] == "thay_bi_chan"
           else f"Chưa làm: thêm {x}" + (f" vào {noi}" if noi else "") + f" — {vi}.")
    if k["ma_luat"] == "thay_bi_chan" and (k.get("van_thay") or k.get("bo_bot") or k["cach"]):
        return f"{dau} Bạn chọn một phương án bên dưới hoặc nhắn tiếp nhé."
    if not k["cach"]:
        if k.get("khoa_ngay"):
            return f"{dau} Các ngày còn lại (ngoài ngày bạn giữ nguyên) hiện không còn chỗ nào xếp được {x}."
        return f"{dau} Lịch này hiện không còn chỗ nào xếp được {x}."
    choices = " hoặc ".join(cach(g, True) for g in k["cach"])
    return f"{dau} Làm được, bạn {m.NHAC_NUT if moi else 'nhắn đủ câu'}: {choices}."


def _format_them_hoi_blocked(bang: v2.BangV2, k: dict, x: str, ngay: int | None, buoi: str | None) -> str:
    noi, vuong = _noi_va_vuong(k)
    if k["ma_luat"] == "them_can_thay" and noi and ngay is not None and buoi is not None and k.get("dang_co"):
        vi_sub = f"thêm vào đó thì {m.CAU_LY_DO[k['ly_do']]}" if k["ly_do"] else "không xếp thêm được một điểm nữa"
        vi = f"{noi} đang có {' và '.join(k['dang_co'])}; {vi_sub}"
    else:
        vi = (m.CAU_LY_DO[k["ly_do"]] if k.get("ly_do")
              else f"đặt vào {noi} thì vướng: {vuong}" if vuong and noi
              else f"đặt vào buổi nào cũng vướng: {vuong}" if vuong
              else f"{noi or 'lịch'} đang kín, không xếp thêm được một điểm nữa")
    dau = f"Mình chưa thêm {x}" + (f" vào {noi}" if noi else "") + f" — {vi}."
    if not (cach := k.get("cach") or []):
        return f"{dau} Lịch này hiện không còn chỗ nào xếp được {x}. Lịch chưa đổi gì."
    thay = [
        f"thay {m.ten_cua_diem(bang, g['thay'])} ({_format_cho(g)}) bằng {x}"
        for g in cach if g["thay"] is not None
    ]
    thang = [
        f"thêm vào {_format_cho(g)} nếu {x} đi trước {g['truoc']} — "
        f"khi đó {g['truoc']} lùi sang {g['den']}{gia_cach(k, g)}"
        if g.get("chen") else f"thêm vào {_format_cho(g)}{gia_cach(k, g)}"
        for g in cach if g["thay"] is None
    ]
    thay_prefix = "Hoặc thay" if thang else f"Muốn có {x} thì phải thay"
    loi = (f" {x} đặt được ở chỗ khác: {' hoặc '.join(thang)}." if thang else "") + (
        f" {thay_prefix} một điểm đang có: {' hoặc '.join(thay)}." if thay else "")
    return f"{dau}{loi} Bấm một nút dưới đây hoặc nhắn đủ câu bạn chọn. Lịch chưa đổi gì."


def cau_them_hoi(bang: v2.BangV2, k: dict) -> str:
    """Format clarify-first question or slot-suggestion message (`sua_lich_hoi_truoc`)."""
    x = k["diem"]
    if k["ma_luat"] == "ten_mo_ho":
        ten = [m.ten_cua_diem(bang, j) for j in k["ung_vien"]]
        ke = (ten[0] if len(ten) == 1 else ", ".join(ten[:-1]) + " hoặc " + ten[-1]) + (
            f" (và {k['con']} điểm khác)" if k["con"] else "")
        da_co = f" ({', '.join(k['da_co'])} cũng khớp “{x}” nhưng đã có trong lịch.)" if k.get("da_co") else ""
        if len(ten) > 1 or k["con"]:
            return (f"“{x}” có thể là {ke} — bạn muốn nói điểm nào?{da_co} "
                    "Bấm một nút dưới đây, hoặc nhắn lại kèm tên đầy đủ. Lịch chưa đổi gì.")
        return (f"Bạn muốn nói {ke} phải không?{da_co} "
                "Bấm nút dưới đây để làm, hoặc nhắn lại kèm tên đầy đủ. Lịch chưa đổi gì.")
    ngay, buoi = k["dich"]
    if k["ma_luat"] == "doi_cho_hoi":
        return (f"Buổi {m.NHAN_BUOI[buoi]} ngày {ngay} đang là {k['kia']} — dời {x} sang đó thì {k['kia']} chuyển sang "
                f"buổi {m.NHAN_BUOI[k['cho_cu'][1]]} ngày {k['cho_cu'][0]}. Bạn có muốn vậy không? "
                "Bấm nút dưới đây để đồng ý, hoặc nhắn một buổi khác. Lịch chưa đổi gì.")
    if k["ma_luat"] == "them_chen_hoi":
        lui = " và ".join(f"{d['diem']} lùi từ {d['tu']} sang {d['den']}" for d in k["lui"])
        return (f"Buổi {m.NHAN_BUOI[buoi]} ngày {ngay} chỉ còn xếp được {x} nếu {x} đi TRƯỚC {k['truoc']} — "
                f"khi đó {lui}{gia_cach(k, k)}. Bạn có muốn vậy không? "
                "Bấm nút dưới đây để đồng ý, hoặc nhắn một ngày / buổi khác. Lịch chưa đổi gì.")
    if k["ma_luat"] == "them_hoi":
        hoi = (f"Bạn muốn thêm {x} vào ngày nào, buổi nào?" if ngay is None and buoi is None
               else f"Bạn muốn thêm {x} vào buổi nào của ngày {ngay}?" if buoi is None
               else f"Bạn muốn thêm {x} vào buổi {m.NHAN_BUOI[buoi]} của ngày nào?")
        ds = [
            ", ".join(_format_cho(g) for g in gs) + gia
            for gia, gs in itertools.groupby(k["cho"], key=lambda g: gia_cach(k, g))
        ]
        con = f"; và {k['con']} chỗ khác" if k["con"] else ""
        goi_y = f" Mình gợi ý {_format_cho(k['cho'][0])}." if k["goi_y"] and len(k["cho"]) + k["con"] > 1 else ""
        mot_buoi = (f" {x} chỉ xếp được vào buổi {m.NHAN_BUOI[k['buoi_di'][0]]}."
                    if buoi is None and len(k["buoi_di"]) == 1 else "")
        return (f"{hoi} {x} đặt được vào: {'; '.join(ds)}{con}.{goi_y}{mot_buoi} Bấm một nút dưới đây hoặc nhắn ngày "
                f"và buổi bạn muốn; muốn mình tự chọn chỗ thì nhắn “{m.CAU_TU_XEP}”. Lịch chưa đổi gì.")
    if btn.la_khu_xa(k):
        return (
            f"{x} ở xa trung tâm: điểm như vậy chỉ xếp được thành một ngày riêng, từ ngày thứ hai của lịch ba ngày "
            f"trở lên, nên mình chưa thêm vào lịch này được. Muốn đi {x}, bạn mở biểu mẫu Lên kế hoạch (nút dưới "
            f"đây) để xếp lại lịch có một ngày cho {x} — mình không tự xếp lại cả lịch khi bạn chưa bảo. "
            "Lịch chưa đổi gì."
        )
    return _format_them_hoi_blocked(bang, k, x, ngay, buoi)


def cau_bo_trong(bang: v2.BangV2, a: dict) -> str:
    """Format replacement suggestion message for a session left empty after dropping a place."""
    cho = f"buổi {m.NHAN_BUOI[a['trong'][1]]} ngày {a['trong'][0]}"
    return (
        f"Mình không tự thêm điểm khác vào {cho}. Muốn có điểm thay, mình gợi ý "
        f"{m.ten_cua_diem(bang, a['goi_y_thay'])} — bấm nút dưới đây, hoặc nhắn tên điểm bạn muốn; "
        "không bấm thì buổi đó cứ để trống."
    )


def cau_khong_doi(bang: v2.BangV2, k: dict) -> str:
    """Format a single `khong_doi` item into Vietnamese explanation text."""
    if k["ma_luat"] == "ngay_khong_doi_cho":
        ly_do_map = m.CAU_LY_DO | m.CAU_LY_DO_NGAY
        vi = f"vì {ly_do_map[k['ly_do']]}" if k["ly_do"] else "vì lịch sẽ phạm luật xếp (giờ mở cửa / cụm xa / quá dày)"
        return f"Chưa đổi chỗ {k['diem']} được {vi} — lịch giữ nguyên."
    if k.get("hoi_truoc"):
        return cau_them_hoi(bang, k)
    if k["ma_luat"] in (
        "thu_chua_co_ngay_di",
        "thu_ngoai_chuyen",
        "ngay_ngoai_chuyen",
        "thu_mau_thuan",
        "sai_vi_tri_diem",
        "khong_du_quan_ca_phe",
        "huong_dan_nut",
    ):
        return k["cau"]
    if k["ma_luat"] == "da_co_trong_lich" and k.get("cho_cu"):
        n_cu, b_cu = k["cho_cu"]
        ngay_di = k.get("ngay_di")
        cu_txt = f"buổi {m.NHAN_BUOI[b_cu]} {m.nhan_ngay_day_du(ngay_di, n_cu)}"
        base = (
            f"{k['diem']} đã có ở {cu_txt}. "
            "Hiện mỗi địa điểm chỉ xếp 1 lần trong lịch nên mình chưa thêm lần thứ 2 được (lần cũ vẫn giữ nguyên)."
        )
        dich = k.get("dich")
        if dich and dich[0] is not None and dich[1] is not None:
            n_d, b_d = dich
            dich_txt = f"buổi {m.NHAN_BUOI[b_d]} {m.nhan_ngay_day_du(ngay_di, n_d)}"
            if k.get("co_the_doi"):
                return f"{base} Nếu bạn muốn dời {k['diem']} sang {dich_txt} thì bấm nút dưới đây hoặc nhắn xác nhận."
            return f"{base} Nếu bạn muốn dời {k['diem']} sang {dich_txt} thì hiện chưa dời trực tiếp được."
        return base
    if k["ma_luat"] in ("them_can_thay", "them_bi_chan", "thay_bi_chan"):
        return cau_them(bang, k)
    if k["ma_luat"] == "toi_ten_theo_thu":
        i = khop_ten(bang, k["diem"])
        thu = ", ".join(m.THU[t] for t in (bang.theo_id[i].get("ngay_hoat_dong") or ())) if i else ""
        toi_nao = "các tối của lịch" if k.get("khong_ngay") else f"tối ngày {k['ngay']}"
        if thu:
            extra = " Hoặc bấm một nút dưới đây để đặt vào tối khác." if k.get("ngay_duoc") else ""
            return (f"{k['diem']} chỉ mở tối {thu} — lịch chưa có ngày đi, hoặc {toi_nao} không rơi vào các hôm đó. "
                    f"Bạn chọn ngày đi ở biểu mẫu (nút Sửa) rồi xếp lại; đúng thứ thì mình đặt được.{extra}")
        return m.CAU_KHONG_DOI[k["ma_luat"]].format(diem=k["diem"], ngay=k.get("ngay"))
    if k["ma_luat"] == "bo_toi_hoi":
        ngay_txt = ", ".join(str(n) for n in k["ngay"])
        return (f"Bạn muốn đổi {k['diem']} (tối ngày {ngay_txt}) sang một hoạt động tối khác, hay để trống tối đó? "
                "Bấm một nút dưới đây, hoặc nhắn “đổi đi” / “để trống” — lịch chưa đổi gì.")
    if k["ma_luat"] == "toi_doi_cho_hoi":
        return m.CAU_KHONG_DOI["toi_doi_cho_hoi"].format(**{x: k[x] for x in ("diem", "diem_kia", "ngay", "ngay_kia")})
    if "goi_y" not in k:
        base = m.CAU_KHONG_DOI[k["ma_luat"]].format(diem=k["diem"], ngay=k.get("ngay"))
        need_btn = k.get("ngay_duoc") and k["ma_luat"] != "toi_ten_thieu_ngay"
        return base + (" Bấm một nút dưới đây để đặt vào tối khác." if need_btn else "")
    ngay, buoi = k["dich"]
    dau = (f"{k['diem']} chưa dời sang buổi {m.NHAN_BUOI[buoi]} ngày {ngay} được vì {m.CAU_LY_DO[k['ly_do']]}."
           if k["ly_do"] else m.CAU_KHONG_DOI["khong_hop_luat"].format(diem=k["diem"]))
    if not k["goi_y"]:
        return f"{dau} Trong lịch này {k['diem']} chỉ đứng được ở chỗ hiện tại."
    cho = "; ".join(
        f"buổi {m.NHAN_BUOI[g['buoi']]} ngày {g['ngay']}"
        + (f" (đổi chỗ với {m.ten_cua_diem(bang, g['doi_voi'])})" if g["doi_voi"] else "")
        for g in k["goi_y"]
    )
    return f"{dau} Dời được sang: {cho}." + (" Bấm một nút dưới đây để dời." if k.get("nut_doi") else "")


def cau_toi_doi_cho(bang: v2.BangV2, doi: dict) -> str:
    """Format note explaining where the displaced evening activity moved."""
    return f" {m.ten_cua_diem(bang, doi['diem'])} chuyển sang buổi tối ngày {doi['ngay']}."


def cau_goi_y(bang: v2.BangV2, kq: dict) -> tuple[str, ...]:
    """Collect deterministic suggestion commands produced this turn for next-turn confirmation memory."""
    nut_hoi = ("them_hoi", "them_chen_hoi", "ten_mo_ho", "doi_cho_hoi")
    return (
        tuple(btn.nut_bo_trong(bang, a)["gui"] for a in kq["da_ap"] if a.get("goi_y_thay"))
        + tuple(n["gui"] for k in kq["khong_doi"] if k["ma_luat"] in nut_hoi for n in btn.nut_them(bang, k))
        + tuple(btn.cau_cach(bang, k["diem"], g, False) for k in kq["khong_doi"] for g in k.get("cach") or ())
        + tuple(c for k in kq["khong_doi"] if k["ma_luat"] == "bo_toi_hoi" for c in btn.cau_bo_toi(k))
        + tuple(
            n["gui"] for k in kq["khong_doi"]
            if k["ma_luat"] in ("toi_doi_cho_hoi", "thay_bi_chan", "sai_vi_tri_diem")
            or (k["ma_luat"] == "da_co_trong_lich" and k.get("co_the_doi"))
            for n in btn.nut_khong_doi(bang, kq, k)
        )
    )


def phan_xep_lai(bang: v2.BangV2, x: dict) -> str:
    """Format re-ordered/added/removed place diffs when schedule reflowed."""
    gon = len(x["ra"]) + len(x["vao"]) > m.MAX_TEN_XEP_LAI

    def ten(ds: list[str]) -> str:
        return f"{len(ds)} điểm" if gon else ", ".join(m.ten_cua_diem(bang, j) for j in ds)

    phan = [f"{len(x['doi_cho'])} điểm đổi ngày hoặc buổi" if x["doi_cho"] else "",
            "bớt " + ten(x["ra"]) if x["ra"] else "", "thêm " + ten(x["vao"]) if x["vao"] else ""]
    return "; ".join(p for p in phan if p)


def _format_da_ap_entry(bang: v2.BangV2, a: dict) -> list[str]:
    t, xep_toi = a["loai"], a.get("toi_xep_lai")
    toi_note = cau_toi_xep_lai(bang, xep_toi) if xep_toi else ""
    if t == "bo_diem":
        if a.get("toi_doi") is not None:
            co = "; ".join(
                f"buổi tối ngày {x['ngay']} đổi sang {m.ten_cua_diem(bang, x['diem'])}"
                for x in a["toi_doi"] if x["diem"]
            )
            het = ", ".join(str(x["ngay"]) for x in a["toi_doi"] if not x["diem"])
            het_s = f"; buổi tối ngày {het} để trống vì lịch không còn hoạt động tối nào khác chưa dùng" if het else ""
            return [f"Đã bỏ {m.ten_cua_diem(bang, a['diem'])}" + (f"; {co}" if co else "") + het_s + "." + toi_note]
        lap = "; ".join(
            f"{m.ten_cua_diem(bang, x['diem'])} (ngày {x['ngay']}, buổi {m.NHAN_BUOI.get(x['buoi'], 'tối')})"
            for x in a.get("lap", ()) if not (xep_toi and x["buoi"] == "toi")
        )
        trong = a.get("toi_trong")
        if a.get("ngay_trong"):
            n_tr, no_fill = a["ngay_trong"], not (a.get("lap") or xep_toi)
            keep_s = f"; buổi tối của ngày {n_tr} và các điểm của những ngày khác giữ nguyên." if no_fill else "."
            tail = f" Ban ngày của ngày {n_tr} nay không còn điểm nào{keep_s}"
        else:
            tail = f" Buổi {m.NHAN_BUOI[a['trong'][1]]} ngày {a['trong'][0]} nay để trống." if a.get("trong") else ""
        trong_s = f"; buổi tối ngày {', '.join(str(n) for n in trong)} để trống." if trong else "."
        main = f"Đã bỏ {m.ten_cua_diem(bang, a['diem'])}" + (f", thêm {lap} vào chỗ trống." if lap else trong_s)
        return [main + tail + toi_note]
    if t == "them_diem":
        thay = f", thế chỗ {m.ten_cua_diem(bang, a['the_cho'])}" if a.get("the_cho") else ""
        ten_d = m.ten_cua_diem(bang, a["diem"])
        head = (
            f"Đã chuyển {ten_d} sang buổi tối ngày {a['ngay']}." + cau_toi_doi_cho(bang, a["toi_doi_cho"])
            if a.get("toi_doi_cho")
            else f"Đã thêm {ten_d} (ngày {a['ngay']}, buổi {m.NHAN_BUOI[a['buoi']]}{thay})."
        )
        sau_list = ", ".join(f"{m.ten_cua_diem(bang, x['diem'])} (nay {x['gio']})" for x in a.get("dung_sau") or ())
        sau = f" {ten_d} xếp trước {sau_list} cho kịp giờ." if sau_list else ""
        day_s = cau_day(a["day"]) if a.get("day") else ""
        return [head + sau + day_s + (cau_khu(a["khu"]) if a.get("khu") else "") + toi_note]
    if t == "doi_buoi":
        dv = a.get("doi_voi")
        dv_s = (
            f" {m.ten_cua_diem(bang, dv['diem'])} chuyển sang buổi {m.NHAN_BUOI[dv['buoi']]} ngày {dv['ngay']}."
            if dv else ""
        )
        return [f"Đã dời {m.ten_cua_diem(bang, a['diem'])} sang buổi {m.NHAN_BUOI[a['buoi']]} ngày {a['ngay']}." + dv_s
                + (cau_day(a["day"]) if a.get("day") else "") + (cau_khu(a["khu"]) if a.get("khu") else "")
                + (cau_khu(a["khu_van"], True) if a.get("khu_van") else "") + toi_note]
    if t == "thay_diem":
        toi_ng = f" ở buổi tối ngày {a['toi_ngay']}." if a.get("toi_ngay") else "."
        return [f"Đã thay {m.ten_cua_diem(bang, a['diem'])} bằng {m.ten_cua_diem(bang, a['moi'])}{toi_ng}"
                + (cau_toi_doi_cho(bang, a["toi_doi_cho"]) if a.get("toi_doi_cho") else "")
                + (cau_day(a["day"]) if a.get("day") else "")
                + (cau_khu(a["khu"]) if a.get("khu") else "")
                + (cau_khu(a["khu_van"], True) if a.get("khu_van") else "") + toi_note]
    if t == "doi_cho_ngay":
        lines = [
            f"Đã đổi chỗ các điểm buổi sáng và chiều của ngày {a['ngay_a']} với ngày {a['ngay_b']}; "
            "hoạt động buổi tối giữ theo từng ngày."
        ]
        if a.get("xep_them"):
            lines.append("Ngoài phần đổi chỗ, lịch xếp lại thêm: " + phan_xep_lai(bang, a["xep_them"]) + ".")
        return lines
    return []


def _format_ngay_di(bang: v2.BangV2, nd: dict) -> list[str]:
    moi = dt.date.fromisoformat(nd["moi"])
    cu_txt = m.dd_mm(dt.date.fromisoformat(nd["cu"])) if nd["cu"] else "chưa chọn"
    lines = [f"Đã đổi ngày đi: {cu_txt} → {m.dd_mm(moi)} ({m.THU[moi.weekday()]})."]
    lines.append(
        "Lịch xếp lại theo ngày mới (thứ trong tuần, mùa, dự báo): " + phan_xep_lai(bang, nd) + "."
        if (nd["doi_cho"] or nd["ra"] or nd["vao"]) else "Các điểm trong lịch giữ nguyên chỗ."
    )
    if not nd["co_du_bao"]:
        lines.append(v2.CAU_CHUA_DU_BAO)
    return lines


def thay_doi(bang: v2.BangV2, kq: dict) -> list[dict]:
    """Render deterministic `lich.thay_doi` change-card lines and buttons."""
    out: list[str] = []
    for a in kq["da_ap"]:
        out.extend(_format_da_ap_entry(bang, a))
    out += [
        f"Đã thêm gợi ý chỗ ở hạng {m.ten_muc_o(moi)}."
        for f, cu, moi in kq["doi_truong"] if f == "ngan_sach" and cu is None
    ]
    out += [f"Đã đổi {m.NHAN_TRUONG[f]}: {m.gia_tri(f, cu)} → {m.gia_tri(f, moi)}."
            for f, cu, moi in kq["doi_truong"] if not (f == "ngan_sach" and cu is None)]
    if (xl := kq.get("xep_lai")) is not None:
        out.append(
            "Lịch xếp lại theo lựa chọn mới: " + phan_xep_lai(bang, xl) + "."
            if any(xl.values()) else "Các điểm trong lịch giữ nguyên chỗ."
        )
    if kq.get("ngay_di"):
        out.extend(_format_ngay_di(bang, kq["ngay_di"]))

    dong = [{"cau": c, "duoc": True} for c in out]
    dong += [{"cau": cau_bo_trong(bang, a), "duoc": False, "hoi": True, "nut": [btn.nut_bo_trong(bang, a)]}
             for a in kq["da_ap"] if a.get("goi_y_thay")]
    da_doi = bool(kq["da_ap"] or kq["doi_truong"] or kq.get("ngay_di"))

    def cau_kd(k: dict) -> str:
        c = cau_khong_doi(bang, k)
        if not da_doi:
            return c
        return c.removesuffix(" Lịch chưa đổi gì.") if k.get("hoi_truoc") else (
            c.replace(" — lịch chưa đổi gì.", ".") if k["ma_luat"] in ("bo_toi_hoi", "toi_doi_cho_hoi") else c)

    for k in kq["khong_doi"]:
        nut = btn.nut_them(bang, k) if k.get("hoi_truoc") else btn.nut_khong_doi(bang, kq, k)
        is_hoi = (
            k["ma_luat"] in (
                "bo_toi_hoi", "toi_doi_cho_hoi", "toi_ten_thieu_ngay", "thay_bi_chan",
                "sai_vi_tri_diem", "thu_chua_co_ngay_di", "thu_ngoai_chuyen", "ngay_ngoai_chuyen",
                "thu_mau_thuan", "khong_du_quan_ca_phe",
            )
            or (k["ma_luat"] == "da_co_trong_lich" and bool(k.get("cho_cu") and k.get("co_the_doi")))
            or k.get("hoi_truoc")
        )
        item = {"cau": cau_kd(k), "duoc": False, **({"hoi": True} if is_hoi else {})}
        dong.append({**item, **({"nut": nut} if nut else {})})

    cau_chua_ho_tro = (
        m.CAU_CHUA_HO_TRO.replace(" — lịch giữ nguyên.", " — các thay đổi ở trên vẫn đã được áp dụng.")
        if da_doi
        else m.CAU_CHUA_HO_TRO
    )
    co_dinh = {m.VIEC_KHAC: m.CAU_VIEC_KHAC, m.CHUA_HO_TRO: cau_chua_ho_tro, m.NGOAI_HUE: m.CAU_NGOAI_HUE}
    dong += [
        {"cau": co_dinh.get(t) or f"Chưa làm: {m.NHAN_HANH_DONG[t]} — bạn nhắn tiếp nhé.", "duoc": False}
        for t in kq["chua_lam"]
    ]
    if kq.get("hoi_them"):
        dong.append({"cau": m.CAU_HOI_THEM, "duoc": False})
    return dong


def tin_nhan_hieu(
    bang: v2.BangV2, luu: dict, cau: str, goi_y: tuple[str, ...] = (), history: tuple[tuple[str, str], ...] = (),
) -> str:
    """Build deterministic prompt message for the schedule-edit intent parser LLM."""
    k, ts = luu["khung"], luu["khung"]["tham_so"]
    st_str = ", ".join(ts["so_thich"]) or "không chọn"
    han_che_parts = []
    if ts.get("tre_em"):
        han_che_parts.append(f"{ts['tre_em']} trẻ em")
    if ts.get("lon_tuoi"):
        han_che_parts.append("có người lớn tuổi")
    han_che_txt = f" · {' · '.join(han_che_parts)}" if han_che_parts else ""
    ngay_di = luu.get("ngay_di")
    ngay_goc = m.ngay_goc_tu_luu(ngay_di)
    if ngay_goc is not None:
        thu_goc = m.THU[ngay_goc.weekday()]
        thu_goc = thu_goc[0].upper() + thu_goc[1:]
        khoi_hanh = f" · khởi hành {thu_goc} {ngay_goc.day:02d}/{ngay_goc.month:02d}/{ngay_goc.year}"
        bang_ngay = ", ".join(
            f"Ngày {ng['ngay']} = {m.nhan_thu_ngay(ngay_di, ng['ngay'])}" for ng in k["ngay"]
        )
        tieu_de_lich = f"Lịch hiện tại ({bang_ngay}):"
    else:
        khoi_hanh = ""
        tieu_de_lich = "Lịch hiện tại:"
    dong = [
        f"Tham số: {ts['so_ngay']} ngày · kiểu đi {ts['kieu_di']} · sở thích {st_str}{han_che_txt}{khoi_hanh}",
        tieu_de_lich,
    ]
    for ng in k["ngay"]:
        nhan_ng = m.nhan_ngay_day_du(ngay_di, ng["ngay"], hoa=True)
        for b in v2.BUOI:
            if ten := [m.ten_cua_diem(bang, j) for j in ng["buoi"][b]]:
                dong.append(f"- {nhan_ng} · {m.NHAN_BUOI[b]}: {'; '.join(ten)}")
    trong = {j for ng in k["ngay"] for b in v2.BUOI for j in ng["buoi"][b]}
    con_lai = "; ".join(d["ten"] for d in bang.diem if d["id"] not in trong)
    dong += ["", f"Điểm khác có thể thêm / thay vào (chép đúng tên khi điền ten / ten_moi): {con_lai}"]
    them = ""
    if history:
        cac_luot = []
        for u, a in history[-2:]:
            u_s = " ".join((u or "").split())[:160]
            a_s = " ".join((a or "").split())[:420]
            if u_s or a_s:
                cac_luot.append(f"- Khách: {u_s}\n  Trợ lý: {a_s}")
        if cac_luot:
            them += "\n\nNgữ cảnh 1–2 lượt gần nhất:\n" + "\n".join(cac_luot)
    if goi_y:
        them += (
            "\n\nLượt ngay trước, trợ lý CHƯA làm một lệnh sửa của người dùng và đã đề nghị họ nhắn đủ một "
            "trong các câu sau:\n"
            + "\n".join(f"- {c}" for c in goi_y)
            + '\nNếu câu người dùng dưới đây chỉ là lời ĐỒNG Ý với đề nghị đó mà không nêu đủ tên điểm ("ok thay đi", '
            '"ừ đổi luôn nhé", "thay cái đó đi"…): chỉ có MỘT câu đề nghị ⇒ trả đúng hành động của câu đó; có hai '
            "câu mà không rõ họ chọn câu nào ⇒ không tự chọn, trả một hành động chua_ho_tro. Câu người dùng từ chối, "
            "còn phân vân, hoặc hỏi chuyện khác ⇒ KHÔNG coi là đồng ý, xử lý như một câu bình thường."
        )
    return "\n".join(dong) + them + "\n\nCâu người dùng: " + cau.strip()


def sua_ap(kq: dict) -> dict:
    """Extract code-only edit telemetry snapshot for evaluation and logging."""
    return {
        "da_ap": kq["da_ap"], "doi_truong": [[f, cu, moi] for f, cu, moi in kq["doi_truong"]],
        "ngay_di": kq.get("ngay_di"), "khong_doi": kq["khong_doi"], "chua_lam": kq["chua_lam"],
        "the": None if kq["the"] is None else kq["the"]["cu"],
    }
