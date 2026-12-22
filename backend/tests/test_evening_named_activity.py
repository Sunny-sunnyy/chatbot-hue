"""Công tắc `toi_goi_ten` (23/11/2026) — người dùng GỌI TÊN hoạt động tối muốn có; phần code, 0 USD, bảng điểm thật (riêng tư) qua `flags_from`.

Hai cách model vốn ghi câu này: `thay_diem(ten=<mục tối đang có>, ten_moi=<tên>)` và `them_diem(ten=<tên>, ngay=N, buoi="toi")`. Công tắc mở ⇒ code
đặt đúng mục đó vào tối đó (ghim), tối khác + ban ngày giữ nguyên; mục đang ở tối khác ⇒ hai tối đổi chỗ; không làm được ⇒ câu nói thật lý do.
"""
import collections
import itertools
import types

import pytest

from llm import planning_service as lkh
from llm import itinerary_v2 as v2
from llm import schedule_edit as s
from llm.schedule_edit import models as se_models
from llm.assistant import AssistantFlags
from test_portal_routes import flags_from

B = flags_from(lich_trinh_bieu_mau=True, len_ke_hoach_v2=True).bang_lich_v2
B_NHE = flags_from(lich_trinh_bieu_mau=True, len_ke_hoach_v2=True, toi_nhe=True).bang_lich_v2
TOI = [d["id"] for d in B.diem if "toi" in d["buoi"]]
LOAI = ("di_tich", "am_thuc", "thien_nhien", "le_hoi_nghe_thuat", "chup_anh")
SO_THICH = [()] + [(a,) for a in LOAI] + list(itertools.combinations(LOAI, 2))
BAT = dict(them_khong_the=True, bo_toi_hoi_lai=True, toi_goi_ten=True)


def _toi(khung):
    return {ng["ngay"]: ng["buoi"]["toi"][0] for ng in khung["ngay"] if ng["buoi"]["toi"]}


def _ban_ngay(khung):
    return [[ng["buoi"][b] for b in v2.BUOI_NGAY] for ng in khung["ngay"]]


def _ten(i, bang=B):
    return bang.theo_id[i]["ten"]


def test_switch_is_off_by_default_and_needs_the_ask_first_switch():
    assert AssistantFlags().toi_goi_ten is False
    with pytest.raises(ValueError):
        AssistantFlags(toi_goi_ten=True)
    k = v2.xep_v2(B, v2.ThamSoV2(2, kieu_di="can_bang"))
    luu, toi = s.luu_tu_lich(k, None, None), _toi(k)
    khac = next(j for j in TOI if j not in toi.values() and not B.theo_id[j].get("ngay_hoat_dong") and j not in se_models.vi_tri(k))
    kq = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="thay_diem", ten=_ten(toi[1]), ten_moi=_ten(khac))], them_khong_the=True, bo_toi_hoi_lai=True)
    assert not kq["da_ap"] and kq["khung"] == k  # công tắc tắt ⇒ như cũ: câu từ chối, lịch không đổi


def test_every_named_replacement_on_the_form_grid_lands_on_that_evening_only_or_says_why():
    """Mọi lệnh "thay <mục tối đang có> bằng <mục tối khác của bảng>" trên lưới biểu mẫu của đoàn thường (lịch không có ngày đi)."""
    dem = collections.Counter()
    for n, kieu, st in itertools.product((1, 2, 3, 4, 5), ("nhe_nhang", "can_bang", "kham_pha"), SO_THICH):
        k = v2.xep_v2(B, v2.ThamSoV2(n, kieu_di=kieu, so_thich=st))
        luu, toi, vt = s.luu_tu_lich(k, None, None), _toi(k), se_models.vi_tri(k)
        for d, x in toi.items():
            for y in TOI:
                if y == x:
                    continue
                kq = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="thay_diem", ten=_ten(x), ten_moi=_ten(y), ngay=d)], **BAT)
                sau = _toi(kq["khung"])
                if not kq["da_ap"]:  # không đặt được ⇒ lịch đứng yên + đúng lý do
                    assert kq["khung"] == k and len(kq["khong_doi"]) == 1
                    ma = kq["khong_doi"][0]["ma_luat"]
                    assert ma == ("toi_ten_ban_ngay" if y in vt else "toi_ten_theo_thu"), (ma, y)
                    cau = s.thay_doi(B, kq)[0]["cau"]
                    assert _ten(y) in cau
                    if ma == "toi_ten_theo_thu":  # câu nói rõ nơi đó mở tối nào và cách để đặt được
                        assert all(s.THU[t] in cau for t in B.theo_id[y]["ngay_hoat_dong"]) and "chọn ngày đi ở biểu mẫu" in cau
                    dem[ma] += 1
                    continue
                assert v2.kiem_khung_v2(B, kq["khung"]) == [] and _ban_ngay(kq["khung"]) == _ban_ngay(k) and sau[d] == y
                cau = s.thay_doi(B, kq)[0]["cau"]
                assert cau.startswith(f"Đã thay {_ten(x)} bằng {_ten(y)} ở buổi tối ngày {d}.")
                if y in toi.values():  # mục được gọi tên đang ở tối khác ⇒ hai tối đổi chỗ, dòng báo nói mục kia đi đâu
                    d2 = next(a for a, b in toi.items() if b == y)
                    assert sau == {**toi, d: y, d2: x} and f"{_ten(x)} chuyển sang buổi tối ngày {d2}." in cau
                    dem["doi_cho"] += 1
                else:
                    assert sau == {**toi, d: y} and "Buổi tối xếp lại" not in cau
                    dem["thay"] += 1
    tong = sum(dem.values())
    assert tong > 5000 and (dem["thay"] + dem["doi_cho"]) / tong > 0.85, dem  # đếm 23/11/2026: 56,9 % + 28,8 % làm được


def test_naming_an_activity_for_an_evening_places_it_and_survives_a_later_edit():
    k = v2.xep_v2(B, v2.ThamSoV2(3, kieu_di="can_bang"))
    luu, toi = s.luu_tu_lich(k, None, None), _toi(k)
    moi = next(j for j in TOI if j not in toi.values() and not B.theo_id[j].get("ngay_hoat_dong") and j not in se_models.vi_tri(k))
    kq = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(moi), ngay=1, buoi="toi")], **BAT)
    assert _toi(kq["khung"]) == {**toi, 1: moi} and _ban_ngay(kq["khung"]) == _ban_ngay(k)
    assert s.thay_doi(B, kq)[0]["cau"] == f"Đã thêm {_ten(moi)} (ngày 1, buổi tối, thế chỗ {_ten(toi[1])})."
    # lần sửa sau (bỏ một điểm ban ngày) không làm buổi tối dồn hàng lại
    y = _ban_ngay(kq["khung"])[1][0][0]
    kq2 = s.ap(B, kq["luu"], [s.HanhDong(loai="bo_diem", ten=_ten(y))], **BAT)
    assert kq2["da_ap"] and _toi(kq2["khung"]) == {**toi, 1: moi}
    # không nói ngày ⇒ hỏi ngày, lịch không đổi; mục đang ở đúng tối được xin ⇒ câu "đang ở … rồi"
    kq3 = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(moi))], **BAT)
    assert not kq3["da_ap"] and [d["ma_luat"] for d in kq3["khong_doi"]] == ["toi_ten_thieu_ngay"] and "ngày nào" in s.thay_doi(B, kq3)[0]["cau"]
    # không nói ngày ⇒ mỗi ngày của lịch một nút gửi đúng câu "tối ngày N đi <mục>"; câu không còn ký tự « »
    assert [n["gui"] for n in s.thay_doi(B, kq3)[0]["nut"]] == [f"tối ngày {d} đi {_ten(moi)}" for d in (1, 2, 3)] and "«" not in s.thay_doi(B, kq3)[0]["cau"]
    kq4 = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(toi[3]), ngay=3, buoi="toi")], **BAT)
    assert [d["ma_luat"] for d in kq4["khong_doi"]] == ["toi_dang_o"]
    # tối người dùng đã để trống rồi gọi tên một mục cho tối đó ⇒ hết trống
    trong = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="bo_diem", ten=_ten(toi[3]), ngay=3, cach_toi="de_trong")], **BAT)
    assert 3 not in _toi(trong["khung"])
    kq5 = s.ap(B, trong["luu"], [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(moi), ngay=3, buoi="toi")], **BAT)
    assert _toi(kq5["khung"]) == {1: toi[1], 2: toi[2], 3: moi}


def test_groups_with_children_or_elderly_only_get_light_activities_by_name_and_far_days_stay_free():
    nhe, ngoai = B_NHE.toi_nhe, [j for j in TOI if j not in B_NHE.toi_nhe and not B_NHE.theo_id[j].get("ngay_hoat_dong")]
    k = v2.xep_v2(B_NHE, v2.ThamSoV2(3, tre_em=1))
    luu, toi = s.luu_tu_lich(k, None, None), _toi(k)
    moi = next(j for j in nhe if j not in toi.values() and j not in se_models.vi_tri(k))
    kq = s.ap(B_NHE, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(moi, B_NHE), ngay=1, buoi="toi")], **BAT)
    assert _toi(kq["khung"])[1] == moi and v2.kiem_khung_v2(B_NHE, kq["khung"]) == []
    kq = s.ap(B_NHE, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(ngoai[0], B_NHE), ngay=1, buoi="toi")], **BAT)
    assert not kq["da_ap"] and [d["ma_luat"] for d in kq["khong_doi"]] == ["toi_ten_khong_nhe"] and kq["khung"] == k
    # công tắc `toi_nhe` TẮT: đoàn này không có buổi tối nào ⇒ câu nói đúng điều đó, không nói "chỉ nhận hoạt động nhẹ" (B đọc code 23/11/2026)
    k0 = v2.xep_v2(B, v2.ThamSoV2(3, tre_em=1))
    kq = s.ap(B, s.luu_tu_lich(k0, None, None), [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(nhe[0]), ngay=1, buoi="toi")], **BAT)
    assert not kq["da_ap"] and [d["ma_luat"] for d in kq["khong_doi"]] == ["toi_ten_han_che"] and "không xếp hoạt động buổi tối" in s.thay_doi(B, kq)[0]["cau"]
    # ngày đi xa: tối để nghỉ, gọi tên cũng không đặt
    for n, kieu, st in itertools.product((3, 4, 5), ("can_bang", "kham_pha"), SO_THICH):
        k = v2.xep_v2(B, v2.ThamSoV2(n, kieu_di=kieu, so_thich=st))
        xa = [ng["ngay"] for ng in k["ngay"] if k["toi_nghi"].get(ng["ngay"]) == "xa"]
        if xa:
            moi = next(j for j in TOI if j not in _toi(k).values() and not B.theo_id[j].get("ngay_hoat_dong") and j not in se_models.vi_tri(k))
            kq = s.ap(B, s.luu_tu_lich(k, None, None), [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(moi), ngay=xa[0], buoi="toi")], **BAT)
            assert not kq["da_ap"] and [d["ma_luat"] for d in kq["khong_doi"]] == ["toi_ten_ngay_xa"]
            assert f"Ngày {xa[0]} đi xa" in s.thay_doi(B, kq)[0]["cau"]
            break
    else:
        raise AssertionError("lưới phải có một lịch có ngày đi xa")


def test_naming_an_activity_that_sits_on_another_evening_says_moved_not_added():
    k = v2.xep_v2(B, v2.ThamSoV2(3, kieu_di="can_bang"))
    luu, toi = s.luu_tu_lich(k, None, None), _toi(k)
    # Hướng C: `them_diem` vào tối khác không tự biến thành dời
    kq_add = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(toi[2]), ngay=1, buoi="toi")], **BAT)
    assert kq_add["da_ap"] == [] and kq_add["khung"] == k and kq_add["khong_doi"][0]["ma_luat"] == "da_co_trong_lich"
    assert kq_add["khong_doi"][0]["co_the_doi"] is True
    # `doi_buoi` tường minh vẫn chuyển/đổi chỗ và báo rõ
    kq = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="doi_buoi", ten=_ten(toi[2]), ngay=1, buoi="toi")], **BAT)
    assert _toi(kq["khung"]) == {**toi, 1: toi[2], 2: toi[1]}
    assert s.thay_doi(B, kq)[0]["cau"] == f"Đã chuyển {_ten(toi[2])} sang buổi tối ngày 1. {_ten(toi[1])} chuyển sang buổi tối ngày 2."


def test_edit_reply_says_when_restaurants_of_an_untouched_day_change():
    """Bảng quán TỰ DỰNG (bốn quán quanh một toạ độ, mỗi bữa lấy hai): tối 1 và tối 2 cùng chỗ ⇒ tối 1 lấy A, B; tối 2 lấy C, D. Đổi tối 1 sang một
    mục ở xa ⇒ tối 2 lấy lại A, B dù người dùng không đụng ngày 2 ⇒ có dòng báo; đổi sang một mục cùng chỗ ⇒ quán ngày 2 y nguyên ⇒ không dòng."""
    k = v2.xep_v2(B, v2.ThamSoV2(2, kieu_di="can_bang"))
    luu, toi = s.luu_tu_lich(k, None, None), _toi(k)
    xa, gan = [j for j in TOI if j not in toi.values() and not B.theo_id[j].get("ngay_hoat_dong") and j not in se_models.vi_tri(k)][:2]
    quan = [{"ten": t, "toa": [16.46 + i * 0.001, 107.59], "loai": "quan_an", "nguon": "kho"} for i, t in enumerate("ABCD")]
    f = types.SimpleNamespace(quan_lich=True, quan_bang={d["cum"]: quan for d in B.diem}, quan_trua_kho_truoc=False,
                              quan_toa_do={toi[1]: (16.46, 107.59), toi[2]: (16.46, 107.59), gan: (16.46, 107.59), xa: (16.60, 107.59)})

    def sau(m):
        kq = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(m), ngay=1, buoi="toi")], **BAT)
        assert _toi(kq["khung"]) == {**toi, 1: m}
        return kq["khung"]

    assert lkh.dong_quan_doi(B, k, sau(xa), f) == [{"cau": "Quán ăn gợi ý của ngày 2 cũng đổi theo để các ngày không trùng quán.", "duoc": True}]
    assert lkh.dong_quan_doi(B, k, sau(gan), f) == [] and lkh.dong_quan_doi(B, k, k, f) == []
    assert lkh.dong_quan_doi(B, k, sau(xa), types.SimpleNamespace(quan_lich=False)) == []


def test_ask_first_switch_asks_before_two_evenings_swap_and_only_offers_evenings_that_work():
    """Công tắc `sua_lich_hoi_truoc` (mức 1, cụm buổi tối): gọi tên / thay bằng một mục đang ở tối KHÁC ⇒ lịch đứng yên + câu hỏi kèm MỘT nút; nút mang
    `chon` (đường thẻ chọn, không gọi model) và ra đúng lịch của đường cũ. Hỏi "tối nào" chỉ nêu các tối mà lần đặt thật nhận."""
    HOI = dict(BAT, them_hoi_truoc=True)
    k = v2.xep_v2(B, v2.ThamSoV2(2, kieu_di="can_bang"))
    luu, toi = s.luu_tu_lich(k, None, None), _toi(k)
    x, y = toi[1], toi[2]
    for lenh in ([s.HanhDongToiHoiBo(loai="doi_buoi", ten=_ten(y), ngay=1, buoi="toi")], [s.HanhDongToiHoiBo(loai="thay_diem", ten=_ten(x), ten_moi=_ten(y))]):
        cu = s.ap(B, luu, lenh, **BAT)  # công tắc tắt: hai tối đổi chỗ ngay như trước
        assert _toi(cu["khung"]) == {1: y, 2: x}
        hoi = s.ap(B, luu, lenh, **HOI)
        assert not hoi["da_ap"] and hoi["khung"] == k and hoi["khong_doi"][0]["ma_luat"] == "toi_doi_cho_hoi"
        dong = s.thay_doi(B, hoi)[0]
        assert dong["hoi"] is True and "«" not in dong["cau"] and "lịch chưa đổi gì" in dong["cau"] and _ten(x) in dong["cau"] and _ten(y) in dong["cau"]
        assert [n["nhan"] for n in dong["nut"]] == ["Đổi chỗ hai tối"] and dong["nut"][0]["chon"] == {"cu": x, "moi": y}
        # bấm nút = đường thẻ chọn với lời đồng ý (như `len_ke_hoach.hieu_va_ap` gọi khi công tắc bật)
        doi = s.ap(B, luu, [], sua_chon=dong["nut"][0]["chon"], toi_goi_ten=True, them_hoi_truoc=True, dong_y_doi_toi=True)
        assert _toi(doi["khung"]) == {1: y, 2: x} and _ban_ngay(doi["khung"]) == _ban_ngay(k) and not v2.kiem_khung_v2(B, doi["khung"])
        assert f"{_ten(x)} chuyển sang buổi tối ngày 2." in s.thay_doi(B, doi)[0]["cau"]
    # mục chưa có trong lịch, tối đích có mục: người dùng nêu đúng tối đó ⇒ làm luôn như trước (không hỏi)
    moi = next(j for j in TOI if j not in toi.values() and not B.theo_id[j].get("ngay_hoat_dong") and j not in se_models.vi_tri(k))
    assert _toi(s.ap(B, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(moi), ngay=1, buoi="toi")], **HOI)["khung"]) == {1: moi, 2: y}
    # không nói tối nào: nút chỉ cho tối đặt được; nơi chỉ mở vài tối trong tuần trên lịch chưa có ngày đi ⇒ nói thẳng lý do + nút mở biểu mẫu
    thieu = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(moi), buoi="toi")], **HOI)
    assert [n["gui"] for n in s.thay_doi(B, thieu)[0]["nut"]] == [f"tối ngày {d} đi {_ten(moi)}" for d in (1, 2)]
    theo_thu = next(j for j in TOI if B.theo_id[j].get("ngay_hoat_dong"))
    kq = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(theo_thu), buoi="toi")], **HOI)
    dong = s.thay_doi(B, kq)[0]
    assert kq["khong_doi"][0]["ma_luat"] == "toi_ten_theo_thu" and "chỉ mở tối" in dong["cau"] and "các tối của lịch" in dong["cau"] and "tối ngày 1" not in dong["cau"] and dong["nut"] == [{"nhan": "Mở biểu mẫu để chọn ngày đi", "mo": "bieu_mau"}]
    cu = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten=_ten(theo_thu), buoi="toi")], **BAT)  # công tắc tắt: câu hỏi "ngày nào" + nút mọi ngày như trước
    assert cu["khong_doi"][0]["ma_luat"] == "toi_ten_thieu_ngay" and len(s.thay_doi(B, cu)[0]["nut"]) == 2


def test_a_typed_yes_right_after_the_swap_question_acts_like_the_button_and_an_emptied_session_gets_a_day_note():
    """Lượt trình duyệt cả cụm 23/11/2026: sau câu hỏi "hai tối đổi chỗ?" người dùng GÕ "ừ đổi chỗ đi" ⇒ code đọc lời đồng ý (danh sách đóng, khớp cả
    câu, chỉ ở lượt ngay sau câu hỏi — nhờ câu của nút nằm trong `cau_goi_y`) và trả đúng lựa chọn của nút. Buổi ban ngày để trống ⇒ một ghi chú theo ngày."""
    k = v2.xep_v2(B, v2.ThamSoV2(2, kieu_di="can_bang"))
    luu, toi = s.luu_tu_lich(k, None, None), _toi(k)
    hoi = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="doi_buoi", ten=_ten(toi[2]), ngay=1, buoi="toi")], **BAT, them_hoi_truoc=True)
    nut, goi_y = s.thay_doi(B, hoi)[0]["nut"][0], s.cau_goi_y(B, hoi)
    assert nut["gui"] in goi_y
    for cau in ("ừ đổi chỗ đi", "Ok", "đổi chỗ hai tối nhé", "Đồng ý.", "được, đổi đi", "có"):
        assert s.chon_doi_toi(B, cau, goi_y) == nut["chon"], cau
    for cau in ("không", "thôi không đổi", "có thể thêm Lăng Gia Long không", f"đổi {_ten(toi[1])} sang hoạt động tối khác", "ừ mà thêm chùa Thiên Mụ nữa", "được rồi", ""):
        assert s.chon_doi_toi(B, cau, goi_y) is None, cau
    assert s.chon_doi_toi(B, "đổi đi", goi_y + (f"đổi {_ten(toi[1])} (buổi tối ngày 1) sang hoạt động tối khác",)) is None  # hai câu hỏi tối cùng lượt ⇒ không đoán
    assert s.chon_doi_toi(B, "ừ đổi chỗ đi", ()) is None and s.chon_doi_toi(B, "ok", ("thay A bằng B",)) is None  # không đứng ngay sau câu hỏi đó ⇒ không đoán
    # buổi ban ngày người dùng để trống: không hiện trên thẻ (User 15/11) ⇒ một dòng ghi chú đúng ngày đó
    d, b = next((ng["ngay"], x) for ng in k["ngay"] for x in v2.BUOI_NGAY if len(ng["buoi"][x]) == 1)
    bo = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="bo_diem", ten=_ten(next(g for g in k["ngay"] if g["ngay"] == d)["buoi"][b][0]))], **BAT, them_hoi_truoc=True)
    lich = v2.dung_lich(B, bo["khung"], {j: n for n, j in enumerate(v2.diem_v2(bo["khung"]), start=1)})
    assert [(g["ngay"], g["cau"]) for g in lich["ghi_chu"] if g["ma"] == "buoi_trong"] == [(d, f"Buổi {v2.NHAN_BUOI[b].lower()} ngày {d} để trống — bạn đã bỏ điểm của buổi này.")]
    assert not [g for g in v2.dung_lich(B, k, {j: n for n, j in enumerate(v2.diem_v2(k), start=1)})["ghi_chu"] if g["ma"] == "buoi_trong"]
