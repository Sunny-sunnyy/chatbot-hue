"""Phase 9 T1 — ngày + âm lịch Việt Nam (`llm/ngay_lich.py`). Logic thuần, 0 USD, không mạng.

Đáp án công khai (E kiểm 08/11/2026): Tết các năm — bảng "Ngày đầu năm theo Con giáp" của vi.wikipedia "Tết Nguyên đán" (tính theo giờ Hà Nội UTC+7; bảng
không ghi nguồn) · Tết 2007 VN 17/02 ↔ TQ 18/02 — Tuổi Trẻ 16/07/2006 "Vì sao lịch VN và Trung Quốc lệch nhau" · Tết 1985 VN 21/01 ↔ TQ 20/02 — spec Phase 9
§12.5 (en.wikipedia "Vietnamese calendar", C kiểm). `lunar-vn` khớp bảng tính sẵn của Hồ Ngọc Đức mọi năm 1966–2099 (`data/phase_9/t1/tools/so_tet.py`).
"""
import datetime as dt

import pytest
from lunar_vn import LunarDate, lunar_to_solar

from llm import lunar_calendar as nl

TET = {1985: "21/01/1985", 2007: "17/02/2007", 2020: "25/01/2020", 2021: "12/02/2021", 2022: "01/02/2022", 2023: "22/01/2023",
       2024: "10/02/2024", 2025: "29/01/2025", 2026: "17/02/2026", 2027: "06/02/2027", 2030: "02/02/2030"}


@pytest.mark.parametrize("nam, ngay", TET.items())
def test_tet_matches_public_dates(nam, ngay):
    chu = nl.doi(1, 1, nam, "am")
    assert f"{ngay} dương lịch — ngày 1 tháng Giêng âm lịch" in chu


@pytest.mark.parametrize("nam, viet_nam, trung_quoc", [(1985, dt.date(1985, 1, 21), dt.date(1985, 2, 20)),
                                                       (2007, dt.date(2007, 2, 17), dt.date(2007, 2, 18))])
def test_vietnam_utc7_differs_from_china_utc8(nam, viet_nam, trung_quoc):
    # lý do chọn lịch UTC+7: cùng thuật toán ở UTC+8 ra đúng ngày Tết của Trung Quốc ⇒ thư viện lịch Trung Quốc sẽ sai ở các năm này
    assert lunar_to_solar(LunarDate(1, 1, nam)) == viet_nam
    assert lunar_to_solar(LunarDate(1, 1, nam), time_zone=8.0) == trung_quoc
    assert nl.doi(1, 1, nam, "am").split(" dương")[0].endswith(viet_nam.strftime("%d/%m/%Y"))


def test_round_trip_every_day_in_range():
    d, het = dt.date(nl.NAM_MIN, 1, 1), dt.date(nl.NAM_MAX, 12, 31)
    while d <= het:
        am = nl.solar_to_lunar(d)
        if nl.NAM_MIN <= am.year <= nl.NAM_MAX:
            assert nl.doi(am.day, am.month, am.year, "am", am.leap) == nl.mo_ta(d)
        d += dt.timedelta(days=1)


def test_weekday_and_can_chi_text():
    assert nl.mo_ta(dt.date(2026, 2, 17)) == "Thứ Ba, 17/02/2026 dương lịch — ngày 1 tháng Giêng âm lịch, năm Bính Ngọ"
    assert nl.mo_ta(dt.date(2026, 2, 16)).endswith("ngày 29 tháng Chạp âm lịch, năm Ất Tỵ")  # can chi theo NĂM ÂM, không theo năm dương


@pytest.mark.parametrize("args", [(30, 12, 2025, "am"),            # tháng Chạp Ất Tỵ chỉ 29 ngày (thư viện lặng lẽ ra ngày đầu tháng sau — code bắt)
                                  (1, 6, 2026, "am", True),         # 2026 không có tháng nhuận
                                  (31, 4, 2026, "duong"), (29, 2, 2027, "duong"), (0, 1, 2026, "am"), (1, 13, 2026, "am"),
                                  (1, 1, 2026, "duong", True),
                                  (10 ** 20, 1, 2026, "duong"), (1, 10 ** 20, 2026, "am")])  # review nhánh m-1: số vô lý ⇒ câu cố định, không OverflowError
def test_impossible_dates_get_fixed_sentence(args):
    assert nl.doi(*args) == nl.CAU_NGAY_SAI


def test_leap_month_is_named():
    assert nl.doi(1, 6, 2025, "am", True) == "Thứ Sáu, 25/07/2025 dương lịch — ngày 1 tháng 6 (nhuận) âm lịch, năm Ất Tỵ"


@pytest.mark.parametrize("nam", [1968, 1975, 2101, 1])
def test_years_outside_range_get_fixed_sentence(nam):
    # trước 1976 hai miền khác lịch (Tết Mậu Thân 1968: Bắc 29/01, Nam — có Huế — 30/01) ⇒ không đoán
    assert nl.doi(1, 1, nam, "am") == nl.CAU_NGOAI_KHOANG
    assert nl.doi(1, 1, nam, "duong") == nl.CAU_NGOAI_KHOANG


def test_today_uses_vietnam_time_not_server_time():
    # 17:30 UTC 07/11 = 00:30 08/11 giờ Việt Nam
    assert nl.hom_nay(dt.datetime(2026, 11, 7, 17, 30, tzinfo=dt.timezone.utc)) == dt.date(2026, 11, 8)
    assert nl.hom_nay(dt.datetime(2026, 11, 7, 16, 59, tzinfo=dt.timezone.utc)) == dt.date(2026, 11, 7)


# ---------- Nối vào trợ lý (review plan M-2, m-1 / WORKFLOW §4c): fixture `deps` = Qdrant thật, chỉ đọc; model = client soạn kịch bản ----------
import asyncio  # noqa: E402
import dataclasses  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402

from llm.assistant import AnswerTrace, AssistantFlags, answer_turn, answer_turn_stream  # noqa: E402
from test_b2_tool_loop import _ids, answer, deps, generator  # noqa: E402,F401
from test_itinerary_v1 import tool_names  # noqa: E402

TAT = AssistantFlags(tim_them=True)
BAT = dataclasses.replace(TAT, ngay_lich=True)


def ngay_call(loai="am", ngay=1, thang=1, nam=0, thang_nhuan=False) -> dict:
    n = next(_ids)
    return {"type": "function_call", "id": f"fc_{n}", "call_id": f"call_{n}", "name": "ngay_lich",
            "arguments": json.dumps({"loai": loai, "ngay": ngay, "thang": thang, "nam": nam, "thang_nhuan": thang_nhuan}), "status": "completed"}


def chay(deps, cau, gen, flags, history=(), stream=False):
    trace = AnswerTrace(history=list(history))

    async def go():
        if stream:
            return [e async for e in answer_turn_stream(cau, *deps, gen, trace, flags)]
        await answer_turn(cau, *deps, gen, trace, flags)

    return trace, asyncio.run(go())


@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize("cau, history, flags, co_cong_cu", [
    ("Rằm tháng Giêng năm nay là ngày nào dương lịch?", (), BAT, True),                                 # lượt đầu có từ chỉ ngày
    ("Đại Nội rộng bao nhiêu?", (), BAT, False),                                                    # không từ chỉ ngày ⇒ như cũ
    ("Còn chùa Thiên Mụ thì sao?", (("Tối nay Đại Nội có mở cửa không?", "…"),), BAT, True),       # lượt có lịch sử: câu hỏi liền trước có từ chỉ ngày
    ("Rằm tháng Giêng năm nay là ngày nào dương lịch?", (), TAT, False),                             # cờ tắt ⇒ như cũ
])
def test_date_tool_offered_only_with_date_words(deps, cau, history, flags, co_cong_cu, stream):
    seen = []
    gen = generator(lambda n, kw: (seen.append(tool_names(kw)), [answer("Mình chưa rõ.")])[1])
    chay(deps, cau, gen, flags, history, stream)
    assert seen and all(("ngay_lich" in names) is co_cong_cu and "tim_kho" in names for names in seen)


def test_answer_citing_only_the_date_source_passes_citation_check(deps):
    # M-2: câu chỉ có ngày (không đoạn kho) vẫn qua kiểm citation vì kết quả công cụ là một nguồn trong sổ nguồn
    def kich_ban(n, kw):
        if n == 1:
            return [ngay_call("am", 1, 1, 2027)]
        so = re.findall(rf"\[Nguồn (\d+)\]\nTiêu đề: {re.escape(nl.TIEU_DE_NGUON)}", json.dumps(kw, ensure_ascii=False, default=str).replace("\\n", "\n"))
        return [answer(f"Mùng 1 Tết năm 2027 là thứ Bảy, 06/02/2027 dương lịch [{so[-1]}].")]

    trace, _ = chay(deps, "Mùng 1 Tết năm sau là thứ mấy?", generator(kich_ban), BAT)
    assert trace.citation_error is None and trace.cited and trace.cited[-1].title == nl.TIEU_DE_NGUON
    assert "06/02/2027" in trace.so_nguon[-1].excerpts[1]


def test_date_tool_counts_at_most_two_calls(deps):
    gen = generator(lambda n, kw: [ngay_call("am", 15, n, 2026)] if n <= 3 else [answer("Mình chưa rõ.")])
    trace, _ = chay(deps, "Rằm các tháng năm nay là ngày nào?", gen, BAT)
    goi = [t for t in trace.tools if t["name"] == "ngay_lich"]
    # T1 nhanh: + 1 nguồn lịch tính sẵn trước lần gọi đầu ⇒ 3 nguồn "Lịch hệ thống" (2 từ công cụ)
    assert len(goi) == 3 and goi[2].get("het_luot") and sum(s.title == nl.TIEU_DE_NGUON for s in trace.so_nguon) == 3


@pytest.mark.parametrize("cau, flags, so_vong", [
    ("Rằm tháng Giêng năm nay có lễ hội gì?", BAT, 5),   # có đưa `ngay_lich` ⇒ 4 + 1 (A chọn 08/11: công cụ ngày ăn một vòng — R8 chạm trần ở lượt đo)
    ("Đại Nội có những công trình gì?", BAT, 4),          # không từ chỉ ngày ⇒ giữ B2 D5
    ("Rằm tháng Giêng năm nay có lễ hội gì?", TAT, 4),    # cờ tắt ⇒ như cũ
])
@pytest.mark.parametrize("stream", [False, True])
def test_max_turns_plus_one_only_when_date_tool_offered(deps, cau, flags, so_vong, stream):
    from test_b2_tool_loop import tool_call
    vong = []
    gen = generator(lambda n, kw: (vong.append(n), [tool_call(f"lễ hội {n}")])[1])  # model cứ đòi tìm thêm ⇒ chạm trần
    trace, _ = chay(deps, cau, gen, flags, stream=stream)
    assert len(vong) == so_vong and trace.fixed_outcome == "max_turns"


@pytest.mark.parametrize("ngay, thang, nam, sau", [(18, 6, 2026, "đã qua 100 ngày"), (30, 9, 2026, "là hôm nay"), (1, 1, 2027, "còn 90 ngày nữa")])
def test_result_states_before_after_today_by_code(ngay, thang, nam, sau):
    # A2 lượt đo 08/11: model tự so trước / sau rồi kết luận ngược ⇒ code ghi luôn khoảng cách với hôm nay (08/11/2026 = 30/9 âm Bính Ngọ)
    now = dt.datetime(2026, 11, 8, 9, 0, tzinfo=dt.timezone.utc)
    assert nl.ket_qua("am", ngay, thang, nam, False, now).splitlines()[1].endswith(f"— {sau} (so với hôm nay)")


def test_week_and_month_ranges_written_by_code_only_when_asked():
    # R7 lượt 2 (08/11): model tự suy "tuần này là giữa tháng 9 âm" ⇒ code ghi khoảng ngày (A chọn (i))
    now = dt.datetime(2026, 11, 8, 9, 0, tzinfo=dt.timezone.utc)  # Chủ nhật 08/11/2026 = 30/9 âm
    chu = nl.ket_qua("hom_nay", 0, 0, 0, False, now, cau="Tuần này có lễ gì? Tuần tới thì sao, tháng này nữa?").splitlines()
    assert chu[1] == "Tuần này: từ Thứ Hai, 02/11/2026 (ngày 24 tháng 9 âm) đến Chủ nhật, 08/11/2026 (ngày 30 tháng 9 âm)."
    assert chu[2].startswith("Tuần sau: từ Thứ Hai, 09/11/2026 (ngày 1 tháng 10 âm)")
    assert chu[4] == "Tháng âm hiện tại (tháng 9): từ Thứ Bảy, 10/10/2026 (ngày 1 tháng 9 âm) đến Chủ nhật, 08/11/2026 (ngày 30 tháng 9 âm)."
    assert nl.ket_qua("hom_nay", 0, 0, 0, False, now, cau="Rằm tháng Giêng năm nay?").count("\n") == 0  # không cụm khoảng ⇒ chỉ dòng hôm nay



def _vn(y, m, d, h=10):
    return dt.datetime(y, m, d, h - 7, 0, tzinfo=dt.timezone.utc)


@pytest.mark.parametrize("now, ngay, thang, qua, toi", [
    (_vn(2027, 1, 20), 1, 1, ("17/02/2026", "đã qua 337 ngày"), ("06/02/2027", "còn 17 ngày nữa")),     # giữa 1/1 và Tết: "Tết năm nay" không thành Tết đã qua
    (_vn(2027, 2, 7), 1, 1, ("06/02/2027", "đã qua 1 ngày"), ("26/01/2028", "còn 353 ngày nữa")),      # một ngày sau Tết
    (_vn(2027, 1, 20), 15, 12, ("02/02/2026", "đã qua 352 ngày"), ("22/01/2027", "còn 2 ngày nữa")),   # "rằm tháng Chạp năm nay" trong tháng 1
])
def test_no_year_gives_last_and_next_occurrence(now, ngay, thang, qua, toi):
    # review nhánh M-1 (A chọn 08/11): không nêu năm ⇒ code trả cả lần gần nhất đã qua và lần sắp tới, không đoán "năm nay"
    dong = nl.ket_qua("am", ngay, thang, 0, False, now).splitlines()
    assert "lần gần nhất" in dong[1] and qua[0] in dong[1] and dong[1].endswith(f"{qua[1]} (so với hôm nay)")
    assert "lần sắp tới" in dong[2] and toi[0] in dong[2] and dong[2].endswith(f"{toi[1]} (so với hôm nay)")


def test_no_year_adds_note_and_lunar_this_year_adds_both_occurrences():
    # lượt xác nhận 09/11 (A chọn (b)): hỏi tháng 11 "Tết năm nay" ⇒ model gọi Tết sắp tới là "năm nay" ⇒ code nêu cả hai lần + ghi chú, dù model gửi năm nào
    now = _vn(2026, 11, 9)
    khong_nam = nl.ket_qua("am", 1, 1, 0, False, now).splitlines()
    assert khong_nam[-1] == nl.GHI_CHU_NAM and "17/02/2026" in khong_nam[1] and "06/02/2027" in khong_nam[2]
    for nam in (2026, 2027):
        dong = nl.ket_qua("am", 1, 1, nam, False, now, cau="Tết năm nay rơi vào ngày nào vậy?").splitlines()
        assert dong[-1] == nl.GHI_CHU_NAM
        assert any("lần gần nhất" in d and "17/02/2026" in d and "đã qua 265 ngày" in d for d in dong)
        assert any("lần sắp tới" in d and "06/02/2027" in d and "còn 89 ngày nữa" in d for d in dong)
    # có năm, câu không nói "năm nay" ⇒ như cũ (một dòng, không ghi chú); "năm nay" với ngày dương ⇒ không đổi
    assert nl.ket_qua("am", 1, 1, 2027, False, now, cau="Tết năm 2027 là thứ mấy?").splitlines()[1:] == [
        "Ngày được hỏi (âm lịch 1/1/2027): Thứ Bảy, 06/02/2027 dương lịch — ngày 1 tháng Giêng âm lịch, năm Đinh Mùi — còn 89 ngày nữa (so với hôm nay)"]
    assert nl.GHI_CHU_NAM not in nl.ket_qua("duong", 2, 9, 2026, False, now, cau="2/9 năm nay là thứ mấy?")


@pytest.mark.parametrize("cau, co", [
    ("Hôm nay là thứ hai à?", True), ("Thứ 7 này đi Đại Nội được không?", True), ("Chiều 15/1 có gì?", True),
    ("Ngày 2/9/2026 có miễn vé không?", True), ("Đi vào thứ Bảy được không?", True),
    ("Sang năm lễ hội làng rơi vào thứ mấy?", True), ("Bước sang năm 1945 triều Nguyễn thế nào?", False),
    ("Vua thứ ba triều Nguyễn là ai?", False), ("Lần thứ hai tổ chức là năm nào?", False), ("Mùa thứ hai của lễ hội?", False),
    ("Quán mở 24/7 không?", False), ("Uống 1/2 ly thôi", False), ("Đại Nội rộng bao nhiêu?", False),
])
def test_detector_skips_ordinals_and_fractions(cau, co):
    # review nhánh m-2: "thứ X" sau danh từ thứ tự và phân số "1/2", "24/7" không phải ngày (Golden 176 vẫn bật 9 câu — cả 9 là cụm ngày thật)
    assert nl.co_tu_ngay(cau) is co


@pytest.mark.parametrize("cau, co", [
    # số thứ tự của một mục trong danh sách vừa kể ⇒ KHÔNG phải thứ trong tuần
    ("Quán thứ hai bạn vừa kể ở đường nào?", False), ("Quán thứ 2 bạn vừa nói ở đường nào vậy?", False),
    ("Điểm thứ ba trong danh sách mở cửa mấy giờ?", False), ("Món thứ tư bạn kể là món gì?", False),
    ("Mình chưa chốt được chỗ thứ 3-4 đây, bà đi được ko?", False), ("Khách sạn thứ hai giá bao nhiêu?", False),
    # vẫn là chuyện ngày: thứ trong tuần, và "ngày / hôm thứ hai" (thứ Hai hoặc ngày 2 của lịch)
    ("Thứ hai tuần sau Đại Nội có mở không?", True), ("Ngày thứ hai của lịch đi những đâu?", True), ("Thứ bảy này có ca Huế không?", True),
    ("Hôm thứ ba mình sợ mệt, giảm tải giúp", True), ("Quán cà phê nào có nhạc sống tối thứ bảy?", True),
    ("Phố đi bộ mở những tối nào, chỉ thứ 7 hay tối mai CN cũng có?", True),
    ("Quán thứ hai có mở vào thứ hai không?", True),  # một câu có cả hai nghĩa ⇒ lần "thứ hai" sau mới là thứ trong tuần
])
def test_item_number_in_a_list_is_not_a_weekday(cau, co):
    assert nl.co_tu_ngay(cau) is co


def test_follow_up_after_an_item_number_question_does_not_get_the_date_step():
    """Bộ dò xét cả câu hỏi LIỀN TRƯỚC: "quán thứ hai…" từng làm lượt kế ("viết gọn lại") cũng nhận bước tính ngày và không được nhớ câu trả lời."""
    truoc = (("Quán thứ hai bạn vừa kể ở đường nào?", ""),)
    assert nl.co_tu_ngay_luot("Viết gọn lại giúp mình", truoc) is False
    assert nl.co_tu_ngay_luot("Còn quán thứ ba thì sao?", truoc) is False
    assert nl.co_tu_ngay_luot("Viết gọn lại giúp mình", (("Thứ hai tuần sau Đại Nội có mở không?", ""),)) is True


def test_stream_turn_calling_date_tool_has_no_search_status_and_passes_citation(deps):
    # review nhánh m-6: đường stream có gọi `ngay_lich` thật — không báo "đang tìm kho" cho công cụ này, câu chỉ trích nguồn ngày qua kiểm citation
    def kich_ban(n, kw):
        if n == 1:
            return [ngay_call("am", 1, 1, 2027)]
        so = re.findall(rf"\[Nguồn (\d+)\]\nTiêu đề: {re.escape(nl.TIEU_DE_NGUON)}", json.dumps(kw, ensure_ascii=False, default=str).replace("\\n", "\n"))
        return [answer(f"Mùng 1 Tết năm 2027 là thứ Bảy, 06/02/2027 [{so[-1]}].")]

    trace, events = chay(deps, "Mùng 1 Tết năm sau là thứ mấy?", generator(kich_ban), BAT, stream=True)
    stages = [d["stage"] for k, d in events if k == "status"]
    assert "searching" not in stages and stages.count("searched") == 1  # "searched" duy nhất là lần tìm đầu V0, không phải từ `ngay_lich`
    assert any(t["name"] == "ngay_lich" for t in trace.tools) and trace.citation_error is None


@pytest.mark.parametrize("cau, co_cong_cu", [("Tết năm nay là ngày nào?", True), ("Đại Nội rộng bao nhiêu?", False)])
def test_parallel_path_offers_date_tool_only_with_date_words(deps, cau, co_cong_cu):
    # review nhánh m-6: đường song song #6 (định tuyến chạy cùng phần trả lời) — phần trả lời nhận `ngay_lich` đúng như đường thường
    from llm.assistant import answer_turn_stream_parallel
    from llm.full_corpus_prompt import ROUTER_INSTRUCTIONS
    from llm.generator_openai_full_corpus import OpenAIFullCorpusGenerator
    from test_parallel_streaming_speed import Client, TimedResponses

    responses = TimedResponses(route="tro_ly_hue", router_delay=0, answer_delay=0)
    gen = OpenAIFullCorpusGenerator(client=Client(responses), model="probe")
    flags = dataclasses.replace(BAT, router=True, song_song_tra_loi=True)

    async def go():
        return [e async for e in answer_turn_stream_parallel(cau, *deps, gen, AnswerTrace(), flags)]

    asyncio.run(go())
    tra_loi = [c for c in responses.calls if not str(c.get("instructions", "")).startswith(ROUTER_INSTRUCTIONS[:80])]
    assert tra_loi and all(("ngay_lich" in tool_names(c)) is co_cong_cu for c in tra_loi)


@pytest.mark.parametrize("stream", [False, True])
def test_form_turn_never_gets_date_tool(deps, stream):
    # review nhánh m-6: lượt biểu mẫu "Lên kế hoạch" sinh một lần, không công cụ — kể cả khi cờ `ngay_lich` bật và câu hỏi trước có từ chỉ ngày
    from test_portal_routes import FORM, form_trace, run, tools_of, viet_theo_khung

    gen = generator(lambda n, kw: [answer(viet_theo_khung(kw))])
    query, trace = form_trace({"so_ngay": "2", "so_thich": "di_tich"}, (("Tuần sau mình đi Huế, có gì chơi?", ""),))
    run(deps, query, gen, dataclasses.replace(FORM, ngay_lich=True), trace, stream)
    (sent,) = gen.client.responses.calls
    assert tools_of(sent) == [] and not any(t["name"] == "ngay_lich" for t in trace.tools)


# ---------- T1 nhanh (plan `2026-11-10-phase-9-t1-nhanh-plan.md`): lịch code tính sẵn trước lần gọi model đầu ----------

def test_precomputed_lines_cover_only_forms_in_the_date_set():
    now = _vn(2026, 11, 10)  # Thứ Ba 10/11/2026 = 2/10 âm Bính Ngọ
    dong, n = nl.lich_san("Mùng 1 Tết năm 2027 là thứ mấy?", "", now)
    assert dong[0] == "Hôm nay (giờ Việt Nam): Thứ Ba, 10/11/2026 dương lịch — ngày 2 tháng 10 âm lịch, năm Bính Ngọ."
    assert dong[1].startswith("Ngày mai: Thứ Tư, 11/11/2026") and n == 1 and dong[-1] == nl.GHI_CHU_NAM
    assert any(d.startswith("Ngày được hỏi (âm lịch 1/1/2027): Thứ Bảy, 06/02/2027") for d in dong)
    tuan = nl.lich_san("Thứ 7 tuần sau là ngày bao nhiêu âm lịch?", "", now)[0]
    assert "Tuần sau — Thứ Bảy, 21/11/2026 (ngày 13 tháng 10 âm)." in tuan and len(tuan) == 2 + 7
    assert "Tuần này — Chủ nhật, 15/11/2026 (ngày 7 tháng 10 âm)." in nl.lich_san("Chủ nhật này là ngày bao nhiêu âm lịch?", "", now)[0]
    assert nl.lich_san("Rằm tháng tới là ngày nào dương lịch?", "", now)[0][2].startswith(
        "Rằm tháng tới (ngày 15 tháng 11 âm lịch): Thứ Tư, 23/12/2026 dương lịch")
    assert nl.lich_san("Hôm nay là ngày mấy âm lịch?", "", now) == (dong[:2], 0)  # chỉ hôm nay + mai


def test_lunar_dates_in_documents_need_lunar_marker_and_are_capped():
    now = _vn(2026, 11, 10)
    tai_lieu = ("Hội làng A: **mồng 10 tháng Giêng Âm lịch**. Lễ B: Rằm tháng Tư (15/4 Âm lịch). Hội C: ngày 12–14 tháng 2 Âm lịch. "
                "Hội D: tháng 3 Âm lịch. Ngày 2 tháng 9 năm 1945. Ngày 20 tháng 11. Rằm tháng năm nay.")  # chữ tự đặt (không chép kho)
    dong, n = nl.lich_san("Lễ hội này năm sau vào ngày nào?", tai_lieu, now)
    tl = [d.split(") — ")[0] for d in dong if d.startswith("Ngày âm trong tài liệu") and "lần sắp tới" in d]
    assert n == 3 and tl == ["Ngày âm trong tài liệu (âm lịch 10/1", "Ngày âm trong tài liệu (âm lịch 15/4", "Ngày âm trong tài liệu (âm lịch 12/2"]
    # review C M-1: "mùng N tháng <số>" không có chữ "âm" thường là ngày dương (Quốc khánh 2/9) ⇒ không đổi; có "âm" / tháng viết chữ / "rằm" ⇒ đổi
    assert nl.lich_san("Mùng 2 tháng 9 năm nay ở Huế có gì?", "Ngày mồng 2 tháng 9 năm 1945.", now)[1] == 0
    assert nl.lich_san("Mùng 2 tháng 9 âm lịch là ngày nào?", "", now)[1] == 1
    assert nl.lich_san("Rằm tháng 7 năm nay là ngày nào?", "", now)[1] == 1
    nhieu = " ".join(f"mồng {k} tháng Giêng" for k in range(1, 10)) + " mồng 1 tháng Giêng"
    assert nl.lich_san("Tết năm nay?", nhieu, now)[1] == nl.SO_NGAY_AM_TOI_DA  # Tết (câu hỏi) trước, trùng 1/1 bỏ, tối đa 6


@pytest.mark.parametrize("cau, ten, ngay, sau", [
    ("Lễ B năm nay rơi vào ngày nào?", "năm âm lịch nay (Bính Ngọ, âm lịch 15/4/2026)", "31/05/2026", "đã qua 163 ngày"),
    ("Sang năm lễ B rơi vào thứ mấy?", "năm âm lịch sau (Đinh Mùi, âm lịch 15/4/2027)", "20/05/2027", "còn 191 ngày nữa"),
])
def test_this_or_next_year_named_in_question_gets_its_own_line(cau, ten, ngay, sau):
    # lượt đo 10/11 (Y2, A chọn (a)): "năm nay" với ngày âm đã qua ⇒ model gọi lần sắp tới là "năm nay" ⇒ code ghi thẳng ngày của năm âm được nói
    dong = nl.lich_san(cau, "Lễ B: Rằm tháng Tư (15/4 Âm lịch).", _vn(2026, 11, 10))[0]
    (d,) = [x for x in dong if ten in x]
    assert ngay in d and d.endswith(f"{sau} (so với hôm nay)")


def _chu_gui(kw) -> str:
    return json.dumps(kw, ensure_ascii=False, default=str).replace("\\n", "\n")


@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize("cau, history, co_lich", [
    ("Hôm nay là ngày mấy âm lịch?", (), True),                                              # lượt đầu
    ("Còn chùa Thiên Mụ thì sao?", (("Tối nay Đại Nội có mở cửa không?", "…"),), True),   # lượt có lịch sử: câu hỏi liền trước có từ chỉ ngày
    ("Đại Nội rộng bao nhiêu?", (), False),                                                  # không từ chỉ ngày ⇒ như cũ
])
def test_first_model_call_already_has_the_date_source(deps, cau, history, co_lich, stream):
    # WORKFLOW §4c: mỗi loại lượt — lần gọi đầu đã có nguồn "Lịch hệ thống"; trả lời trích nguồn đó ngay (không gọi công cụ) vẫn qua kiểm citation
    gui = []

    def kich_ban(n, kw):
        gui.append(_chu_gui(kw))
        so = re.findall(rf"\[Nguồn (\d+)\]\nTiêu đề: {re.escape(nl.TIEU_DE_NGUON)}", gui[-1])
        return [answer(f"Hôm nay là ngày âm như nguồn [{so[-1]}]." if so else "Mình chưa rõ.")]

    trace, _ = chay(deps, cau, generator(kich_ban), BAT, history, stream)
    assert len(gui) == 1 and ("Hôm nay (giờ Việt Nam):" in gui[0]) is co_lich
    assert any(t["name"] == "lich_san" for t in trace.tools) is co_lich and not any(t["name"] == "ngay_lich" for t in trace.tools)
    if co_lich:
        assert trace.citation_error is None and trace.cited[-1].title == nl.TIEU_DE_NGUON
