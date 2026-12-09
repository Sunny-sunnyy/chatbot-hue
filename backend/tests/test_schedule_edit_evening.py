"""Cờ `sua_lich_buoi_toi` (21/11/2026) — 0 USD. Vì sao: lệnh "dời <điểm ban ngày> sang buổi tối" — khuôn hành động chỉ có sáng / chiều nên model không ghi
được điều người dùng nói: Sonnet để trống buổi ⇒ người dùng thấy "Chưa rõ ngày / buổi" (5 / 9 lượt thật), luna đổi thành "chiều" (2 / 9).
Cờ bật: khuôn + lời dặn nhận "toi"; CODE trả lời thật. File này kiểm phần code (bảng điểm thật, bộ xếp thật); model có điền "toi" hay không là lượt đo có
phí ghi ở report của nhánh."""
import pytest

from llm import full_corpus_prompt as p
from llm import itinerary_v2 as v2
from llm import schedule_edit as s
from llm.schedule_edit import models as se_models
from llm.assistant import AssistantFlags
from llm.generator_openai_full_corpus import SuaLichOutputCHT, SuaLichOutputToi
from test_schedule_edit import B, _lich


def _ban_ngay_va_toi(k):
    """(một điểm CHỈ đi ban ngày đang ở trong lịch, một hoạt động đang ở buổi tối của lịch) — lấy từ bảng thật, không ghi cứng tên."""
    vt = se_models.vi_tri(k)
    ngay = next(j for j in sorted(vt) if "toi" not in B.theo_id[j]["buoi"])
    toi = next(j for ng in k["ngay"] for j in ng["buoi"]["toi"])
    return ngay, toi


def test_flag_defaults_off_and_needs_the_unsupported_action_flag():
    assert AssistantFlags().sua_lich_buoi_toi is False
    with pytest.raises(ValueError, match="sua_lich_buoi_toi needs"):
        AssistantFlags(sua_lich_buoi_toi=True)


def test_only_the_new_schema_and_prompt_know_the_evening_slot():
    """Cờ tắt ⇒ khuôn và lời dặn cũ không đổi (không có "toi"); bản mới chỉ khác đúng dòng `doi_buoi` và giá trị thêm của `buoi`."""
    assert '"toi"' not in SuaLichOutputCHT.model_json_schema().__repr__().replace("'", '"')
    assert '"toi"' in SuaLichOutputToi.model_json_schema().__repr__().replace("'", '"')
    assert "sang / chieu / toi" in p.SUA_LICH_LOI_DAN_TOI and "toi" not in p.SUA_LICH_LOI_DAN_CHT.split("- doi_buoi")[1].split("\n")[0]
    cu, moi = p.SUA_LICH_LOI_DAN_CHT.split("\n"), p.SUA_LICH_LOI_DAN_TOI.split("\n")
    assert len(cu) == len(moi) and [a for a, b in zip(cu, moi) if a != b] == [p._DOI_BUOI_CU.rstrip("\n")]
    with pytest.raises(Exception):
        s.HanhDongCHT(loai="doi_buoi", ten="x", buoi="toi")


def test_moving_a_daytime_place_to_the_evening_is_refused_with_the_real_reason_and_places_it_can_go():
    k, luu = _lich()
    x, _ = _ban_ngay_va_toi(k)
    ten, (ngay_cu, _) = B.theo_id[x]["ten"], se_models.vi_tri(k)[x]
    kq = s.ap(B, luu, [s.HanhDongToi(loai="doi_buoi", ten=ten, ngay=ngay_cu, buoi="toi")])
    assert kq["khung"] == k and not kq["da_ap"]  # lịch không đổi
    kd, = kq["khong_doi"]
    assert (kd["ma_luat"], kd["ly_do"], kd["dich"]) == ("khong_buoi_hop_le", "ban_ngay", [ngay_cu, "toi"])
    # gợi ý = ĐÚNG các chỗ một lần dời thật nhận (thử từng chỗ bằng hành động dời thường)
    duoc = {(n, b) for ng in k["ngay"] for n in [ng["ngay"]] for b in v2.BUOI_NGAY if (n, b) != se_models.vi_tri(k)[x]
            and s.ap(B, luu, [s.HanhDongCHT(loai="doi_buoi", ten=ten, ngay=n, buoi=b)])["da_ap"]}
    assert {(g["ngay"], g["buoi"]) for g in kd["goi_y"]} == duoc
    cau, = [d["cau"] for d in s.thay_doi(B, kq)]
    assert cau.startswith(f"{ten} chưa dời sang buổi tối ngày {ngay_cu} được vì đây là điểm tham quan ban ngày")
    assert ("Dời được sang: " in cau) if duoc else cau.endswith("chỉ đứng được ở chỗ hiện tại.")
    assert "Chưa rõ ngày" not in cau
    # không nói ngày ⇒ lấy ngày điểm đang đứng (như lần dời thường)
    kq2 = s.ap(B, luu, [s.HanhDongToi(loai="doi_buoi", ten=ten, buoi="toi")])
    assert kq2["khong_doi"][0]["dich"] == [ngay_cu, "toi"]


def test_evening_capable_place_and_add_to_evening_get_an_honest_sentence_and_the_plan_is_untouched():
    k, luu = _lich()
    x, t = _ban_ngay_va_toi(k)
    ngay_khac = next(ng["ngay"] for ng in k["ngay"] if t not in ng["buoi"]["toi"])
    kq = s.ap(B, luu, [s.HanhDongToi(loai="doi_buoi", ten=B.theo_id[t]["ten"], ngay=ngay_khac, buoi="toi")])  # hoạt động tối sang tối khác: chưa có phép xếp tay
    assert kq["khung"] == k and kq["khong_doi"] == [{"diem": B.theo_id[t]["ten"], "ma_luat": "toi_chua_xep"}]
    cau = s.thay_doi(B, kq)[0]["cau"]
    assert cau.startswith(f"Mình chưa đặt được {B.theo_id[t]['ten']} vào buổi tối theo ý bạn") and "lịch sẽ tự chọn một hoạt động khác" in cau and "xếp tay" not in cau
    # điểm ban ngày CHƯA có trong lịch, thêm hoặc dời vào buổi tối ⇒ câu nói rõ "buổi tối" + lý do (review 21/11: trước là "không đi được vào buổi đó")
    ngoai = next(d["id"] for d in B.diem if d["id"] not in se_models.vi_tri(k) and "toi" not in d["buoi"] and d["id"] not in {j for ng in k["ngay"] for j in ng["buoi"]["toi"]})
    for loai in ("them_diem", "doi_buoi"):
        kq = s.ap(B, luu, [s.HanhDongToi(loai=loai, ten=B.theo_id[ngoai]["ten"], ngay=1, buoi="toi")])
        assert kq["khung"] == k and kq["khong_doi"] == [{"diem": B.theo_id[ngoai]["ten"], "ma_luat": "ban_ngay_khong_toi"}], loai
        assert s.thay_doi(B, kq)[0]["cau"] == f"{B.theo_id[ngoai]['ten']} không xếp được vào buổi tối vì đây là điểm tham quan ban ngày, còn buổi tối lịch chỉ xếp hoạt động buổi tối."


def test_asking_for_the_evening_slot_a_place_already_has_says_so_without_advice_to_remove_it():
    """Review 21/11: "dời <hoạt động tối> sang tối ngày N" khi nó ĐANG ở tối ngày N ⇒ trước nhận lời khuyên "bỏ hoạt động tối đang có" (chính là nó)."""
    k, luu = _lich()
    _, t = _ban_ngay_va_toi(k)
    ngay = next(ng["ngay"] for ng in k["ngay"] if t in ng["buoi"]["toi"])
    for kw in ({"ngay": ngay}, {}):  # nói đúng ngày, hoặc không nói ngày
        kq = s.ap(B, luu, [s.HanhDongToi(loai="doi_buoi", ten=B.theo_id[t]["ten"], buoi="toi", **kw)])
        assert kq["khung"] == k and [d["cau"] for d in s.thay_doi(B, kq)] == [f"{B.theo_id[t]['ten']} đang ở buổi tối ngày {ngay} rồi."]


def test_replacing_an_evening_activity_no_longer_claims_it_is_not_in_the_plan():
    """Lỗi có sẵn (không cần cờ, khuôn cũ): "thay <hoạt động đang ở buổi tối> bằng …" ⇒ code báo "… không có trong lịch hiện tại" — SAI, nó đang ở buổi tối của
    lịch. Code chưa thay được hoạt động buổi tối ⇒ câu nói thật điều đó; lịch không đổi. Điểm thật sự không có trong lịch vẫn nhận câu cũ."""
    k, luu = _lich()
    _, t = _ban_ngay_va_toi(k)
    khac = next(d["ten"] for d in B.diem if "toi" in d["buoi"] and d["id"] != t and d["id"] not in {j for ng in k["ngay"] for j in ng["buoi"]["toi"]})
    for hd in (s.HanhDong(loai="thay_diem", ten=B.theo_id[t]["ten"], ten_moi=khac), s.HanhDong(loai="thay_diem", ten=B.theo_id[t]["ten"])):
        kq = s.ap(B, luu, [hd])
        cau, = [d["cau"] for d in s.thay_doi(B, kq)]
        assert kq["khung"] == k and not kq.get("the") and "không có trong lịch" not in cau
        assert cau.startswith("Mình chưa thay được hoạt động buổi tối theo ý bạn") and f"Bạn có thể bỏ {B.theo_id[t]['ten']}" in cau
    ngoai = next(d for d in B.diem if d["id"] not in se_models.vi_tri(k) and d["id"] not in {j for ng in k["ngay"] for j in ng["buoi"]["toi"]})
    kq = s.ap(B, luu, [s.HanhDong(loai="thay_diem", ten=ngoai["ten"], ten_moi=khac)])
    assert s.thay_doi(B, kq)[0]["cau"] == f"{ngoai['ten']} không có trong lịch hiện tại."


def test_daytime_moves_behave_exactly_as_before_with_the_new_schema():
    """Bất biến: hành động sáng / chiều qua khuôn mới cho đúng kết quả như qua khuôn cũ (mọi điểm × mọi chỗ của một lịch 3 ngày)."""
    k, luu = _lich()
    for x in sorted(se_models.vi_tri(k)):
        for ng in k["ngay"]:
            for b in v2.BUOI_NGAY:
                kw = dict(loai="doi_buoi", ten=B.theo_id[x]["ten"], ngay=ng["ngay"], buoi=b)
                assert s.ap(B, luu, [s.HanhDongToi(**kw)]) == s.ap(B, luu, [s.HanhDongCHT(**kw)]), kw


def test_adding_a_daytime_place_already_in_the_plan_to_an_evening_is_answered_about_the_evening():
    """Lượt người dùng mô phỏng 22/11 (hai lượt liền): "thêm Đại Nội về đêm vô tối ngày 1" — bảng điểm không có hoạt động tối nào tên đó, bước hiểu ý điền
    tên điểm BAN NGÀY đang có trong lịch ⇒ trợ lý trả "… đã có trong lịch." (đúng chữ, sai việc: người dùng xin một buổi TỐI). Nay lệnh thêm xin buổi tối
    đi tới nhánh buổi tối và nhận câu nói thật về buổi tối; lệnh thêm không xin buổi tối giữ câu cũ."""
    k, luu = _lich()
    x, _ = _ban_ngay_va_toi(k)
    ten = B.theo_id[x]["ten"]
    cac_ngay = [ng["ngay"] for ng in k["ngay"]]
    assert len(cac_ngay) >= 2
    for ngay in cac_ngay:  # tối của ngày điểm đang đứng LẪN tối của ngày khác: đều là câu về buổi tối
        kq = s.ap(B, luu, [s.HanhDongToi(loai="them_diem", ten=ten, ngay=ngay, buoi="toi")])
        assert kq["khung"] == k and kq["khong_doi"] == [{"diem": ten, "ma_luat": "ban_ngay_khong_toi"}], ngay
        assert s.thay_doi(B, kq)[0]["cau"] == f"{ten} không xếp được vào buổi tối vì đây là điểm tham quan ban ngày, còn buổi tối lịch chỉ xếp hoạt động buổi tối."
    ngay_x, buoi_x = se_models.vi_tri(k)[x]
    for ngay_t, buoi in ((1, None), (ngay_x, buoi_x)):  # đối chứng: không xin buổi tối / trùng slot đang đứng ⇒ vẫn "đã có trong lịch"
        kq = s.ap(B, luu, [s.HanhDongToi(loai="them_diem", ten=ten, ngay=ngay_t, buoi=buoi)])
        assert kq["khung"] == k and kq["khong_doi"][0]["ma_luat"] == "da_co_trong_lich", buoi


def test_replacing_evening_activity_with_unknown_same_daytime_or_ambiguous_name():
    """Lỗi 25/11: thay hoạt động tối bằng tên lạ / điểm ban ngày / chính nó / tên mơ hồ khi `toi_goi_ten` bật."""
    k, luu = _lich()
    x, t = _ban_ngay_va_toi(k)
    ngay_t = se_models.ngay_toi(k)[t][0]
    ten_t = B.theo_id[t]["ten"]
    kw = dict(them_khong_the=True, bo_toi_hoi_lai=True, toi_goi_ten=True, them_hoi_truoc=True)

    # 1. Tên mới không có trong bảng ⇒ `ngoai_bang` nguyên tên mới
    kq_la = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="thay_diem", ten=ten_t, ten_moi="QUÁN CÀ PHÊ SAO HOẢ")], **kw)
    assert kq_la["khung"] == k and kq_la["khong_doi"] == [{"diem": "QUÁN CÀ PHÊ SAO HOẢ", "ma_luat": "ngoai_bang"}]
    assert s.thay_doi(B, kq_la)[0]["cau"] == "“QUÁN CÀ PHÊ SAO HOẢ” chưa có trong danh sách điểm của lịch."

    # 2. Tên mới là điểm chỉ đi ban ngày ⇒ `toi_ten_ban_ngay`
    kq_ngay = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="thay_diem", ten=ten_t, ten_moi=B.theo_id[x]["ten"])], **kw)
    assert kq_ngay["khung"] == k and kq_ngay["khong_doi"] == [{"diem": B.theo_id[x]["ten"], "ma_luat": "toi_ten_ban_ngay"}]

    # 3. Tên mới là chính hoạt động đang ở tối đó ⇒ `toi_dang_o` kèm ngày thật
    kq_cung = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="thay_diem", ten=ten_t, ten_moi=ten_t)], **kw)
    assert kq_cung["khung"] == k and kq_cung["khong_doi"] == [{"diem": ten_t, "ma_luat": "toi_dang_o", "ngay": ngay_t}]
    assert s.thay_doi(B, kq_cung)[0]["cau"] == f"{ten_t} đang ở buổi tối ngày {ngay_t} rồi."

    # 4. Tên mới mơ hồ ("phố") ⇒ `ten_mo_ho` và nút giữ nguyên `ten_cu` (điểm bị thay)
    kq_mh = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="thay_diem", ten=ten_t, ten_moi="phố")], **kw)
    assert kq_mh["khung"] == k and kq_mh["khong_doi"][0]["ma_luat"] == "ten_mo_ho"
    nut = s.thay_doi(B, kq_mh)[0]["nut"]
    assert nut and all(n["gui"] == f"thay {ten_t} bằng {n['nhan']}" for n in nut)


def test_replacing_daytime_place_with_ambiguous_ten_moi_asks_ten_mo_ho_keeping_old_place():
    """`thay_diem` ban ngày với `ten_moi` mơ hồ ("thay Chùa Thiên Mụ bằng lăng") ⇒ hỏi `ten_mo_ho`, nút giữ nguyên điểm bị thay."""
    k, luu = _lich()
    vt = se_models.vi_tri(k)
    cu = next(j for j in sorted(vt) if not B.theo_id[j]["ten"].startswith("Lăng "))
    ten_cu = B.theo_id[cu]["ten"]
    kq = s.ap(B, luu, [s.HanhDong(loai="thay_diem", ten=ten_cu, ten_moi="lăng")], them_hoi_truoc=True)
    assert kq["khung"] == k and kq["khong_doi"][0]["ma_luat"] == "ten_mo_ho"
    dong = s.thay_doi(B, kq)[0]
    assert dong["hoi"] is True and dong["nut"]
    assert all(n["gui"] == f"thay {ten_cu} bằng {n['nhan']}" for n in dong["nut"])
    # bấm một nút ⇒ thay đúng `cu` bằng ứng viên đã chọn
    chon = dong["nut"][0]["nhan"]
    sau = s.ap(B, luu, [s.HanhDong(loai="thay_diem", ten=ten_cu, ten_moi=chon)], them_hoi_truoc=True)
    assert sau["da_ap"] and cu not in se_models.vi_tri(sau["khung"])
