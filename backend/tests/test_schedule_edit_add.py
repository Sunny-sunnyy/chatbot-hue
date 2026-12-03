"""Cờ `sua_lich_them_khong_the` (21/11/2026) — 0 USD, không gọi model. Vì sao: người dùng mô phỏng (vai sửa lịch, cả hai model) nhờ "thêm X" ⇒ code tự
thế chỗ một điểm đang có ⇒ người dùng xin trả lại ⇒ code thế chỗ điểm kia (5 / 8 lượt sửa lịch của lượt mốc). Cờ bật: lệnh THÊM không bao giờ làm mất
một điểm đang có — lịch giữ nguyên, code nói điểm nào thay được; lệnh thêm bị luật xếp chặn ⇒ lý do + chỗ làm được. File này kiểm phần code trên bảng
điểm thật và bộ áp thật; người dùng thật có nhắn theo câu gợi ý hay không, và lần hiểu ý có hiểu câu đó không, là lượt đo ghi ở report của nhánh."""
import asyncio

import pytest

from llm import planning_service as lkh
from llm import itinerary_v2 as v2
from llm import schedule_edit as s
from llm.schedule_edit import models as se_models
from llm.assistant import AnswerTrace, AssistantFlags
from test_portal_routes import flags_from
from test_schedule_edit import B, _lich

NGAY_DIEM = [i for i, d in B.theo_id.items() if set(d["buoi"]) & set(v2.BUOI_NGAY)]


def _them(luu, i, ngay=None, buoi=None, **kw):
    return s.ap(B, luu, [s.HanhDong(loai="them_diem", ten=B.theo_id[i]["ten"], ngay=ngay, buoi=buoi)], **kw)


def _moi_lenh(n=2, so_thich=("di_tich",)):
    """Mọi lệnh "thêm X vào <buổi> ngày <n>" + "thêm X" (không nói chỗ) trên một lịch mẫu."""
    k, luu = _lich(n, so_thich=so_thich)
    vt = se_models.vi_tri(k)
    for i in NGAY_DIEM:
        if i in vt:
            continue
        yield k, luu, i, None, None
        for ng in range(1, n + 1):
            for b in v2.BUOI_NGAY:
                if b in B.theo_id[i]["buoi"]:
                    yield k, luu, i, ng, b


def test_flag_defaults_off_and_needs_the_edit_flag():
    assert AssistantFlags().sua_lich_them_khong_the is False
    with pytest.raises(ValueError, match="sua_lich_them_khong_the needs"):
        AssistantFlags(sua_lich_them_khong_the=True)


def test_add_never_removes_a_point_and_every_suggestion_really_works():
    """Quét mọi lệnh thêm trên hai lịch mẫu. Cờ tắt: có ca tự thế chỗ (hành vi cũ, để chắc phép quét chạm đúng chỗ). Cờ bật: 0 ca làm mất điểm; ca thêm
    thẳng được thì y như cờ tắt; ca cũ tự thế chỗ ⇒ lịch giữ nguyên + ít nhất một cách; MỌI cách được nêu đều làm được khi áp đúng lệnh đó."""
    n_the = n_them = n_chan = n_cach = 0
    for so_thich in (("di_tich",), ()):
        for k, luu, i, ng, b in _moi_lenh(2, so_thich):
            cu, moi = _them(luu, i, ng, b), _them(luu, i, ng, b, them_khong_the=True)
            the_cu = bool(cu["da_ap"] and cu["da_ap"][0].get("the_cho"))
            if cu["da_ap"] and not the_cu:  # thêm thẳng, không mất gì ⇒ cờ không đổi gì
                n_them += 1
                assert moi == cu
                continue
            assert not moi["da_ap"] and moi["khung"] == k and len(moi["khong_doi"]) == 1  # không áp, lịch giữ nguyên, đúng một dòng
            kd = moi["khong_doi"][0]
            cau = s.thay_doi(B, moi)[0]
            assert cau["duoc"] is False and cau["cau"].startswith(f"Chưa làm: thêm {B.theo_id[i]['ten']}")
            if the_cu:
                n_the += 1
                assert kd["ma_luat"] == "them_can_thay" and 1 <= len(kd["cach"]) <= 2 and all(g["thay"] is not None for g in kd["cach"])
                assert "Muốn đổi, bạn nhắn đủ câu: thay " in cau["cau"]
            else:
                n_chan += 1
                assert kd["ma_luat"] == "them_bi_chan" and len(kd["cach"]) <= 2
                assert ("Làm được, bạn nhắn đủ câu: " in cau["cau"]) == bool(kd["cach"]) and ("không còn chỗ nào" in cau["cau"]) == (not kd["cach"])
            if ng is None:  # không nói chỗ ⇒ câu không được gán lý do riêng của một buổi (lý do đó chỉ là của chỗ thử sau cùng)
                assert kd["ly_do"] is None and not any(v in cau["cau"] for v in s.CAU_LY_DO.values())
            if len(kd["cach"]) == 2 and ng is not None:  # cách cùng ngày được xin đứng trước cách ở ngày khác
                assert (kd["cach"][0]["ngay"] != ng) <= (kd["cach"][1]["ngay"] != ng)
            for g in kd["cach"]:  # mỗi cách = một lệnh người dùng nhắn lại ⇒ áp thật phải làm được, và X vào đúng buổi được nêu
                n_cach += 1
                if g["thay"] is None:
                    sau = _them(luu, i, g["ngay"], g["buoi"], them_khong_the=True)
                else:
                    assert B.theo_id[g["thay"]]["ten"] in cau["cau"]
                    sau = s.ap(B, luu, [s.HanhDong(loai="thay_diem", ten=B.theo_id[g["thay"]]["ten"], ten_moi=B.theo_id[i]["ten"])], them_khong_the=True)
                assert sau["da_ap"] and se_models.vi_tri(sau["khung"])[i] == (g["ngay"], g["buoi"]) and v2.kiem_khung_v2(B, sau["khung"]) == []
                assert not any(a.get("the_cho") for a in sau["da_ap"])
    assert n_the > 50 and n_chan > 50 and n_cach > 50  # phép quét thật sự chạm cả hai nhánh mới


def test_named_slot_line_says_what_is_there_and_who_can_be_swapped():
    """Một ca cụ thể: buổi được nói rõ ⇒ câu nêu buổi đó đang có gì + đúng câu để nhắn."""
    for k, luu, i, ng, b in _moi_lenh(2):
        if ng is None:
            continue
        cu = _them(luu, i, ng, b)
        if cu["da_ap"] and cu["da_ap"][0].get("the_cho"):
            break
    moi = _them(luu, i, ng, b, them_khong_the=True)
    x, cau = B.theo_id[i]["ten"], s.thay_doi(B, moi)[0]["cau"]
    dang_co = [B.theo_id[j]["ten"] for j, v in se_models.vi_tri(k).items() if v == (ng, b)]
    y = B.theo_id[moi["khong_doi"][0]["cach"][0]["thay"]]["ten"]
    ly_do = moi["khong_doi"][0]["ly_do"]
    vi = f"thêm vào đó thì {s.CAU_LY_DO[ly_do]}" if ly_do else "không xếp thêm được một điểm nữa"
    assert cau.startswith(f"Chưa làm: thêm {x} — buổi {s.NHAN_BUOI[b]} ngày {ng} đang có {' và '.join(dang_co)}; {vi}. Muốn đổi, bạn nhắn đủ câu: thay {y} bằng {x}")
    assert y in dang_co


def test_add_after_a_removal_in_the_same_message_is_judged_on_the_new_itinerary():
    """"Bỏ A, thêm B": lệnh thêm được xét trên lịch SAU khi bỏ — có chỗ thì thêm thật (không dòng "chưa làm"), và A không quay lại."""
    k, luu = _lich(2)
    vt = se_models.vi_tri(k)
    for a in sorted(vt):
        for i in NGAY_DIEM:
            if i in vt:
                continue
            kq = s.ap(B, luu, [s.HanhDong(loai="bo_diem", ten=B.theo_id[a]["ten"]),
                               s.HanhDong(loai="them_diem", ten=B.theo_id[i]["ten"], ngay=vt[a][0], buoi=vt[a][1])], them_khong_the=True)
            if len(kq["da_ap"]) == 2:
                sau = se_models.vi_tri(kq["khung"])
                assert a not in sau and sau[i] == vt[a] and not kq["khong_doi"] and not kq["da_ap"][1].get("the_cho")
                return
    raise AssertionError("không tìm được ca bỏ rồi thêm thẳng")


def test_replace_blocked_by_the_rules_gives_the_reason_and_ways_that_work():
    """Cùng cờ: lệnh THAY bị luật xếp chặn (người dùng chọn thay một điểm khác điểm được gợi ý). Cờ tắt: câu chung như cũ. Cờ bật: lý do cụ thể hoặc ít nhất
    câu mở đầu "Chưa làm: thay Y bằng X", lịch giữ nguyên, và mọi cách nêu ra đều làm được. Lệnh thay làm được thì hai cờ cho cùng kết quả."""
    k, luu = _lich(2)
    vt = se_models.vi_tri(k)
    n_chan = n_duoc = 0
    for y in sorted(vt):
        for i in NGAY_DIEM:
            if i in vt or vt[y][1] not in B.theo_id[i]["buoi"]:
                continue
            hd = [s.HanhDong(loai="thay_diem", ten=B.theo_id[y]["ten"], ten_moi=B.theo_id[i]["ten"])]
            cu, moi = s.ap(B, luu, hd), s.ap(B, luu, hd, them_khong_the=True)
            if cu["da_ap"]:
                n_duoc += 1
                assert moi == cu
                continue
            n_chan += 1
            assert cu["khong_doi"][0]["ma_luat"] == "khong_hop_luat" and "phạm luật xếp" in s.thay_doi(B, cu)[0]["cau"]
            kd, cau = moi["khong_doi"][0], s.thay_doi(B, moi)[0]["cau"]
            assert not moi["da_ap"] and moi["khung"] == k and kd["ma_luat"] == "thay_bi_chan"
            assert cau.startswith(f"Chưa làm: thay {B.theo_id[y]['ten']} bằng {B.theo_id[i]['ten']} — vì ")
            for g in kd["cach"]:
                sau = (s.ap(B, luu, [s.HanhDong(loai="them_diem", ten=B.theo_id[i]["ten"], ngay=g["ngay"], buoi=g["buoi"])], them_khong_the=True) if g["thay"] is None
                       else s.ap(B, luu, [s.HanhDong(loai="thay_diem", ten=B.theo_id[g["thay"]]["ten"], ten_moi=B.theo_id[i]["ten"])], them_khong_the=True))
                assert g["thay"] != y and sau["da_ap"] and se_models.vi_tri(sau["khung"])[i] == (g["ngay"], g["buoi"])
    assert n_chan > 10 and n_duoc > 10


def _chay(ra, flags):
    k, luu = _lich(2)

    class Gen:
        async def hieu_sua(self, prompt, call_log, **kw):
            return list(ra(k))

    tr = AnswerTrace(history=(("Lên kế hoạch tham quan Huế", "(lịch)"),))
    tr.lich_luu, tr.sua_chon = luu, None
    return k, asyncio.run(lkh.hieu_va_ap("Thêm một điểm vào giúp mình", Gen(), tr, flags)), tr


def _co(**kw):
    return flags_from(lich_trinh_bieu_mau=True, len_ke_hoach_v2=True, sua_lich_v2=True, sua_lich_chua_ho_tro=True, **kw)


def test_turn_level_flag_off_replaces_as_before_and_flag_on_keeps_the_itinerary():
    """Qua `hieu_va_ap` (đường của lượt sửa thật): cờ tắt ⇒ tự thế chỗ như cũ; cờ bật ⇒ vẫn là LƯỢT SỬA, lịch giữ nguyên, một dòng "Chưa làm: thêm …";
    ghép với cờ "tin sửa kèm câu hỏi": dòng câu hỏi vẫn là dòng cuối."""
    k0, luu0 = _lich(2)
    i, ng, b = next((i, ng, b) for _, luu, i, ng, b in _moi_lenh(2) if ng is not None and (_them(luu, i, ng, b)["da_ap"] or [{}])[0].get("the_cho"))

    def ra(k, hoi=False):
        return [s.HanhDongHoi(loai="them_diem", ten=B.theo_id[i]["ten"], ngay=ng, buoi=b)] + ([s.HanhDongHoi(loai="hoi_them")] if hoi else [])

    _, kq_tat, tr_tat = _chay(ra, _co())
    assert kq_tat["da_ap"][0]["the_cho"] and "thế chỗ" in s.thay_doi(B, kq_tat)[0]["cau"] and kq_tat["khung"] != k0
    _, kq, tr = _chay(ra, _co(sua_lich_them_khong_the=True))
    assert kq is not None and kq["khung"] == k0 and not kq["da_ap"] and tr.sua == {"n_hanh_dong": 1, "n_ap": 0, "n_khong": 1, "the": False}
    dong = s.thay_doi(B, kq)
    assert len(dong) == 1 and dong[0]["cau"].startswith("Chưa làm: thêm ") and not any(d["duoc"] for d in dong)
    _, kq2, _ = _chay(lambda k: ra(k, hoi=True), _co(sua_lich_them_khong_the=True, sua_lich_kem_hoi=True))
    dong2 = s.thay_doi(B, kq2)
    assert [d["cau"] for d in dong2] == [dong[0]["cau"], s.CAU_HOI_THEM]


# ---------- lượt KẾ sau dòng gợi ý: câu code đã gợi ý vào lần hiểu ý, sống đúng một lượt ----------
def test_interpretation_message_is_unchanged_without_a_pending_suggestion_and_carries_it_when_there_is_one():
    """Không có câu gợi ý ⇒ tin hiểu ý giống từng byte bản cũ. Có ⇒ đúng một khối chèn TRƯỚC dòng "Câu người dùng", phần lịch phía trên không đổi."""
    _, luu = _lich(2)
    cu = s.tin_nhan_hieu(B, luu, "ok thay đi")
    assert s.tin_nhan_hieu(B, luu, "ok thay đi", goi_y=()) == cu
    moi = s.tin_nhan_hieu(B, luu, "ok thay đi", goi_y=("thay Đại Nội Huế bằng Đàn Nam Giao",))
    dau, duoi = cu.rsplit("\n\nCâu người dùng: ", 1)
    assert moi.startswith(dau + "\n\nLượt ngay trước, trợ lý CHƯA làm") and moi.endswith("\n\nCâu người dùng: " + duoi)
    assert "- thay Đại Nội Huế bằng Đàn Nam Giao\n" in moi and moi.count("Câu người dùng: ") == 1


def test_suggestions_of_one_turn_reach_only_the_next_interpretation_call_and_only_with_the_flag():
    """Lượt 1 (lệnh thêm vào buổi kín): `goi_y_moi` = đúng các câu "thay Y bằng X" của dòng gợi ý. Lượt 2: cờ bật ⇒ các câu đó nằm trong tin hiểu ý; cờ
    tắt ⇒ tin hiểu ý như cũ dù có sẵn câu nhớ. Lượt không gợi ý gì ⇒ `goi_y_moi` rỗng (hết hiệu lực)."""
    i, ng, b = next((i, ng, b) for _, luu, i, ng, b in _moi_lenh(2) if ng is not None and (_them(luu, i, ng, b)["da_ap"] or [{}])[0].get("the_cho"))
    bat = _co(sua_lich_them_khong_the=True)
    _, kq, tr = _chay(lambda k: [s.HanhDongCHT(loai="them_diem", ten=B.theo_id[i]["ten"], ngay=ng, buoi=b)], bat)
    dong = s.thay_doi(B, kq)[0]["cau"]
    assert tr.goi_y_moi and all(c.startswith("thay ") and c in dong for c in tr.goi_y_moi)

    def luot_2(flags, goi_y):
        k, luu = _lich(2)
        thay = []

        class Gen:
            async def hieu_sua(self, prompt, call_log, **kw):
                thay.append(prompt)
                return []

        t2 = AnswerTrace(history=(("Lên kế hoạch tham quan Huế", "(lịch)"), ("Thêm một điểm", "")))
        t2.lich_luu, t2.sua_chon, t2.goi_y_sua = luu, None, goi_y
        assert asyncio.run(lkh.hieu_va_ap("ok thay đi", Gen(), t2, flags)) is None  # model trả rỗng ⇒ không phải lượt sửa
        return thay[0], t2

    co_nho, t_bat = luot_2(bat, tr.goi_y_moi)
    assert all(f"- {c}\n" in co_nho for c in tr.goi_y_moi) and t_bat.goi_y_moi == ()
    khong_nho, _ = luot_2(bat, ())
    tat, _ = luot_2(_co(), tr.goi_y_moi)
    assert khong_nho == tat == s.tin_nhan_hieu(B, _lich(2)[1], "ok thay đi", history=t_bat.history[-2:])
    assert "Lượt ngay trước" not in tat and "Ngữ cảnh 1–2 lượt gần nhất" in tat


def test_store_keeps_a_pending_suggestion_for_exactly_one_read():
    from api.conversations import ConversationStore
    store = ConversationStore(len)
    cid = store.ensure(None)
    assert store.get_suggested_edits(cid) == ()
    store.save_suggested_edits(cid, ("thay A bằng B",))
    assert store.get_suggested_edits(cid) == ("thay A bằng B",) and store.get_suggested_edits(cid) == ()  # đọc là xoá
    assert store.get_suggested_edits("ma-khong-co") == ()


def test_cluster3_v17_cafes_history_thay_bi_chan_and_ngoai_hue():
    from pathlib import Path
    from llm import itinerary_v2 as v2

    # 3(a) diem_v17 + diem_toa_do_v12: có quán cà phê thật từ kho, loại Nhà Cũ Bistro & Ki-ốt Trà Huế
    ids = {d["id"] for d in B.diem}
    for cid in ("ca_phe_by", "ca_phe_tron_studio", "ca_phe_midori", "ca_phe_the_lab", "ca_phe_cui", "ca_phe_de_po", "ca_phe_dechill", "ca_phe_giao", "ca_phe_muoi"):
        assert cid in ids
        assert B.theo_id[cid]["la_quan"] is True and B.theo_id[cid]["buoi"] == ["toi"]
    tens = " | ".join(d["ten"] for d in B.diem).casefold()
    assert "nhà cũ bistro" not in tens and "ki-ốt trà" not in tens
    td_raw = Path(__file__).resolve().parents[2] / "data/phase_9/lich_trinh/diem_toa_do_v12.json"
    assert td_raw.exists() and '"ca_phe_by"' in td_raw.read_text(encoding="utf-8")

    # 3(b) Lượt nối mạch ("vậy đổi đi") truyền history và giữ được hành động nếu tên đã nêu ở lượt trước
    _, luu2 = _lich(2)
    toi_cu = next(ng["buoi"]["toi"][0] for ng in luu2["khung"]["ngay"] if ng["buoi"]["toi"])
    prompts = []

    class _GenCtx:
        async def hieu_sua(self, prompt, call_log, **kw):
            prompts.append(prompt)
            return [s.HanhDongCHT(loai="thay_diem", ten=B.theo_id[toi_cu]["ten"], ten_moi="BY..cafe")]

    tr_ctx = AnswerTrace(history=((f"Đổi {B.theo_id[toi_cu]['ten']} sang BY..cafe được không?", "Mình có thể đổi sang BY..cafe."),))
    tr_ctx.lich_luu = luu2
    fl_ctx = _co(sua_lich_buoi_toi=True, sua_lich_kem_hoi=True, sua_lich_them_khong_the=True, bo_toi_hoi_lai=True, toi_goi_ten=True)
    kq_ctx = asyncio.run(lkh.hieu_va_ap("vậy đổi đi", _GenCtx(), tr_ctx, fl_ctx))
    assert kq_ctx is not None and kq_ctx["da_ap"] and kq_ctx["da_ap"][0]["moi"] == "ca_phe_by"
    assert "Ngữ cảnh 1–2 lượt gần nhất" in prompts[0]

    # 3(c) thay_bi_chan trả thẻ chọn phương án (van_thay / bo_bot_cung_buoi / doi_buoi_khac) và thực thi được "vẫn thay"
    _, luu_c = _lich(2)
    i_thay = next(
        i for ng in luu_c["khung"]["ngay"] for b in v2.BUOI_NGAY for i in ng["buoi"][b]
        if i != "dai_noi" and len(ng["buoi"][b]) >= 2
    )
    # Tìm điểm j gây xung đột khu/nhịp khi thay trực tiếp vào vị trí i_thay
    j_chan = next(
        d["id"] for d in B.diem
        if "buoi" in d and set(d["buoi"]) & set(v2.BUOI_NGAY)
        and d["id"] not in s.models.vi_tri(luu_c["khung"])
        and s.ap(B, luu_c, [s.HanhDong(loai="thay_diem", ten=i_thay, ten_moi=d["id"])], them_khong_the=True)["khong_doi"]
        and s.ap(B, luu_c, [s.HanhDong(loai="thay_diem", ten=i_thay, ten_moi=d["id"])], them_khong_the=True)["khong_doi"][0]["ma_luat"] == "thay_bi_chan"
    )
    kq_chan = s.ap(B, luu_c, [s.HanhDong(loai="thay_diem", ten=i_thay, ten_moi=j_chan)], them_khong_the=True)
    td_chan = s.thay_doi(B, kq_chan)
    assert td_chan[0].get("hoi") is True and td_chan[0].get("nut")
    huongs = {n.get("huong") for n in td_chan[0]["nut"]}
    assert huongs & {"van_thay", "bo_bot_cung_buoi", "doi_buoi_khac"}
    van_btn = next((n for n in td_chan[0]["nut"] if n.get("huong") == "van_thay"), None)
    if van_btn is not None:
        kq_force = s.ap(B, luu_c, [], sua_chon=van_btn["chon"], them_khong_the=True)
        assert kq_force["da_ap"] and kq_force["da_ap"][0]["moi"] == j_chan

    # 3(d) Ngoài phạm vi Huế ("Thêm một ngày đi Nha Trang") -> từ chối rõ ngoai_hue
    class _GenNhaTrang:
        async def hieu_sua(self, prompt, call_log, **kw):
            return [s.HanhDongCHT(loai="doi_so_ngay", so_ngay=3)]

    _, luu_nt = _lich(2)
    tr_nt = AnswerTrace()
    tr_nt.lich_luu = luu_nt
    kq_nt = asyncio.run(lkh.hieu_va_ap("Thêm một ngày đi Nha Trang", _GenNhaTrang(), tr_nt, _co()))
    assert kq_nt is not None and kq_nt["chua_lam"] == [s.NGOAI_HUE]
    assert "ngoài Huế" in s.thay_doi(B, kq_nt)[0]["cau"]

    # M6: câu vừa nhắc đổi số ngày vừa có địa danh ngoài Huế -> vẫn từ chối ngoài Huế và không sửa lịch
    kq_nt_doi = asyncio.run(lkh.hieu_va_ap("Đổi thành 3 ngày để đi thêm Nha Trang", _GenNhaTrang(), tr_nt, _co()))
    assert kq_nt_doi is not None and kq_nt_doi["chua_lam"] == [s.NGOAI_HUE] and kq_nt_doi["doi_truong"] == []


def test_contract_van_thay_stream_and_light_group_cafe_swap():
    import copy
    import json
    import re
    from fastapi.testclient import TestClient
    from api.routes import chat as r_chat
    from llm.generator_openai_full_corpus import CallLog
    from test_freeform_planning import (
        _BangRetrieval,
        _EmptyStream,
        _MultiContextBuilder,
        _app_with_flags,
        _gen_text,
        _parse_sse,
    )

    # (F5) Đoàn nhẹ đổi tối sang Trốn Studio / DeChill đều pass kiem_khung_v2 == []
    b_nhe = flags_from(lich_trinh_bieu_mau=True, len_ke_hoach_v2=True, toi_nhe=True).bang_lich_v2
    for cafe_id in ("ca_phe_tron_studio", "ca_phe_dechill"):
        kh_nhe = v2.xep_v2(b_nhe, v2.ThamSoV2(so_ngay=2, nguoi_lon=2, tre_em=1, kieu_di="nhe_nhang"))
        luu_nhe = s.luu_tu_lich(kh_nhe, None, None)
        toi_cu = next(ng["buoi"]["toi"][0] for ng in kh_nhe["ngay"] if ng["buoi"]["toi"])
        kq_swap = s.ap(
            b_nhe,
            luu_nhe,
            [s.HanhDong(loai="thay_diem", ten=toi_cu, ten_moi=cafe_id)],
            them_han_che=True,
            toi_goi_ten=True,
        )
        assert kq_swap["da_ap"] and kq_swap["da_ap"][0]["moi"] == cafe_id
        assert v2.kiem_khung_v2(b_nhe, kq_swap["khung"]) == []

    # (F1) Nút van_thay qua POST /api/chat/stream dùng đúng van_btn["chon"] trả 200 (không 422)
    _, luu_c = _lich(2)
    i_thay = next(
        i for ng in luu_c["khung"]["ngay"] for b in v2.BUOI_NGAY for i in ng["buoi"][b]
        if i != "dai_noi" and len(ng["buoi"][b]) >= 2
    )
    j_chan = next(
        d["id"] for d in B.diem
        if "buoi" in d and set(d["buoi"]) & set(v2.BUOI_NGAY)
        and d["id"] not in s.models.vi_tri(luu_c["khung"])
        and s.ap(B, luu_c, [s.HanhDong(loai="thay_diem", ten=i_thay, ten_moi=d["id"])], them_khong_the=True)["khong_doi"]
        and s.ap(B, luu_c, [s.HanhDong(loai="thay_diem", ten=i_thay, ten_moi=d["id"])], them_khong_the=True)["khong_doi"][0]["ma_luat"] == "thay_bi_chan"
    )
    kq_chan = s.ap(B, luu_c, [s.HanhDong(loai="thay_diem", ten=i_thay, ten_moi=j_chan)], them_khong_the=True)
    van_btn = next(n for n in s.thay_doi(B, kq_chan)[0]["nut"] if n.get("huong") == "van_thay")
    assert set(van_btn["chon"]) == {"cu", "moi", "van_thay"} and van_btn["chon"]["van_thay"] is True

    muc_re = re.compile(r"^- (n\d+-\w+-\d+): .+ \(tài liệu \[(\d+)\]\)$", re.M)

    class _GenFake:
        provider = "openai"
        timeout = 5.0

        def _cau_json(self, prompt: str):
            items = [{"id_muc": i, "cau": f"Điểm thú vị [{n}]."} for i, n in muc_re.findall(prompt)]
            return _gen_text(json.dumps({"cau": items}, ensure_ascii=False))

        def start_lich_v2_stream(self, prompt):
            self._last_prompt = prompt
            return _EmptyStream(), CallLog()

        def finish_lich_v2_stream(self, result, call_log, started):
            return self._cau_json(self._last_prompt), None

        async def generate_lich_v2(self, prompt, call_log):
            return self._cau_json(prompt), None

    fl = flags_from(
        router=True,
        lich_trinh_bieu_mau=True,
        len_ke_hoach_v2=True,
        anh_lich=False,
        sua_lich_v2=True,
        sua_lich_them_khong_the=True,
        sua_lich_them_day=True,
        sua_lich_them_khu=True,
        sua_lich_them_han_che=True,
    )
    app = _app_with_flags(fl, _GenFake())
    app.state.retrieval_service = _BangRetrieval(fl.bang_lich_v2)
    app.state.context_builder = _MultiContextBuilder()
    cid = app.state.conversations.ensure(None)
    app.state.conversations.save_itinerary(cid, copy.deepcopy(luu_c))
    with TestClient(app) as client:
        client.cookies.set(r_chat.CONVERSATION_COOKIE, cid)
        r = client.post("/api/chat/stream", json={"query": van_btn["gui"], "sua_chon": van_btn["chon"]})
        assert r.status_code == 200
        ev = dict(_parse_sse(r.text))
        assert ev["lich_khung"]["thay_doi"][0]["duoc"] is True
        assert j_chan in s.models.vi_tri(app.state.conversations.get_itinerary(cid)["khung"])
