"""Kiểm thử hồi quy 4 sửa backend từ báo cáo kiểm lại 36f66445 của B (`T6`, `E7`, `R5`, `M2`).

- `M2`: Nới hẹp nhánh nhớ ràng buộc cá nhân ngắn cho câu hỏi kiểu "Mẹ mình ngại gì nhỉ?".
- `T6`: Nạp `sua_truoc` vào nguồn `lich_dang_co` (giữ bất biến `len == 7` khi rỗng và
  `dong[-1] == DONG_TIEN_VE_CHUA_CO`), chặn `tra_web` cho câu hỏi về lịch cá nhân nhưng
  vẫn mở cho câu hỏi dữ kiện bên ngoài.
- `E7`: Lưu `s.truoc_doi` ở `doi_so_ngay` trước khi `doi_tham_so` chạy `m.so_cho`,
  tránh báo `ra` ảo kiểu `ca_hue_song_huong` khi lịch ban đầu không có.
- `R5`: Nối dòng lưu ý chưa đổi lịch ngoài khối nguồn `[k]` trong `before_model` khi
  câu nhờ chỉnh lịch rơi vào nhánh hỏi đáp thường.
"""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

from api.conversations import ConversationStore
from api.route_deps import load_conversation_state
from llm import itinerary_v2 as v2
from llm import schedule_edit as s
from llm.assistant_parts.rewrite import _LUU_Y_CHINH_LICH_CHUA_AP, _la_hoi_chinh_lich_chua_ap, before_model
from llm.assistant_parts.trace import AnswerTrace
from llm.assistant_parts.web_gate import web_gate_open
from llm.full_corpus_prompt import INSUFFICIENT_ANSWER, la_cau_tom_tat_hoi_thoai
from retrieval.full_corpus_context import PackedContext, PackedSource
from test_portal_routes import flags_from


def _bang_v2() -> v2.BangV2:
    return flags_from(lich_trinh_bieu_mau=True, len_ke_hoach_v2=True).bang_lich_v2


def _lich_2_ngay(bang: v2.BangV2, *, kieu_di: str = "can_bang", so_thich: tuple[str, ...] = ()) -> dict:
    khung = v2.xep_v2(bang, v2.ThamSoV2(2, kieu_di=kieu_di, so_thich=so_thich, nguoi_lon=2))
    return s.luu_tu_lich(khung, None, None)


# ---------- M2 ----------

def test_m2_short_personal_constraint_recall_and_exclusions():
    hist = (("Chuyến này mình đi cùng mẹ, mẹ mình ngại leo bậc thang.", "Mình đã ghi nhận."),)
    assert la_cau_tom_tat_hoi_thoai("Mẹ mình ngại gì nhỉ?", hist) is True
    assert la_cau_tom_tat_hoi_thoai("Bố tôi sợ gì nhỉ?", hist) is True
    assert la_cau_tom_tat_hoi_thoai("Nhóm mình dị ứng gì nhỉ?", hist) is True
    assert la_cau_tom_tat_hoi_thoai("Con mình dị ứng gì không?", hist) is True
    assert la_cau_tom_tat_hoi_thoai("Con mình không ăn được gì?", hist) is True
    assert la_cau_tom_tat_hoi_thoai("Bố mình không ăn được gì?", hist) is True
    assert la_cau_tom_tat_hoi_thoai("Mẹ mình ngại gì?", ()) is False
    assert la_cau_tom_tat_hoi_thoai("Mẹ mình ngại gì nhỉ?", ()) is False
    assert la_cau_tom_tat_hoi_thoai("Mẹ mình ngại gì khi nấu phở?", hist) is False
    assert la_cau_tom_tat_hoi_thoai("Nên đi lăng nào ở Huế?", hist) is False
    assert la_cau_tom_tat_hoi_thoai("Mẹ mình ngại leo thì nên đi lăng nào ở Huế?", hist) is False
    assert la_cau_tom_tat_hoi_thoai("Mẹ mình ngại leo thì giá vé Đại Nội bao nhiêu?", hist) is False
    # Các câu giả dương tính từ review #36
    assert la_cau_tom_tat_hoi_thoai("Nhà hàng nào kiêng dùng bột ngọt không?", hist) is False
    assert la_cau_tom_tat_hoi_thoai("Quán chay Bà Hoa có món gì người dị ứng hải sản ăn không?", hist) is False
    assert la_cau_tom_tat_hoi_thoai("Bà con Huế kiêng gì ngày Tết không?", hist) is False
    assert la_cau_tom_tat_hoi_thoai("Nhà vua thời Nguyễn kiêng gì không?", hist) is False
    assert la_cau_tom_tat_hoi_thoai("Con đường nào ở Huế sợ bị ngập không?", hist) is False
    cau_dai = "Mẹ mình ngại leo bậc thang lắm " + ("và đi bộ rất mệt " * 4) + "thì ngại gì nhỉ?"
    assert len(cau_dai) > 80
    assert la_cau_tom_tat_hoi_thoai(cau_dai, hist) is False


# ---------- T6 ----------

def test_t6_get_last_edit_lines_and_load_state():
    now = [100.0]
    store = ConversationStore(lambda txt: len(txt), ttl=60.0, clock=lambda: now[0])
    cid = store.ensure(None)
    assert store.get_last_edit_lines(cid) == ()
    assert store.get_last_edit_lines("khong_ton_tai") == ()

    bang = _bang_v2()
    luu_cu = _lich_2_ngay(bang)
    kq = s.ap(bang, luu_cu, [s.HanhDong(loai="bo_diem", ten="Đầm Chuồn")])
    dong_sua = tuple(x["cau"] for x in s.thay_doi(bang, kq))
    assert dong_sua
    store.save_itinerary(cid, kq["luu"], truoc=luu_cu, dong=dong_sua)
    assert store.get_last_edit_lines(cid) == dong_sua

    # Kiểm nạp qua load_conversation_state
    flags = flags_from(sua_lich_v2=True, lich_vao_hoi_thuong=True, tim_them=True)
    req = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(conversations=store)))
    body = SimpleNamespace(edit_choice=None, from_form=False)
    trace = AnswerTrace()
    load_conversation_state(req, cid, body, trace, flags)
    assert trace.lich_luu is not None
    assert trace.lich_sua_gan_nhat == dong_sua

    # Hết hạn TTL ⇒ trả ()
    now[0] += 61.0
    assert store.get_last_edit_lines(cid) == ()


def test_t6_dong_lich_dang_co_preserves_invariants_and_includes_last_edit():
    bang = _bang_v2()
    luu = _lich_2_ngay(bang)
    dong_rong = v2.dong_lich_dang_co(bang, luu)
    assert len(dong_rong) == 7
    assert dong_rong[-1] == v2.DONG_TIEN_VE_CHUA_CO
    assert not any("Lần sửa lịch gần nhất đã áp dụng:" in d for d in dong_rong)

    dong_co = v2.dong_lich_dang_co(
        bang,
        luu,
        sua_gan_nhat=("Đã bỏ Đầm Chuồn.", "  ", "Đã thêm Đồi Vọng Cảnh.\n   thêm dòng"),
    )
    assert len(dong_co) == 8
    assert dong_co[-2] == "Lần sửa lịch gần nhất đã áp dụng: Đã bỏ Đầm Chuồn; Đã thêm Đồi Vọng Cảnh. thêm dòng."
    assert "\n" not in dong_co[-2]
    assert dong_co[-1] == v2.DONG_TIEN_VE_CHUA_CO


def test_t6_web_gate_blocks_personal_itinerary_but_allows_external_facts():
    bang = _bang_v2()
    luu = _lich_2_ngay(bang)
    flags = flags_from(tra_web=True, tim_them=True, sua_lich_v2=True, lich_vao_hoi_thuong=True)
    trace = AnswerTrace(answer=INSUFFICIENT_ANSWER, lich_luu=luu)

    # Dương tính chặn web (gồm toàn bộ ca bỏ sót từ review #36)
    for q_block in (
        "Tóm tắt lịch ngày thứ hai vừa sửa và chỉ rõ điểm nào đã được thay",
        "Lịch hiện tại có mấy ngày?",
        "Ngày 2 vừa đổi những gì?",
        "Ngày 2 vừa đổi",
        "Ngày thứ hai vừa đổi có điểm nào?",
        "Lịch ngày 2 vừa đổi gồm những đâu?",
        "Điểm nào đã bị bỏ khỏi lịch?",
    ):
        assert web_gate_open(trace, flags, object(), query=q_block) is False, q_block

    # Âm tính: câu hỏi dữ kiện ngoài phải vẫn mở được web (gồm toàn bộ ca chặn nhầm từ review #36)
    for q_allow in (
        "Thời tiết ngày 2 trong lịch có mưa không?",
        "Giá vé Lăng Tự Đức ngày 2 bao nhiêu?",
        "Có quán ăn mới nào ngon gần các điểm trong lịch hiện tại không?",
        "Trong lịch hiện tại có quán cà phê nào mới khai trương không?",
        "Các điểm trong lịch của tôi có cần đặt vé trước không? Số điện thoại liên hệ?",
        "Giá ăn uống ước tính cho lịch hiện tại khoảng bao nhiêu?",
        "Từ điểm cuối ngày 2 của lịch hiện tại đi sân bay bao nhiêu tiền?",
    ):
        assert web_gate_open(trace, flags, object(), query=q_allow) is True, q_allow

    # Khi chưa có lịch lưu thì không áp luật chặn lịch cá nhân
    trace_no_lich = AnswerTrace(answer=INSUFFICIENT_ANSWER, lich_luu=None)
    assert web_gate_open(trace_no_lich, flags, object(), query="Tóm tắt lịch hiện tại") is True


# ---------- E7 ----------

def test_e7_day_count_then_param_change_compares_against_initial_itinerary():
    bang = _bang_v2()
    k_init = v2.xep_v2(bang, v2.ThamSoV2(2, kieu_di="can_bang", so_thich=(), nguoi_lon=2))
    luu = s.luu_tu_lich(k_init, None, None)
    init_ids = {j for ng in k_init["ngay"] for b in v2.BUOI for j in ng["buoi"][b]}
    assert "ca_hue_song_huong" not in init_ids

    # Đổi số ngày đơn lẻ vẫn phải giữ xep_lai is None
    kq_ngay = s.ap(bang, luu, [s.HanhDong(loai="doi_so_ngay", so_ngay=3)])
    assert kq_ngay["xep_lai"] is None
    k_mid_ids = {j for ng in kq_ngay["khung"]["ngay"] for b in v2.BUOI for j in ng["buoi"][b]}
    assert "ca_hue_song_huong" in k_mid_ids

    # Kết hợp đổi số ngày + đổi tham số: không báo ra ảo điểm không có ở lịch ban đầu
    kq_combo = s.ap(
        bang,
        luu,
        [
            s.HanhDong(loai="doi_so_ngay", so_ngay=3),
            s.HanhDong(loai="doi_tham_so", kieu_di="nhe_nhang", so_thich=["am_thuc"]),
        ],
    )
    assert kq_combo["xep_lai"] is not None
    assert "ca_hue_song_huong" not in kq_combo["xep_lai"]["ra"]
    assert set(kq_combo["xep_lai"]["ra"]).issubset(init_ids)


# ---------- R5 ----------

def test_r5_regex_rejects_cultural_questions_from_review():
    for q_edit in (
        "Thay lăng Khải Định bằng một nơi ít bậc thang nếu có trong lịch",
        "Đổi điểm chiều ngày 2 sang chỗ ít bậc thang hơn",
        "Bỏ điểm đầu ngày 2 giúp mình",
        "Đổi lịch đi Lăng Khải Định sang ngày 2, chỗ đó có gì thay đổi?",
    ):
        assert _la_hoi_chinh_lich_chua_ap(q_edit) is True, q_edit

    for q_cultural in (
        "Chùa Thiên Mụ đổi tên khi nào?",
        "Lăng Khải Định có điểm nào được sửa chữa gần đây không?",
        "Lịch sử triều Nguyễn thay đổi thế nào dưới thời Tự Đức?",
        "Chùa Thiên Mụ từng bị sửa lại năm nào?",
        "Điểm nhấn kiến trúc lăng Minh Mạng có thêm gì mới?",
        "Nơi nào ở Huế đổi gió buổi tối?",
        "Lịch sử chùa Báo Quốc có thay đổi gì không?",
        "Kiến trúc lăng Khải Định có gì đặc biệt?",
        "Đi bộ từ cầu Trường Tiền sang Đại Nội có nên đi thêm gì?",
    ):
        assert _la_hoi_chinh_lich_chua_ap(q_cultural) is False, q_cultural


def test_r5_before_model_appends_unapplied_edit_note_only_when_relevant():
    bang = _bang_v2()
    luu = _lich_2_ngay(bang)
    flags = flags_from(
        router=False,
        tra_web=False,
        tim_them=True,
        sua_lich_v2=True,
        lich_vao_hoi_thuong=True,
    )

    async def fake_prepare(query, rs, cb, gen, trace, recorder, today, instructions, ve_them=()):
        src = PackedSource(
            id=1,
            title="Lăng Khải Định",
            heading_path=("Tham quan",),
            excerpts=("Lăng Khải Định có nhiều bậc thang.",),
            source="travel/places/lang-khai-dinh.md",
        )
        trace.so_nguon = [src]
        trace.context_parts = ["[1] Lăng Khải Định có nhiều bậc thang."]
        trace.packed = PackedContext(text="[1] Lăng Khải Định có nhiều bậc thang.", sources=(src,), input_tokens=10)

    # Câu nhờ chỉnh lịch đi vào nhánh hỏi đáp thường ⇒ phải có lưu ý ngoài khối nguồn
    t_edit = AnswerTrace(lich_luu=luu, lich_sua_gan_nhat=("Đã bỏ Đầm Chuồn.",))
    prompt_edit = asyncio.run(
        before_model(
            "Thay lăng Khải Định bằng một nơi ít bậc thang nếu có trong lịch",
            None,
            None,
            None,
            t_edit,
            None,
            None,
            flags,
            prepare_answer_fn=fake_prepare,
        )
    )
    assert prompt_edit is not None
    assert _LUU_Y_CHINH_LICH_CHUA_AP in prompt_edit
    assert "Lần sửa lịch gần nhất đã áp dụng: Đã bỏ Đầm Chuồn." in prompt_edit
    assert not any(_LUU_Y_CHINH_LICH_CHUA_AP in " ".join(src.excerpts) for src in t_edit.so_nguon)

    # Câu hỏi văn hoá thường ⇒ không nối lưu ý chưa đổi lịch
    t_normal = AnswerTrace(lich_luu=luu)
    prompt_normal = asyncio.run(
        before_model(
            "Kiến trúc lăng Khải Định có gì đặc biệt?",
            None,
            None,
            None,
            t_normal,
            None,
            None,
            flags,
            prepare_answer_fn=fake_prepare,
        )
    )
    assert prompt_normal is not None
    assert _LUU_Y_CHINH_LICH_CHUA_AP not in prompt_normal
