"""Cờ `sua_lich_doi_cho_ngay` (20/11) — "đổi chỗ ngày 1 với ngày 2": hàm đọc câu (danh sách cho phép) + hàm hoán đổi hai ngày qua đường xếp-rồi-kiểm.
Hàm thuần trên bảng lịch thật (private, như `test_schedule_edit`); không model, không mạng. KHÔNG phải bằng chứng trên lượt thật qua giao diện."""
import copy

import pytest

from llm import itinerary_v2 as v2
from llm import schedule_edit as s
from llm.schedule_edit import models as se_models
from test_portal_routes import flags_from

B = flags_from(lich_trinh_bieu_mau=True, len_ke_hoach_v2=True).bang_lich_v2
K3 = v2.xep_v2(B, v2.ThamSoV2(3, kieu_di="can_bang", so_thich=("di_tich",)))
LUU3 = s.luu_tu_lich(K3, None, None)


@pytest.mark.parametrize("cau, so_ngay, mong", [
    ("đổi chỗ ngày 1 với ngày 2", 3, (1, 2)),
    ("Đổi chỗ ngày 3 và ngày 1 giúp mình nhé", 3, (1, 3)),
    ("hoán đổi ngày đầu với ngày cuối", 4, (1, 4)),
    ("đảo ngày 2 với ngày thứ ba cho mình", 3, (2, 3)),
    ("đổi chỗ hai ngày cho nhau", 2, (1, 2)),
    ("đổi chỗ ngày 1 với ngày 2 được không", 3, (1, 2)),   # "được không" cuối câu là lời nhờ, không phải phủ định
])
def test_reads_a_plain_request_to_swap_two_days(cau, so_ngay, mong):
    assert s.cap_ngay_doi_cho(cau, so_ngay) == mong


@pytest.mark.parametrize("cau, so_ngay", [
    ("đổi chỗ Đại Nội ngày 1 với lăng Tự Đức ngày 2", 3),     # đổi chỗ hai ĐIỂM
    ("đổi chỗ ngày 1 với ngày 2 và bỏ chùa Thiên Mụ", 3),      # kèm ý khác
    ("gộp ngày 1 với ngày 2", 3),                              # gộp, không phải đổi chỗ
    ("đổi chỗ buổi sáng ngày 1 với buổi chiều ngày 2", 3),     # đổi BUỔI
    ("đổi chỗ ngày 1 với ngày 4", 3),                          # ngày ngoài lịch
    ("đổi chỗ ngày 2 với ngày 2", 3),
    ("đổi chỗ hai ngày cho nhau", 3),                          # lịch 3 ngày: không biết hai ngày nào
    ("đổi ngày đi sang ngày 2 tháng 12", 3),
    ("đổi chỗ ở ngày 1 sang gần sông", 3),
    ("ngày 1 với ngày 2 ngày nào đi nhiều hơn", 3),
    ("không đổi chỗ ngày 1 với ngày 2", 3),                    # review E 20/11: câu PHỦ ĐỊNH không phải lệnh đổi
    ("đừng đổi chỗ ngày 1 với ngày 2 nhé", 3),
    ("", 3),
])
def test_anything_else_is_left_to_the_fixed_not_done_line(cau, so_ngay):
    assert s.cap_ngay_doi_cho(cau, so_ngay) is None


def test_swap_puts_each_daytime_stop_on_the_other_day_same_slot_and_twice_restores():
    kq = s.doi_cho_ngay(B, LUU3, 1, 3)
    assert [a["loai"] for a in kq["da_ap"]] == ["doi_cho_ngay"] and not kq["khong_doi"] and not v2.kiem_khung_v2(B, kq["khung"])
    cu, moi = se_models.vi_tri(K3), se_models.vi_tri(kq["khung"])
    doi = {1: 3, 3: 1}
    assert moi == {j: (doi.get(n, n), b) for j, (n, b) in cu.items()}
    assert se_models.vi_tri(LUU3["khung"]) == cu  # bản lưu truyền vào không bị sửa tại chỗ
    lai = s.doi_cho_ngay(B, kq["luu"], 1, 3)
    assert se_models.vi_tri(lai["khung"]) == cu
    dong = s.thay_doi(B, kq)
    assert dong == [{"cau": "Đã đổi chỗ các điểm buổi sáng và chiều của ngày 1 với ngày 3; hoạt động buổi tối giữ theo từng ngày.", "duoc": True}]
    toi = lambda k: {ng["ngay"]: ng["buoi"]["toi"] for ng in k["ngay"]}  # noqa: E731
    assert toi(kq["khung"]) == toi(K3)  # buổi tối không đi theo phần đổi chỗ ⇒ không có dòng "xếp lại thêm"


def test_blocked_swap_keeps_the_saved_plan_and_says_why(monkeypatch):
    monkeypatch.setattr(v2, "kiem_khung_v2", lambda bang, khung: ["cum_xa"])  # dựng điều kiện: bộ kiểm báo điểm khu xa rơi vào ngày 1
    kq = s.doi_cho_ngay(B, LUU3, 1, 2)
    assert not kq["da_ap"] and kq["khung"] == LUU3["khung"] and kq["luu"]["khung"] == LUU3["khung"]
    assert s.thay_doi(B, kq) == [{"cau": "Chưa đổi chỗ ngày 1 với ngày 2 được vì ngày 1 sẽ có điểm ở khu xa trung tâm, mà lịch không xếp khu xa vào ngày đầu "
                                         "— lịch giữ nguyên.", "duoc": False}]


def test_real_blocked_case_far_cluster_on_day_one():
    """Ca thật (không dựng): lịch 3 ngày mà đổi ngày 1 với ngày có điểm khu xa ⇒ bị chặn, lịch giữ nguyên."""
    for kieu, st in (("kham_pha", ()), ("can_bang", ()), ("kham_pha", ("thien_nhien",)), ("can_bang", ("thien_nhien",))):
        k = v2.xep_v2(B, v2.ThamSoV2(3, kieu_di=kieu, so_thich=st))
        luu = s.luu_tu_lich(k, None, None)
        for b in (2, 3):
            kq = s.doi_cho_ngay(B, luu, 1, b)
            if not kq["da_ap"]:
                assert kq["khong_doi"][0]["ly_do"] == "xa_ngay_dau" and kq["khung"] == luu["khung"]
                return
    pytest.skip("bảng lịch hiện tại không còn ca khu xa bị chặn trong bốn kiểu lịch thử")


def test_extra_rearrangement_by_the_scheduler_is_reported():
    kq = s.doi_cho_ngay(B, LUU3, 1, 2)
    kq["da_ap"][0]["xep_them"] = {"doi_cho": [], "ra": [], "vao": [next(iter(se_models.vi_tri(K3)))]}
    assert any(d["cau"].startswith("Ngoài phần đổi chỗ, lịch xếp lại thêm: thêm ") for d in s.thay_doi(B, kq))


# ---------- Nối vào luồng sửa lịch (`len_ke_hoach.hieu_va_ap`): model giả chỉ để DỰNG điều kiện "model đã nhận là câu sửa" ----------
def _luot_sua(cau, ra, **co):
    import asyncio

    from llm import planning_service as lkh
    from llm.assistant import AnswerTrace
    f = flags_from(lich_trinh_bieu_mau=True, len_ke_hoach_v2=True, sua_lich_v2=True, sua_lich_chua_ho_tro=True, **co)
    k = v2.xep_v2(f.bang_lich_v2, v2.ThamSoV2(3, kieu_di="can_bang", so_thich=("di_tich",)))
    tr = AnswerTrace()
    tr.lich_luu, tr.sua_chon = s.luu_tu_lich(k, None, None), None

    class Gen:
        async def hieu_sua(self, prompt, call_log, **kw):
            return list(ra)
    return f, k, asyncio.run(lkh.hieu_va_ap(cau, Gen(), tr, f))


CHT = [s.HanhDongCHT(loai="chua_ho_tro")]


def test_flag_on_swaps_for_a_plain_request_and_flag_off_keeps_the_not_done_line():
    f, k, kq = _luot_sua("Đổi chỗ ngày 1 với ngày 3", CHT, sua_lich_doi_cho_ngay=True)
    cau = [d["cau"] for d in s.thay_doi(f.bang_lich_v2, kq)]
    assert cau[0].startswith("Đã đổi chỗ các điểm buổi sáng và chiều của ngày 1 với ngày 3") and s.CAU_VIEC_KHAC not in cau
    assert se_models.vi_tri(kq["khung"]) != se_models.vi_tri(k) and not v2.kiem_khung_v2(f.bang_lich_v2, kq["khung"])
    f, k, kq = _luot_sua("Đổi chỗ ngày 1 với ngày 3", CHT)  # cờ tắt ⇒ đúng như hôm nay
    assert kq["khung"] == k and [d["cau"] for d in s.thay_doi(f.bang_lich_v2, kq)] == [s.CAU_VIEC_KHAC]


@pytest.mark.parametrize("cau, ra", [
    ("Gộp ngày 1 với ngày 2", CHT),                                                                       # không phải đổi chỗ ⇒ "Chưa làm"
    ("Đổi chỗ ngày 1 với ngày 2, và đổi sang kiểu đi nhẹ nhàng", [s.HanhDong(loai="doi_tham_so", kieu_di="nhe_nhang")]),  # lượt có ý khác đã áp
])
def test_flag_on_leaves_other_day_requests_and_mixed_turns_as_before(cau, ra):
    f, k, kq = _luot_sua(cau, ra, sua_lich_doi_cho_ngay=True)
    cau_bao = [d["cau"] for d in s.thay_doi(f.bang_lich_v2, kq)]
    assert s.CAU_VIEC_KHAC in cau_bao and not any(c.startswith("Đã đổi chỗ các điểm") for c in cau_bao)


# ---------- Tin vừa nhờ đổi chỗ hai ngày vừa HỎI (22/11; lượt đo 21/11 ra hai dòng "Chưa làm", dòng đầu nói sai là không đổi chỗ ngày được) ----------
@pytest.mark.parametrize("cau, so_ngay, mong", [
    ("đổi chỗ ngày 1 với ngày 2, mà vé vào Đại Nội bao nhiêu?", 2, (1, 2)),          # tin của lượt đo
    ("Hoán đổi ngày đầu với ngày cuối à mà Đại Nội mở cửa mấy giờ", 3, (1, 3)),       # không dấu phẩy, từ nối
    ("Đổi chỗ ngày 1 với ngày 2 được không? Cho mình hỏi vé lăng Tự Đức bao nhiêu", 3, (1, 2)),
    ("vé vào Đại Nội bao nhiêu, đổi chỗ hai ngày cho nhau nhé", 2, (1, 2)),            # câu hỏi đứng trước
])
def test_reads_the_swap_clause_when_the_message_also_asks_a_question(cau, so_ngay, mong):
    assert s.cap_ngay_doi_cho(cau, so_ngay) is None and s.cap_ngay_doi_cho_kem_hoi(cau, so_ngay) == mong


@pytest.mark.parametrize("cau, so_ngay", [
    ("đổi chỗ ngày 1 với ngày 2", 3),                                                 # một vế: việc của `cap_ngay_doi_cho`
    ("đừng đổi chỗ ngày 1 với ngày 2, mà vé vào Đại Nội bao nhiêu?", 3),              # phủ định
    ("đổi chỗ ngày 1 với ngày 2, bỏ chùa Thiên Mụ, mà vé bao nhiêu?", 3),             # vế khác còn ý sửa
    ("đổi chỗ ngày 1 với ngày 2, mà ngày 3 có mưa không?", 3),                        # vế hỏi nhắc một ngày của lịch
    ("đổi chỗ ngày 1 với ngày 2, gộp ngày 3 vào ngày 2, vé bao nhiêu?", 3),           # hai việc về ngày
    ("đổi chỗ ngày 1 với ngày 2, rồi đổi chỗ ngày 2 với ngày 3, vé bao nhiêu?", 3),   # hai vế đều đọc được cặp
    ("đổi chỗ ngày 1 với ngày 4, mà vé bao nhiêu?", 3),                               # ngày ngoài lịch
    # review B 22/11 (F1): vế còn lại là lời RÚT LẠI / phủ định ⇒ không được đổi chỗ
    ("đổi chỗ ngày 1 với ngày 2, à mà thôi, vé Đại Nội bao nhiêu?", 3),
    ("đổi chỗ ngày 1 với ngày 2. Thôi khỏi, cho mình hỏi vé bao nhiêu?", 3),
    ("đổi chỗ ngày 1 với ngày 2, không cần nữa, cho hỏi vé bao nhiêu", 3),
    ("đổi chỗ ngày 1 với ngày 2, à nhầm, vé Đại Nội bao nhiêu?", 3),
    ("đổi chỗ ngày 1 với ngày 2, mà khoan đã, Đại Nội mở cửa mấy giờ?", 3),
    ("đừng, đổi chỗ ngày 1 với ngày 2, vé bao nhiêu?", 3),
    ("đổi chỗ ngày 1 với ngày 2, huỷ đi, vé bao nhiêu?", 3),
    # review B 22/11 (F2): vế hỏi nhắc một ngày của lịch bằng chữ "hôm"
    ("đổi chỗ ngày 1 với ngày 2, mà hôm đầu có mưa không?", 3),
    ("đổi chỗ ngày 1 với ngày 2, mà buổi tối hôm thứ hai có gì chơi?", 3),
])
def test_swap_clause_reader_refuses_anything_that_is_not_one_plain_swap_plus_questions(cau, so_ngay):
    assert s.cap_ngay_doi_cho_kem_hoi(cau, so_ngay) is None


# Soát khác hãng 22/11 (GPT-6.2 Sol #8): "à không" đứng riêng một vế vẫn đọc ra cặp ngày ⇒ lịch đổi trái ý. Đếm rộng cùng ngày: 68 / 153 tin có lời rút
# lại lọt qua danh sách chữ cấm ⇒ đổi sang DANH SÁCH CHO PHÉP: vế nào không phải vế đổi chỗ thì phải là một CÂU HỎI.
@pytest.mark.parametrize("rut", [
    "à không",                                                                          # tin của GPT-6.2 Sol
    "không", "ờ không", "à ko", "hông", "à không đâu", "không nha", "không sao", "à chưa", "chưa cần", "tạm thời chưa",      # phủ định trần
    "để sau", "để sau đi", "lát nữa", "tí nữa tính", "từ từ đã", "chờ đã", "đợi chút", "gượm đã",                            # hoãn
    "dừng lại", "ngưng", "hoãn", "rút lại", "cancel", "stop",                                                                # dừng
    "để như cũ", "y như cũ nhé", "kệ đi", "mình đùa đấy", "à sai", "gõ sai rồi", "nghĩ lại rồi", "có lẽ chưa", "có lẽ không", "không biết nữa", "cho mình để sau nhé", "giúp mình giữ y vậy", "để như cũ giúp mình", "giúp mình để sau", "mình đổi ý rồi",  # đổi ý
])
def test_swap_is_not_applied_when_another_clause_is_not_a_question(rut):
    for cau in (f"Đổi chỗ ngày 1 với ngày 2, {rut}, vé vào Đại Nội bao nhiêu?", f"đổi chỗ ngày 1 với ngày 2 {rut}, vé vào Đại Nội bao nhiêu?",
                f"đổi chỗ ngày 1 với ngày 2. {rut.capitalize()}. Vé vào Đại Nội bao nhiêu?"):
        assert s.cap_ngay_doi_cho_kem_hoi(cau, 2) is None, cau


@pytest.mark.parametrize("hoi", [
    "Đại Nội có mở cửa buổi tối không?", "lăng Tự Đức có xa không?", "vé đã gồm thuyền chưa?", "xe buýt dừng ở đâu?", "quán nào không cay?",
    "giờ mở cửa Đại Nội?", "gợi ý giúp mình quán bún bò?", "đi Đại Nội có phải chờ lâu không ạ", "mình muốn hỏi vé lăng Minh Mạng",
    "không biết vé Đại Nội bao nhiêu nhỉ?", "chưa rõ lăng Tự Đức mở cửa mấy giờ",
    "gợi ý giúp mình quán bún bò", "tư vấn chỗ ăn tối gần Đại Nội nhé", "cho mình biết giờ mở cửa lăng Tự Đức", "chỉ giúp mình đường ra chợ Đông Ba",  # lời nhờ, không từ hỏi, không dấu "?"
    "cho mình xin giá vé Đại Nội", "chỉ mình đường đi lăng Tự Đức", "kể mình nghe về chùa Thiên Mụ", "tiện thể xem giúp thời tiết mai",  # bộ thử của phiên B
])
def test_swap_is_still_read_next_to_ordinary_questions(hoi):
    assert s.cap_ngay_doi_cho_kem_hoi(f"đổi chỗ ngày 1 với ngày 2, {hoi}", 2) == (1, 2)


def test_swap_plus_question_swaps_the_days_and_says_the_question_is_unanswered():
    ra = CHT + [s.HanhDongHoi(loai="hoi_them")]
    cau = "Đổi chỗ ngày 1 với ngày 3, mà vé vào Đại Nội bao nhiêu?"
    f, k, kq = _luot_sua(cau, ra, sua_lich_doi_cho_ngay=True, sua_lich_kem_hoi=True)
    bao = [d["cau"] for d in s.thay_doi(f.bang_lich_v2, kq)]
    assert bao[0].startswith("Đã đổi chỗ các điểm buổi sáng và chiều của ngày 1 với ngày 3") and s.CAU_VIEC_KHAC not in bao
    assert sum(c.startswith("Chưa làm: phần câu hỏi") for c in bao) == 1  # nói thật: câu hỏi chưa được trả lời
    assert se_models.vi_tri(kq["khung"]) != se_models.vi_tri(k) and not v2.kiem_khung_v2(f.bang_lich_v2, kq["khung"])
    # model KHÔNG báo có câu hỏi (chỉ "chưa hỗ trợ") ⇒ đúng như trước: dòng "Chưa làm" cố định, lịch giữ nguyên
    f, k, kq = _luot_sua(cau, CHT, sua_lich_doi_cho_ngay=True, sua_lich_kem_hoi=True)
    assert kq["khung"] == k and s.CAU_VIEC_KHAC in [d["cau"] for d in s.thay_doi(f.bang_lich_v2, kq)]
