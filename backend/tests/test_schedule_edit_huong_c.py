"""Kiểm chứng Phương án 1 sửa lịch bằng chat (Hướng C) — 0 USD, >= 30 ca dò tiếng Việt.

Phủ đủ 4 yêu cầu gốc:
1. Nhầm thứ trong tuần vs ngày số (có/không `ngay_di`, mâu thuẫn thứ–ngày, thứ ngoài chuyến, câu ghép).
2. Sửa nhầm buổi của ngày khác khi ngày/buổi khách nêu không khớp vị trí thực (cả ban ngày & buổi tối, ca A5).
3. Không tự biến "thêm / đi lại lần nữa" thành lệnh "dời" (cả ban ngày & buổi tối, ca C3–C4).
4. Nới nhịp hợp lý theo Hướng C cho dời & thay (giữ chặt rào vật lý và đoàn trẻ em/người lớn tuổi) + Hoàn tác.
"""

import asyncio
import copy
import dataclasses

import pytest
from api.conversations import ConversationStore, itinerary_signature
from llm import itinerary_v2 as v2
from llm import planning_service as ps
from llm import schedule_edit as s
from llm.assistant import AnswerTrace
from llm.schedule_edit import models as se_models
from llm.schedule_edit import parser as se_parser
from test_schedule_edit import V2, B

FL_HUONG_C = dataclasses.replace(
    V2,
    sua_lich_v2=True,
    sua_lich_chua_ho_tro=True,
    sua_lich_doi_cho_code=True,
    sua_lich_buoi_toi=True,
    sua_lich_kem_hoi=True,
    sua_lich_them_khong_the=True,
    sua_lich_them_day=True,
    sua_lich_them_khu=True,
    sua_lich_them_han_che=True,
    sua_lich_hoi_truoc=True,
    sua_lich_hoan_tac=True,
    bo_toi_hoi_lai=True,
    toi_goi_ten=True,
)
KW_HUONG_C = dict(
    them_khong_the=True,
    them_day=True,
    them_khu=True,
    them_han_che=True,
    them_hoi_truoc=True,
    bo_toi_hoi_lai=True,
    toi_goi_ten=True,
)


def _lich_co_ngay(n=3, ngay_di="2026-12-28", kieu="can_bang", so_thich=(), **doan):
    import datetime as dt

    ts = v2.ThamSoV2(n, kieu_di=kieu, so_thich=so_thich, **doan)
    k = v2.xep_v2(B, ts, ngay_bat_dau=dt.date.fromisoformat(ngay_di) if ngay_di else None)
    return k, s.luu_tu_lich(k, ngay_di, None)


class _FakeEditGen:
    def __init__(self, actions):
        self.actions = actions
        self.last_prompt = None

    async def hieu_sua(self, prompt, call_log, **kw):
        self.last_prompt = prompt
        return list(self.actions)


def _run_hieu_va_ap(query: str, luu: dict, actions: list, fl=FL_HUONG_C):
    gen = _FakeEditGen(actions)
    trace = AnswerTrace(history=(("Lên kế hoạch", "(lịch)"),))
    trace.lich_luu = luu
    kq = asyncio.run(ps.hieu_va_ap(query, gen, trace, fl))
    return kq, gen.last_prompt


# ---------- 1. Thứ trong tuần vs ngày số & tin_nhan_hieu ----------


def test_tin_nhan_hieu_includes_weekday_and_date_when_ngay_di_present():
    _, luu = _lich_co_ngay(n=3, ngay_di="2026-12-28")
    msg = s.tin_nhan_hieu(B, luu, "thêm chợ đông ba sáng thứ 2")
    assert "khởi hành Thứ Hai 28/12/2026" in msg
    assert "Ngày 1 = Thứ Hai 28/12" in msg
    assert "Ngày 2 = Thứ Ba 29/12" in msg
    assert "Ngày 3 = Thứ Tư 30/12" in msg
    assert "- Ngày 1 (Thứ Hai 28/12) · sáng:" in msg

    # Khi chưa có ngay_di: giữ nguyên định dạng cũ không thêm ngoặc thứ
    _, luu_none = _lich_co_ngay(n=3, ngay_di=None)
    msg_none = s.tin_nhan_hieu(B, luu_none, "bỏ điểm")
    assert "khởi hành" not in msg_none
    assert "Lịch hiện tại:\n- Ngày 1 · sáng:" in msg_none


@pytest.mark.parametrize(
    "ngay_di,cau,llm_ngay,expected_ngay",
    [
        # Ca B1: khởi hành Thứ Hai 28/12, "thứ 2" = ngày 1 dù LLM trả nhầm ngày 2
        ("2026-12-28", "thêm Chợ Đông Ba vào sáng thứ 2", 2, 1),
        ("2026-12-28", "thêm Chợ Đông Ba vào sáng thứ hai", None, 1),
        ("2026-12-28", "thêm Chợ Đông Ba vào sáng T2", 3, 1),
        ("2026-12-28", "thêm Chợ Đông Ba vào chiều thứ 3", 1, 2),
        ("2026-12-28", "thêm Chợ Đông Ba vào chiều thứ Ba", None, 2),
        ("2026-12-28", "thêm Chợ Đông Ba vào sáng t4", 1, 3),
        # Khởi hành Chủ nhật 27/12: CN = ngày 1, thứ 2 = ngày 2, thứ 3 = ngày 3
        ("2026-12-27", "thêm Chợ Đông Ba vào sáng CN", 2, 1),
        ("2026-12-27", "thêm Chợ Đông Ba vào sáng chủ nhật", 3, 1),
        ("2026-12-27", "thêm Chợ Đông Ba vào sáng thứ 2", 1, 2),
        ("2026-12-27", "thêm Chợ Đông Ba vào chiều thứ 3", 2, 3),
        # "ngày thứ 2" / "ngày 2" là ngày số 2, KHÔNG phải Thứ Hai
        ("2026-12-28", "thêm Chợ Đông Ba vào sáng ngày thứ 2", 2, 2),
        ("2026-12-28", "thêm Chợ Đông Ba vào sáng ngày 2", 2, 2),
        ("2026-12-27", "thêm Chợ Đông Ba vào sáng ngày đầu tiên", 1, 1),
        # Khớp đồng thời thứ và ngày số
        ("2026-12-28", "thêm Chợ Đông Ba vào sáng ngày 2 (thứ Ba)", 2, 2),
        # "lần thứ 2" bị bỏ qua, chỉ nhận "thứ 3"
        ("2026-12-28", "thêm Chợ Đông Ba chiều thứ 3 lần thứ 2", 3, 2),
        # "ngày 27/12" không bị hiểu nhầm thành ngày số 27
        ("2026-12-27", "thêm Chợ Đông Ba sáng Chủ nhật ngày 27/12", 2, 1),
        # Giữ nguyên ngày 1 không bị coi là mâu thuẫn với thứ 3
        ("2026-12-28", "thêm Chợ Đông Ba chiều thứ 3, giữ nguyên ngày 1", 1, 2),
        # Cụm số thứ tự nhiều từ ("quán cà phê thứ 2", "quán ăn thứ 2"...) không bị hiểu nhầm thành Thứ Hai
        ("2026-12-28", "thay quán cà phê thứ 2 bằng CỦI", 2, 2),
        ("2026-12-28", "thay quán ăn thứ 2 bằng CỦI", 2, 2),
        ("2026-12-28", "bỏ điểm dừng thứ 2", 2, 2),
        ("2026-12-28", "bỏ nhà hàng thứ 2", 2, 2),
        ("2026-12-28", "thay địa điểm thứ 2", 2, 2),
        ("2026-12-28", "thay chỗ ở thứ 2", 2, 2),
        ("2026-12-28", "thay hoạt động thứ 2", 2, 2),
    ],
)
def test_weekday_vs_ordinal_normalization(ngay_di, cau, llm_ngay, expected_ngay):
    _, luu = _lich_co_ngay(n=3, ngay_di=ngay_di)
    hd = [s.HanhDongToiHoiBo(loai="them_diem", ten="Chợ Đông Ba", ngay=llm_ngay, buoi="sang")]
    ra, loi = se_parser.doi_chieu_thu_trong_cau(hd, cau, luu)
    assert loi == [], (cau, loi)
    assert len(ra) == 1 and ra[0].ngay == expected_ngay, (cau, ra)


@pytest.mark.parametrize(
    "ngay_di,cau,expected_code,expected_substr",
    [
        (None, "thêm Chợ Đông Ba sáng thứ 2", "thu_chua_co_ngay_di", "chưa có ngày khởi hành"),
        (None, "thêm Chợ Đông Ba chiều CN", "thu_chua_co_ngay_di", "chưa có ngày khởi hành"),
        ("2026-12-28", "thêm Chợ Đông Ba sáng thứ 6", "thu_ngoai_chuyen", "nằm ngoài khoảng ngày"),
        ("2026-12-28", "thêm Chợ Đông Ba sáng chủ nhật", "thu_ngoai_chuyen", "nằm ngoài khoảng ngày"),
        ("2026-12-28", "thêm Chợ Đông Ba ngày 3 thứ Hai", "thu_mau_thuan", "Ngày 3 (Thứ Tư 30/12)"),
        ("2026-12-27", "thêm Chợ Đông Ba ngày 2 Chủ nhật", "thu_mau_thuan", "Ngày 1 (Chủ nhật 27/12)"),
        ("2026-12-28", "thêm Chợ Đông Ba sáng thứ 2 hay thứ 3", "thu_mau_thuan", "nhiều ngày khác nhau"),
    ],
)
def test_weekday_missing_date_out_of_range_and_conflicts_hold_schedule(
    ngay_di, cau, expected_code, expected_substr
):
    k, luu = _lich_co_ngay(n=3, ngay_di=ngay_di)
    hd = [s.HanhDongToiHoiBo(loai="them_diem", ten="Chợ Đông Ba", ngay=2, buoi="sang")]
    kq, _ = _run_hieu_va_ap(cau, luu, hd)
    assert kq is not None
    assert kq["da_ap"] == [] and kq["khung"] == k
    assert kq["khong_doi"][0]["ma_luat"] == expected_code
    dong = s.thay_doi(B, kq)[0]
    assert dong["duoc"] is False and dong["hoi"] is True and expected_substr in dong["cau"]


def test_move_from_to_weekdays_and_doi_ngay_di_and_multi_action():
    k, luu = _lich_co_ngay(n=3, ngay_di="2026-12-28")
    vt = se_models.vi_tri(k)
    p1 = next(j for j in vt if B.theo_id[j]["buoi"] == ["sang", "chieu"])
    ten_p1 = B.theo_id[p1]["ten"]

    # "dời X từ sáng thứ 2 sang chiều thứ 3" ⇒ target = ngày 2 (Thứ Ba 29/12)
    ra, loi = se_parser.doi_chieu_thu_trong_cau(
        [s.HanhDongToiHoiBo(loai="doi_buoi", ten=ten_p1, ngay=1, buoi="chieu")],
        f"dời {ten_p1} từ sáng thứ 2 sang chiều thứ 3",
        luu,
    )
    assert loi == [] and ra[0].ngay == 2

    # Không có chữ "từ" vẫn tách được nguồn → đích cho doi_buoi
    for cau_doi in (
        f"dời {ten_p1} sáng thứ 2 sang chiều thứ 3",
        f"chuyển {ten_p1} tối thứ 2 qua tối thứ 3",
    ):
        ra_no_tu, loi_no_tu = se_parser.doi_chieu_thu_trong_cau(
            [s.HanhDongToiHoiBo(loai="doi_buoi", ten=ten_p1, ngay=1, buoi="chieu")],
            cau_doi,
            luu,
        )
        assert loi_no_tu == [] and ra_no_tu[0].ngay == 2, (cau_doi, loi_no_tu, ra_no_tu)

    # Nguồn ngoài chuyến ⇒ chặn, không đoán
    ra_bad, loi_bad = se_parser.doi_chieu_thu_trong_cau(
        [s.HanhDongToiHoiBo(loai="doi_buoi", ten=ten_p1, ngay=2, buoi="chieu")],
        f"dời {ten_p1} từ sáng thứ 6 sang chiều thứ 3",
        luu,
    )
    assert ra_bad == [] and loi_bad[0]["ma_luat"] == "thu_ngoai_chuyen"

    # doi_ngay_di dùng thứ trong tuần cho ngày khởi hành dương lịch ⇒ không bị chặn bởi hậu kiểm ngày chuyến
    hd_ngay = [s.HanhDongToiHoiBo(loai="doi_ngay_di")]
    ra_nd, loi_nd = se_parser.doi_chieu_thu_trong_cau(hd_ngay, "đổi ngày đi sang thứ Bảy", luu)
    assert loi_nd == [] and ra_nd == hd_ngay

    # Câu ghép 2 hành động mỗi vế 1 thứ khác nhau
    ra_2, loi_2 = se_parser.doi_chieu_thu_trong_cau(
        [
            s.HanhDongToiHoiBo(loai="them_diem", ten="Chợ Đông Ba", ngay=3, buoi="sang"),
            s.HanhDongToiHoiBo(loai="bo_diem", ten=ten_p1, ngay=1, buoi="chieu"),
        ],
        f"thêm Chợ Đông Ba sáng thứ 2 và bỏ {ten_p1} chiều thứ 3",
        luu,
    )
    assert loi_2 == [] and ra_2[0].ngay == 1 and ra_2[1].ngay == 2


# ---------- 2. Không sửa nhầm buổi của ngày khác (ca A5, ban ngày & buổi tối) ----------


def test_case_a5_replace_evening_wrong_day_holds_schedule_and_offers_confirm_buttons():
    k, luu = _lich_co_ngay(n=3, ngay_di="2026-12-27")
    toi = {ng["ngay"]: ng["buoi"]["toi"][0] for ng in k["ngay"] if ng["buoi"]["toi"]}
    assert 2 in toi and 3 in toi
    diem_t2, diem_t3 = toi[2], toi[3]
    ten_t2, ten_t3 = B.theo_id[diem_t2]["ten"], B.theo_id[diem_t3]["ten"]
    moi = next(
        d["id"] for d in B.diem
        if "toi" in d["buoi"] and d["id"] not in toi.values() and not d.get("ngay_hoat_dong")
    )
    ten_moi = B.theo_id[moi]["ten"]

    # Dù LLM bỏ sót `ngay` hoặc truyền nhầm ngày 2, hậu kiểm thứ 3 (Thứ Ba 29/12) chuẩn hóa về ngày 3
    hd = [s.HanhDongToiHoiBo(loai="thay_diem", ten=ten_t2, ten_moi=ten_moi, ngay=2, buoi="toi")]
    kq, _ = _run_hieu_va_ap(f"thay {ten_t2} tối thứ 3 thành {ten_moi}", luu, hd)
    assert kq is not None and kq["da_ap"] == [] and kq["khung"] == k
    kd = kq["khong_doi"][0]
    assert kd["ma_luat"] == "sai_vi_tri_diem"
    assert kd["cho_cu"] == [[2, "toi"]] and kd["dich"] == [3, "toi"]
    dong = s.thay_doi(B, kq)[0]
    assert dong["hoi"] is True
    assert "ngày 3 (Thứ Ba 29/12)" in dong["cau"] and "ngày 2 (Thứ Hai 28/12)" in dong["cau"]
    assert len(dong["nut"]) == 2
    assert ten_t2 in dong["nut"][0]["gui"] and "ngày 2" in dong["nut"][0]["gui"]
    assert ten_t3 in dong["nut"][1]["gui"] and "ngày 3" in dong["nut"][1]["gui"]

    # Khi ten_moi CHÍNH LÀ điểm đang ở buổi tối ngày khách nêu ⇒ không dựng nút tự thay chính nó
    kq_self = s.ap(
        B, luu,
        [s.HanhDongToiHoiBo(loai="thay_diem", ten=ten_t2, ten_moi=ten_t3, ngay=3, buoi="toi")],
        **KW_HUONG_C,
    )
    assert kq_self["da_ap"] == [] and kq_self["khong_doi"][0]["ma_luat"] == "sai_vi_tri_diem"
    nut_self = s.thay_doi(B, kq_self)[0]["nut"]
    assert len(nut_self) == 1 and ten_t2 in nut_self[0]["gui"]
    assert all(not n["nhan"].startswith(f"Thay {ten_t3} ") for n in nut_self)


def test_drop_and_replace_slot_mismatch_evening_and_daytime():
    k, luu = _lich_co_ngay(n=3, ngay_di="2026-12-28")
    vt = se_models.vi_tri(k)
    toi = {ng["ngay"]: ng["buoi"]["toi"][0] for ng in k["ngay"] if ng["buoi"]["toi"]}

    # Bỏ hoạt động tối nhưng nêu sai ngày
    d_t = next(iter(toi))
    d_khac = next(n for n in (1, 2, 3) if n != d_t)
    id_t = toi[d_t]
    ten_t = B.theo_id[id_t]["ten"]
    kq_bo_t = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="bo_diem", ten=ten_t, ngay=d_khac, buoi="toi")], **KW_HUONG_C)
    assert kq_bo_t["da_ap"] == [] and kq_bo_t["khung"] == k
    assert kq_bo_t["khong_doi"][0]["ma_luat"] == "sai_vi_tri_diem"
    assert f"ngày {d_t}" in s.thay_doi(B, kq_bo_t)[0]["nut"][0]["gui"]

    # Bỏ hoạt động tối nhưng nêu buổi sáng
    kq_bo_tb = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="bo_diem", ten=ten_t, ngay=d_t, buoi="sang")], **KW_HUONG_C)
    assert kq_bo_tb["da_ap"] == [] and kq_bo_tb["khong_doi"][0]["ma_luat"] == "sai_vi_tri_diem"

    # Bỏ điểm ban ngày nhưng nêu sai ngày hoặc sai buổi
    id_ng, (ng_thuc, bu_thuc) = next(iter(vt.items()))
    ten_ng = B.theo_id[id_ng]["ten"]
    ng_sai = next(n for n in (1, 2, 3) if n != ng_thuc)
    bu_sai = "chieu" if bu_thuc == "sang" else "sang"
    for hd_sai in (
        s.HanhDongToiHoiBo(loai="bo_diem", ten=ten_ng, ngay=ng_sai, buoi=bu_thuc),
        s.HanhDongToiHoiBo(loai="bo_diem", ten=ten_ng, ngay=ng_thuc, buoi=bu_sai),
        s.HanhDongToiHoiBo(loai="thay_diem", ten=ten_ng, ten_moi="Hổ Quyền", ngay=ng_sai, buoi=bu_thuc),
        s.HanhDongToiHoiBo(loai="thay_diem", ten=ten_ng, ten_moi="Hổ Quyền", ngay=ng_thuc, buoi="toi"),
    ):
        kq = s.ap(B, luu, [hd_sai], **KW_HUONG_C)
        assert kq["da_ap"] == [] and kq["khung"] == k, hd_sai
        assert kq["khong_doi"][0]["ma_luat"] == "sai_vi_tri_diem", hd_sai
        assert s.thay_doi(B, kq)[0]["nut"], hd_sai


# ---------- 3. Không tự biến "đi lại lần nữa" thành "dời" (ca C3–C4) ----------


def test_repeat_visit_daytime_and_evening_keep_original_and_offer_move_button():
    k, luu = _lich_co_ngay(n=3, ngay_di="2026-12-28")
    vt = se_models.vi_tri(k)
    a, b = next(
        (x, y) for x in sorted(vt) for y in sorted(vt)
        if x != y and vt[x] != vt[y] and vt[y][1] in B.theo_id[x]["buoi"]
        and s.ap(B, luu, [s.HanhDong(loai="doi_buoi", ten=x, ngay=vt[y][0], buoi=vt[y][1])])["da_ap"]
    )
    ten_a = B.theo_id[a]["ten"]
    # Ban ngày (ca C4): yêu cầu đi lại lần 2 ở buổi khác
    kq_day = s.ap(B, luu, [s.HanhDong(loai="them_diem", ten=ten_a, ngay=vt[b][0], buoi=vt[b][1])], **KW_HUONG_C)
    assert kq_day["da_ap"] == [] and kq_day["khung"] == k
    kd = kq_day["khong_doi"][0]
    assert kd["ma_luat"] == "da_co_trong_lich"
    assert kd["cho_cu"] == list(vt[a]) and kd["dich"] == list(vt[b]) and kd["co_the_doi"] is True
    dong = s.thay_doi(B, kq_day)[0]
    assert "mỗi địa điểm chỉ xếp 1 lần" in dong["cau"] and "lần cũ vẫn giữ nguyên" in dong["cau"]
    assert dong["nut"][0]["gui"] == f"dời {ten_a} sang buổi {s.NHAN_BUOI[vt[b][1]]} ngày {vt[b][0]}"

    # Khi thiếu buoi hoặc thiếu cả ngay+buoi vẫn nêu rõ vị trí hiện tại & giới hạn 1 lượt
    for hd_dup in (
        s.HanhDong(loai="them_diem", ten=ten_a, ngay=3, buoi=None),
        s.HanhDong(loai="them_diem", ten=ten_a),
    ):
        kq_miss = s.ap(B, luu, [hd_dup], **KW_HUONG_C)
        assert kq_miss["da_ap"] == [] and kq_miss["khung"] == k
        assert kq_miss["khong_doi"][0]["ma_luat"] == "da_co_trong_lich"
        cau_miss = s.thay_doi(B, kq_miss)[0]["cau"]
        assert f"buổi {s.NHAN_BUOI[vt[a][1]]} ngày {vt[a][0]}" in cau_miss
        assert "mỗi địa điểm chỉ xếp 1 lần" in cau_miss and "lần cũ vẫn giữ nguyên" in cau_miss

    # Buổi tối (ca B6): thêm hoạt động tối đã có ở tối khác ⇒ không tự đổi chỗ
    toi = {ng["ngay"]: ng["buoi"]["toi"][0] for ng in k["ngay"] if ng["buoi"]["toi"]}
    t2 = B.theo_id[toi[2]]["ten"]
    kq_eve = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=t2, ngay=1, buoi="toi")], **KW_HUONG_C)
    assert kq_eve["da_ap"] == [] and kq_eve["khung"] == k
    kd_eve = kq_eve["khong_doi"][0]
    assert kd_eve["ma_luat"] == "da_co_trong_lich"
    assert kd_eve["cho_cu"] == [2, "toi"] and kd_eve["dich"] == [1, "toi"] and kd_eve["co_the_doi"] is True
    assert s.thay_doi(B, kq_eve)[0]["nut"][0]["gui"] == f"dời {t2} sang buổi tối ngày 1"

    # Lệnh dời tường minh vẫn chạy bình thường
    kq_move = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="doi_buoi", ten=t2, ngay=1, buoi="toi")], **KW_HUONG_C)
    assert kq_move["da_ap"] == [] and kq_move["khong_doi"][0]["ma_luat"] == "toi_doi_cho_hoi"


# ---------- 4. Nới nhịp Hướng C cho dời & thay + bảo vệ đoàn hạn chế + Hoàn tác ----------


def test_move_prefers_non_swap_within_pacing_and_never_relaxes_restricted_group():
    # Đoàn thường: khi dời sang buổi đã có 1 điểm mà xếp chung được (thường hoặc nới nhịp nhẹ), KHÔNG hoán đổi
    k, luu = _lich_co_ngay(n=2, ngay_di="2026-12-28", kieu="can_bang")
    vt = se_models.vi_tri(k)
    found_no_swap = False
    for a in sorted(vt):
        for cho in sorted({v for v in vt.values()} - {vt[a]}):
            if cho[1] not in B.theo_id[a]["buoi"]:
                continue
            occ = [j for j, v in vt.items() if v == cho]
            if len(occ) != 1:
                continue
            kq = s.ap(B, luu, [s.HanhDong(loai="doi_buoi", ten=a, ngay=cho[0], buoi=cho[1])], **KW_HUONG_C)
            if kq["da_ap"] and "doi_voi" not in kq["da_ap"][0]:
                vt_moi = se_models.vi_tri(kq["khung"])
                assert vt_moi[a] == cho
                assert vt_moi[occ[0]] == cho  # điểm cũ ở nguyên buổi đích, không bị đẩy đi
                assert v2.kiem_khung_v2(B, kq["khung"]) == []
                found_no_swap = True
                break
        if found_no_swap:
            break
    assert found_no_swap, "Phải có ít nhất 1 ca dời vào buổi có 1 điểm mà xếp chung không hoán đổi"

    # Đoàn hạn chế (trẻ em): không được tự nới han_che_qua_day khi dời
    k_hc, luu_hc = _lich_co_ngay(n=2, ngay_di="2026-12-28", kieu="can_bang", tre_em=1)
    vt_hc = se_models.vi_tri(k_hc)
    for a in sorted(vt_hc):
        for cho in sorted({v for v in vt_hc.values()} - {vt_hc[a]}):
            if cho[1] not in B.theo_id[a]["buoi"]:
                continue
            kq_hc = s.ap(B, luu_hc, [s.HanhDong(loai="doi_buoi", ten=a, ngay=cho[0], buoi=cho[1])], **KW_HUONG_C)
            assert v2.kiem_khung_v2(B, kq_hc["khung"]) == []
            assert "day_them" not in kq_hc["khung"]
            for ng in kq_hc["khung"]["ngay"]:
                assert sum(len(ng["buoi"][b]) for b in v2.BUOI_NGAY) <= 2


def test_replace_auto_relaxes_gentle_day_pacing_with_undo_and_blocks_restricted_group():
    # Đoàn thường: thay ban ngày chỉ vượt nhẹ nhịp gợi ý (không khu xa, không mất điểm, không đổi tối)
    # ⇒ tự áp kèm ghi chú `day` + Hoàn tác.
    k, luu = _lich_co_ngay(n=2, ngay_di="2026-12-28", kieu="can_bang", so_thich=())
    vt = se_models.vi_tri(k)
    i, j = "chua_thien_mu", "lang_tu_duc"
    assert i in vt and j not in vt
    giu_t = {**{x: v for x, v in vt.items() if x != i}, j: vt[i]}
    loai_t = [x for x in luu["loai"] if x != j] + [i]
    # Đối chứng: đường thường bị chặn vì vượt nhẹ nhịp gợi ý
    assert s.planner.thu_giu(B, luu, se_models.ts_from_dict(k["tham_so"]), giu_t, loai_t, can=j) is None
    kq = s.ap(B, luu, [s.HanhDong(loai="thay_diem", ten=i, ten_moi=j)], **KW_HUONG_C)
    assert kq["da_ap"] and v2.kiem_khung_v2(B, kq["khung"]) == []
    assert se_models.vi_tri(kq["khung"]) == giu_t
    assert se_models.ngay_toi(kq["khung"]) == se_models.ngay_toi(k)
    assert vt[i][0] not in (kq["khung"].get("khu_them") or ())
    assert "day" in kq["da_ap"][0]
    assert "dày hơn" in s.thay_doi(B, kq)[0]["cau"]
    # Hoàn tác khôi phục chính xác trước khi sửa
    kho = ConversationStore(len)
    cid = kho.ensure(None)
    dong = tuple(d["cau"] for d in s.thay_doi(B, kq) if d["duoc"])
    kho.save_itinerary(cid, kq["luu"], truoc=luu, dong=dong)
    back = kho.undo(cid, itinerary_signature(kq["luu"]))
    assert back is not None and back[0]["khung"] == k

    # Đoàn hạn chế: thay vượt nhịp gợi ý vẫn giữ lịch cũ và hỏi qua `thay_bi_chan`
    k_hc, luu_hc = _lich_co_ngay(n=2, ngay_di="2026-12-28", kieu="nhe_nhang", lon_tuoi=True)
    vt_hc = se_models.vi_tri(k_hc)
    checked_hc = 0
    for i_hc in sorted(vt_hc):
        for d in B.diem:
            j_hc = d["id"]
            if j_hc in vt_hc or vt_hc[i_hc][1] not in d["buoi"] or d["cum"] == v2.CUM_XA:
                continue
            giu_hc = {**{x: v for x, v in vt_hc.items() if x != i_hc}, j_hc: vt_hc[i_hc]}
            loai_hc = [x for x in luu_hc["loai"] if x != j_hc] + [i_hc]
            if s.planner.thu_giu(B, luu_hc, se_models.ts_from_dict(k_hc["tham_so"]), giu_hc, loai_hc, can=j_hc):
                continue
            kq_hc = s.ap(B, luu_hc, [s.HanhDong(loai="thay_diem", ten=i_hc, ten_moi=j_hc)], **KW_HUONG_C)
            assert kq_hc["da_ap"] == [] and kq_hc["khung"] == k_hc
            assert kq_hc["khong_doi"][0]["ma_luat"] == "thay_bi_chan"
            checked_hc += 1
            break
        if checked_hc:
            break
    assert checked_hc > 0


# ---------- 5. Ca biên: thiếu thông tin, ngoài bảng 65 điểm, tên mơ hồ, Hoàn tác ----------


def test_edge_cases_missing_info_outside_table_ambiguous_and_undo():
    k, luu = _lich_co_ngay(n=2, ngay_di="2026-12-28")

    # Thiếu ngày/buổi khi thêm điểm
    kq_thieu = s.ap(B, luu, [s.HanhDong(loai="them_diem", ten="Hổ Quyền")], **KW_HUONG_C)
    assert kq_thieu["da_ap"] == [] and kq_thieu["khung"] == k
    assert kq_thieu["khong_doi"][0]["ma_luat"] == "them_hoi"

    # Điểm ngoài bảng 65 điểm
    kq_ngoai = s.ap(B, luu, [s.HanhDong(loai="them_diem", ten="Tháp Eiffel", ngay=1, buoi="sang")], **KW_HUONG_C)
    assert kq_ngoai["da_ap"] == [] and kq_ngoai["khung"] == k
    assert kq_ngoai["khong_doi"][0]["ma_luat"] == "ngoai_bang"

    # Tên mơ hồ
    kq_mh = s.ap(B, luu, [s.HanhDong(loai="them_diem", ten="lăng", ngay=1, buoi="sang")], **KW_HUONG_C)
    assert kq_mh["da_ap"] == [] and kq_mh["khung"] == k
    assert kq_mh["khong_doi"][0]["ma_luat"] == "ten_mo_ho"

    # Hoàn tác sau khi dời/thay khôi phục đúng bản trước sửa
    luu_cp = copy.deepcopy(luu)
    id_dau = next(iter(se_models.vi_tri(k)))
    kq_bo = s.ap(B, luu_cp, [s.HanhDong(loai="bo_diem", ten=B.theo_id[id_dau]["ten"])], **KW_HUONG_C)
    assert kq_bo["da_ap"]
    kho = ConversationStore(len)
    cid = kho.ensure(None)
    dong = tuple(d["cau"] for d in s.thay_doi(B, kq_bo) if d["duoc"])
    kho.save_itinerary(cid, kq_bo["luu"], truoc=luu_cp, dong=dong)
    back = kho.undo(cid, itinerary_signature(kq_bo["luu"]))
    assert back is not None and back[0]["khung"] == k and back[0]["ngay_di"] == "2026-12-28"
