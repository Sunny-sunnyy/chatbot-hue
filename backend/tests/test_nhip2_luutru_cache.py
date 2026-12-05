"""Offline ($0) tests cho Bước 2A Nhịp 2: Hạng #1 tam giác lưu trú 500k–1tr + Hạng #3 schema & Prompt Cache."""

import asyncio
import json
from types import SimpleNamespace

import tiktoken
from agents import function_tool
from llm import distances as kc
from llm import full_corpus_prompt as fcp
from llm import itinerary_lodging as ltl
from llm import itinerary_v2 as lt2
from llm import lodging_recommendations as gylt
from llm import place_comparison as ss
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.planning_flow import lich_extra
from llm.assistant_parts.postprocess import kiem_tra_luu_tru
from llm.assistant_parts.rewrite import goi_viet_lai
from llm.assistant_parts.tools_place import (
    gan_diem_for_turn,
    khoang_cach_for_turn,
    mua_nang_for_turn,
    nguon_khoang_cach_san,
    so_sanh_for_turn,
)
from llm.assistant_parts.tools_trip import goi_y_luu_tru_for_turn
from llm.assistant_parts.trace import AnswerTrace
from llm.assistant_parts.web_gate import web_gate_open
from llm.generation.agent_factory import _build_turn_tools
from llm.generation.schemas import AnswerOutput
from llm.generator_openai_full_corpus import OpenAIFullCorpusGenerator
from openai import AsyncOpenAI
from retrieval.full_corpus_context import PackedSource


def _bang_kc_mau(n: int = 40) -> kc.BangKhoangCach:
    ids = ["dai_noi", "lang_minh_mang", "chua_thien_mu", "lang_tu_duc"] + [f"diem_{i}" for i in range(4, n)]
    ten = {
        "dai_noi": "Đại Nội Huế",
        "lang_minh_mang": "Lăng Minh Mạng",
        "chua_thien_mu": "Chùa Thiên Mụ",
        "lang_tu_duc": "Lăng Tự Đức",
        **{f"diem_{i}": f"Điểm {i}" for i in range(4, n)},
    }
    ten_khac = {k: (("Hoàng Thành Huế",) if k == "dai_noi" else ()) for k in ids}
    cap = {
        "dai_noi|lang_minh_mang": {"km": 12.0, "phut": 25},
        "dai_noi|chua_thien_mu": {"km": 5.2, "phut": 12},
    }
    return kc.BangKhoangCach(ten=ten, ten_khac=ten_khac, cap=cap)


def _bang_v2_mau(n: int = 65) -> lt2.BangV2:
    diem = [
        {
            "id": "dai_noi",
            "ten": "Đại Nội Huế",
            "ten_khac": ["Hoàng Thành Huế"],
            "cum": "kinh_thanh",
            "buoi": ["sang", "chieu"],
            "thoi_luong": "nua_buoi",
            "trong_nha": "ca_hai",
            "bac_thang": "it",
            "uu_tien": {"chung": 1},
            "nguon": "heritages/heritage/dai_noi.md",
            "toi_nhe": False,
        },
        {
            "id": "lang_minh_mang",
            "ten": "Lăng Minh Mạng",
            "ten_khac": ["Hiếu Lăng"],
            "cum": "lang_tam",
            "buoi": ["sang", "chieu"],
            "thoi_luong": "nua_buoi",
            "trong_nha": "ngoai_troi",
            "bac_thang": "vua",
            "uu_tien": {"chung": 2},
            "nguon": "heritages/heritage/lang_minh_mang.md",
            "toi_nhe": False,
        },
        {
            "id": "bao_tang_co_vat",
            "ten": "Bảo tàng Cổ vật Cung đình Huế",
            "ten_khac": [],
            "cum": "kinh_thanh",
            "buoi": ["sang", "chieu"],
            "thoi_luong": "ngan",
            "trong_nha": "trong_nha",
            "bac_thang": "it",
            "uu_tien": {"chung": 3},
            "nguon": "heritages/heritage/bao_tang.md",
            "toi_nhe": False,
        },
    ]
    for i in range(3, n):
        diem.append(
            {
                "id": f"diem_mau_{i}",
                "ten": f"Điểm Mẫu {i}",
                "ten_khac": [],
                "cum": "kinh_thanh",
                "buoi": ["sang"],
                "thoi_luong": "ngan",
                "trong_nha": "trong_nha",
                "bac_thang": "it",
                "uu_tien": {"chung": 10 + i},
                "nguon": f"travel/places/diem_{i}.md",
                "toi_nhe": False,
            }
        )
    cum = {
        "kinh_thanh": {"ten": "Kinh thành", "vi_tri": "trung_tam"},
        "lang_tam": {"ten": "Lăng tẩm", "vi_tri": "phia_tay"},
    }
    return lt2.BangV2(
        diem=tuple(diem),
        theo_id={d["id"]: d for d in diem},
        cum=cum,
        uu_tien={},
        loai_hien={},
        nhac_mua_chung="",
    )


def _luu_tru_mau() -> dict:
    return {
        "co_so": [
            {
                "ten": "Khách sạn Thanh Lịch",
                "khu": ltl.KHU_LOI,
                "hang_sao": "vua",
                "xep_hang": "3 sao",
                "dia_chi": "33 Hai Bà Trưng, Huế",
                "cum_gan": "kinh_thanh",
                "nguon": "travel/services/Lưu trú ở Huế.md",
                "anh_trang": None,
                "anh": None,
            }
        ]
    }


# ---------- Hạng #1: Tam giác lưu trú 500k–1tr ----------


def test_hang1_kiem_tra_luu_tru_exempts_query_and_history_budgets_but_blocks_hallucinated_price():
    src = PackedSource(
        id=1,
        title=gylt.TIEU_DE_NGUON,
        heading_path=(gylt.MUC_NGUON,),
        excerpts=(gylt.NHAN, "1. **Khách sạn Thanh Lịch** (3 sao)"),
        source=gylt.NGUON_SOURCE,
    )
    gv = [{"khu": "trung_tam", "n": 1, "du_lieu": {"co_so": [{"ten": "Khách sạn Thanh Lịch"}]}}]

    # Khớp số tiền khách nêu trong query ("500k–1tr", "1 triệu", "500.000đ") -> hợp lệ
    tr_ok = AnswerTrace(so_nguon=[src], cited=(src,), goi_y_luu_tru=gv)
    kiem_tra_luu_tru(
        tr_ok,
        "Với tầm ngân sách 500k–1tr (500.000đ đến 1 triệu), bạn có thể chọn hạng 2–3 sao [1].",
        query="Gợi ý khách sạn Huế tầm 500k–1tr gần Đại Nội?",
    )
    assert tr_ok.citation_error is None

    # Khớp số tiền khách nêu ở lượt trước trong history -> hợp lệ
    tr_hist = AnswerTrace(
        so_nguon=[src],
        cited=(src,),
        goi_y_luu_tru=gv,
        history=(("Tìm phòng tầm 2 triệu một đêm", "Bạn muốn ở khu nào?"),),
    )
    kiem_tra_luu_tru(
        tr_hist,
        "Với mức khoảng 2 triệu, bạn xem các khách sạn 4 sao sau [1].",
        query="Gần sông Hương",
    )
    assert tr_hist.citation_error is None

    # Bịa mức giá mới không có trong query/history/nguồn -> vẫn bắt lỗi
    tr_bad = AnswerTrace(so_nguon=[src], cited=(src,), goi_y_luu_tru=gv)
    kiem_tra_luu_tru(
        tr_bad,
        "Khách sạn Thanh Lịch giá 850k/đêm [1].",
        query="Gợi ý khách sạn Huế tầm 500k–1tr?",
    )
    assert tr_bad.citation_error is not None
    assert "lodging price without source" in str(tr_bad.citation_error)

    # Không nhầm 500k VND với 500 USD
    tr_usd = AnswerTrace(so_nguon=[src], cited=(src,), goi_y_luu_tru=gv)
    kiem_tra_luu_tru(
        tr_usd,
        "Khách sạn giá khoảng 500 USD/đêm [1].",
        query="Gợi ý khách sạn tầm 500k?",
    )
    assert tr_usd.citation_error is not None


def test_hang1_web_gate_closed_when_goi_y_luu_tru_present_and_prompts_updated():
    flags = AssistantFlags(router=True, tim_them=True, tra_web=True)
    tr = AnswerTrace(
        answer=fcp.INSUFFICIENT_ANSWER,
        goi_y_luu_tru=[{"khu": "trung_tam", "n": 1, "du_lieu": {"co_so": [{"ten": "A"}]}}],
    )
    assert web_gate_open(tr, flags, object()) is False
    assert "goi_y_luu_tru" in fcp.LUAT_THIEU_DU_KIEN_CU_THE
    assert "goi_y_luu_tru" in fcp.LUAT_THIEU_DU_KIEN_CU_THE_NHIEU_Y

    text_out, _ = gylt.ket_qua_co_kieu(_luu_tru_mau(), _bang_v2_mau(5), khu="trung_tam")
    assert "kể cả mức ngân sách trong câu hỏi người dùng" not in text_out
    assert "tầm ngân sách khách nêu" in text_out


# ---------- Hạng #3: Prompt thresholds, Schema $defs/$ref + Fuzzy ID, Single Assistant Cache, Mask, Rewrite ----------


def test_hang3_sub_agent_prompts_exceed_1060_tokens_and_router_has_cache_key():
    enc = tiktoken.get_encoding("o200k_base")
    for name in ("ROUTER_INSTRUCTIONS_GPT6", "LICH_V2_LOI_DAN_GPT6", "HO_SO_MUC_LOI_DAN_GPT6"):
        toks = len(enc.encode(getattr(fcp, name)))
        assert toks >= 1060, f"{name} chỉ đạt {toks} tokens (< 1060)"

    gen = OpenAIFullCorpusGenerator(
        client=AsyncOpenAI(api_key="sk-test"),
        model="gpt-6-luna",
        dinh_tuyen_gpt6=True,
        noi_dung_dai_gpt6=True,
    )
    assert (gen.router_agent.model_settings.extra_args or {}).get("prompt_cache_key") == "hue_router_gpt6_v1"
    assert (gen.router_history_agent.model_settings.extra_args or {}).get("prompt_cache_key") == "hue_router_gpt6_v1"


def test_hang3_nine_tool_schema_compression_defs_ref_and_fuzzy_id_matching():
    enc = tiktoken.get_encoding("o200k_base")
    bang_kc = _bang_kc_mau(40)
    bang_v2 = _bang_v2_mau(65)
    luu_tru = _luu_tru_mau()

    async def fake_du_bao():
        return SimpleNamespace(trang_thai="ok", loi=None, ms=1.0, tu_cache=True, ngay=[])

    flags = AssistantFlags(
        tim_them=True,
        lich_trinh_bieu_mau=True,
        bang_lich={},
        len_ke_hoach_v2=True,
        du_bao=fake_du_bao,
        cong_cong_cu="linh_hoat",
        thoi_tiet=True,
        bao_lu_cong_cu=True,
        khoang_cach=True,
        khoang_cach_bang=bang_kc,
        ngay_lich=True,
        gan_diem=True,
        quan_bang={},
        quan_toa_do={"dai_noi": (16.469, 107.578)},
        liet_ke_bai=True,
        muc_luc=(),
        goi_y_mua_nang=True,
        so_sanh_diem_den=True,
        bang_lich_v2=bang_v2,
        the_noi_bang=None,
        goi_y_luu_tru=True,
        luu_tru_bang=luu_tru,
        toi_uu_dot2_va_viet_lai=True,
    )
    trace = AnswerTrace()
    extra = lich_extra("Hôm nay thời tiết Huế sao?", None, None, trace, None, None, flags)

    async def dummy_tim_kho(cau_tim: str) -> str:
        return ""

    state = {"liet_ke_con_luot": getattr(extra.get("liet_ke_fn"), "con_luot", None)}
    opt_fns = {k: v for k, v in extra.items() if k.endswith("_fn")}
    tools, _ = _build_turn_tools(
        tool_fn=dummy_tim_kho,
        state=state,
        con_luot_fn=None,
        con_vong_fn=None,
        vong_cuoi=None,
        canh_bao_vong=None,
        canh_bao_vong_con_lai=False,
        linh_hoat=True,
        toi_uu_dot2_va_viet_lai=True,
        optional_fns=opt_fns,
    )
    by_name = {t.name: t for t in tools}
    assert len(tools) == 9
    assert "$defs" in by_name["khoang_cach"].params_json_schema
    assert by_name["khoang_cach"].params_json_schema["properties"]["diem_a"] == {"$ref": "#/$defs/MaDiemKhoangCach"}

    grand_tokens = sum(
        len(enc.encode(t.description or "")) + len(enc.encode(json.dumps(t.params_json_schema, ensure_ascii=False)))
        for t in tools
    )
    assert grand_tokens < 5500, f"Tổng 9 tool còn {grand_tokens} tokens (>= 5500)"

    # Chuẩn hoá mờ tên tiếng Việt có/không dấu ở cả 5 tool
    assert kc.chuan_ma(bang_kc, "Đại Nội") == "dai_noi"
    assert kc.chuan_ma(bang_kc, "lang minh mang") == "lang_minh_mang"
    assert ss.chuan_ma_diem(bang_v2, "Hoàng Thành Huế") == "dai_noi"
    assert ss.chuan_ma_diem(bang_v2, "lang minh mang") == "lang_minh_mang"

    tr_kc = AnswerTrace()
    out_kc = asyncio.run(khoang_cach_for_turn(tr_kc, bang_kc)("Đại Nội", "lang minh mang"))
    assert "12" in out_kc and tr_kc.khoang_cach[-1]["diem_a"] == "dai_noi"

    tr_gd = AnswerTrace()
    asyncio.run(gan_diem_for_turn(tr_gd, bang_kc, {}, {"dai_noi": (16.469, 107.578)})("Hoàng Thành", "diem_tham_quan"))
    assert tr_gd.gan_diem[-1]["diem"] == "dai_noi"

    tr_mn = AnswerTrace()
    fn_mn = mua_nang_for_turn(tr_mn, "Trời mưa đi đâu?", bang_v2, bang_kc, fake_du_bao)
    asyncio.run(fn_mn("mua", "Đại Nội", "sang", None))
    assert tr_mn.tools[-1]["diem_goc"] == "dai_noi"

    tr_ss = AnswerTrace()
    out_ss = asyncio.run(so_sanh_for_turn(tr_ss, bang_v2, bang_kc, None)("Đại Nội", "lang minh mang"))
    assert "Đại Nội Huế" in out_ss and "Lăng Minh Mạng" in out_ss

    tr_lt = AnswerTrace()
    asyncio.run(goi_y_luu_tru_for_turn(tr_lt, luu_tru, bang_v2)("trung_tam", "Hoàng Thành Huế"))
    assert tr_lt.goi_y_luu_tru[-1]["gan_diem"] == "dai_noi"


def test_hang3_linh_hoat_unifies_assistant_prefix_and_key_and_masks_tools():
    bang_kc = _bang_kc_mau(6)
    bang_v2 = _bang_v2_mau(4)

    async def fail_du_bao():
        raise AssertionError("Masked tool must not call du_bao")

    flags = AssistantFlags(
        tim_them=True,
        du_bao=fail_du_bao,
        cong_cong_cu="linh_hoat",
        thoi_tiet=True,
        bao_lu_cong_cu=True,
        khoang_cach=True,
        khoang_cach_bang=bang_kc,
        ngay_lich=True,
        gan_diem=True,
        quan_bang={},
        quan_toa_do={"dai_noi": (16.469, 107.578)},
        liet_ke_bai=True,
        muc_luc=(),
        goi_y_mua_nang=True,
        so_sanh_diem_den=True,
        bang_lich_v2=bang_v2,
        goi_y_luu_tru=True,
        luu_tru_bang=_luu_tru_mau(),
        dinh_tuyen_gpt6=True,
        tro_ly_cau_noi_gpt6=True,
    )
    gen = OpenAIFullCorpusGenerator(
        client=AsyncOpenAI(api_key="sk-test"),
        model="gpt-6-luna",
        noi_khac=True,
        dinh_tuyen_gpt6=True,
        tro_ly_cau_noi_gpt6=True,
    )

    async def dummy_tim_kho(cau_tim: str) -> str:
        return ""

    # 1. Cả 4 tổ hợp (nhieu_y, history) ra đúng 1 instructions & 1 prompt_cache_key
    seen_instr = set()
    seen_keys = set()
    for nhieu_y in (False, True):
        for hist in ((), (("Chào", "Chào bạn"),)):
            tr = AnswerTrace(history=hist, nhieu_y=nhieu_y)
            extra = lich_extra("Đại Nội mở cửa mấy giờ?", None, None, tr, None, None, flags)
            ag, _, _ = gen._assistant_for(dummy_tim_kho, history=hist, **extra)
            seen_instr.add(ag.instructions)
            seen_keys.add((ag.model_settings.extra_args or {}).get("prompt_cache_key"))
    assert len(seen_instr) == 1
    assert seen_keys == {"hue_assistant_lh_v2_lt_81a_81b"}

    # 2. Mask, Don't Remove: danh sách tên 9 tool bất biến trong cả 3 trạng thái chặn
    base_names = [
        t.name
        for t in gen._assistant_for(
            dummy_tim_kho, **lich_extra("Đại Nội ở đâu?", None, None, AnswerTrace(), None, None, flags)
        )[0].tools
    ]
    tr_ngoai7 = AnswerTrace()
    ex_ngoai7 = lich_extra("Tháng sau Huế có lễ hội gì?", None, None, tr_ngoai7, None, None, flags)
    assert [t.name for t in gen._assistant_for(dummy_tim_kho, **ex_ngoai7)[0].tools] == base_names
    assert "7 ngày" in asyncio.run(ex_ngoai7["thoi_tiet_fn"]("du_bao", 0, 1))

    tr_bao = AnswerTrace()
    ex_bao = lich_extra("Bão số 5 đang vào Huế, nên đi đâu?", None, None, tr_bao, None, None, flags)
    assert [t.name for t in gen._assistant_for(dummy_tim_kho, **ex_bao)[0].tools] == base_names
    assert "bão" in asyncio.run(ex_bao["mua_nang_fn"]("mua", "dai_noi", "chieu", 0)).lower()

    tr_kc = AnswerTrace()
    nguon_khoang_cach_san(tr_kc, bang_kc, ("dai_noi", "chua_thien_mu"))
    ex_kc = lich_extra("Từ Đại Nội sang Chùa Thiên Mụ?", None, None, tr_kc, None, None, flags)
    assert [t.name for t in gen._assistant_for(dummy_tim_kho, **ex_kc)[0].tools] == base_names
    assert "Không gọi lặp lại nữa" in asyncio.run(ex_kc["khoang_cach_fn"]("dai_noi", "chua_thien_mu"))


def test_hang3_linh_hoat_nhieu_y_appends_user_hint_and_goi_viet_lai_reuses_turn_agent():
    captured_prompts = []

    class _FakeGen:
        async def generate_rewrite_with_agent(self, turn_agent, query, context, today=None, call_log=None, history=()):
            captured_prompts.append((turn_agent, query, context))
            return SimpleNamespace(text="Đã viết lại [1].", hit_max_turns=False, clarify=None, bao_vong_cuoi=False)

    dummy_agent = object()
    tr = AnswerTrace(
        turn_agent=dummy_agent,
        context_parts=["[1] Đại Nội\nMở cửa 7h–17h30."],
        so_nguon=[PackedSource(id=1, title="Đại Nội", heading_path=("Giờ",), excerpts=("7h",), source="a.md")],
    )
    fl = AssistantFlags(tim_them=True, cong_cong_cu="linh_hoat")
    asyncio.run(goi_viet_lai("Đại Nội mở mấy giờ?", _FakeGen(), tr, fl, None, None))
    assert len(captured_prompts) == 1 and captured_prompts[0][0] is dummy_agent
    assert tr.answer == "Đã viết lại [1]."

    # Kiểm tra trực tiếp generate_rewrite_with_agent đặt tool_choice="none" và giữ nguyên tools + instructions
    calls = []

    class _CaptureGen(OpenAIFullCorpusGenerator):
        async def _execute_agent(self, agent, user_prompt, expected_type, call_log=None):
            calls.append((agent, user_prompt))
            return SimpleNamespace(text="ok [1].")

    gen = _CaptureGen(client=AsyncOpenAI(api_key="sk-test"), model="gpt-6-luna")

    @function_tool
    async def dummy_tool(x: str) -> str:
        return x

    turn_ag = gen.assistant_history_agent.clone(tools=[dummy_tool])
    asyncio.run(gen.generate_rewrite_with_agent(turn_ag, "Hỏi?", "[1] Nguồn"))
    rewritten_ag, _ = calls[0]
    assert rewritten_ag.model_settings.tool_choice == "none"
    assert rewritten_ag.instructions == turn_ag.instructions
    assert len(rewritten_ag.tools) == 1

    # Kiểm tra generate_with_tools nối NHIEU_Y_USER_HINT vào cuối user prompt khi linh_hoat + nhieu_y
    run_inputs = []

    class _RunGen(OpenAIFullCorpusGenerator):
        async def _run(self, agent, user_prompt, call_log, timeout, **extra):
            run_inputs.append((agent.instructions, user_prompt))
            return SimpleNamespace(
                final_output=AnswerOutput(answer="Trả lời [1]."),
                raw_responses=[],
                last_response_id=None,
            )

    run_gen = _RunGen(client=AsyncOpenAI(api_key="sk-test"), model="gpt-6-luna")

    async def dummy_tim_kho(cau_tim: str) -> str:
        return ""

    asyncio.run(run_gen.generate_with_tools("Hỏi 2 ý?", dummy_tim_kho, linh_hoat=True, nhieu_y=True))
    assert run_inputs[0][0] == run_gen.assistant_history_agent.instructions
    assert run_inputs[0][1].endswith(fcp.NHIEU_Y_USER_HINT)
