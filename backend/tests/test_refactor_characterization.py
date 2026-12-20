"""Offline ($0) characterization tests locking behavior and contracts before Mức 2A + PA2 refactor."""

import datetime as dt
import hashlib
import json

from agents import AgentOutputSchema
from api.app import app
from api.routes.chat import METRIC_FIELDS
from core.settings_loader import load_settings
from llm import assistant as ast_mod
from llm import generator_openai_full_corpus as gen_mod
from llm import itinerary_lodging as ltl
from llm import itinerary_v2 as v2
from llm import schedule_edit as sl
from llm.freeform_planning import LapLichTuDoOutput
from llm.generation import schemas as gen_schemas
from llm.generator_openai_full_corpus import OpenAIFullCorpusGenerator
from openai import AsyncOpenAI

EXPECTED_INSTRUCTION_SHA256: dict[str, tuple[int, str]] = {
    "answer_agent": (2971, "0c6c792e0f6709fff5845d8b5bbfba71d46c69533f0171dd2dab55d479ade7e2"),
    "router_agent": (3488, "f98ab5935b33b4338e0310d4d106e96b1437f84f4e04b37df2426be7e9788888"),
    "router_history_agent": (3580, "332d4cbf7083bfbdded44ed8571ebd580d68c10bc912ff14b8e596a364aa9be7"),
    "chat_agent": (781, "0d29d02ca669710edc6dbdf7c545bc8d481d23f7a16f9bff36259109af819d06"),
    "router_search_agents.v1": (3820, "03d71dcd7a485eb82a9b89161496048e42e4b9090bdcf6ea0bf74a6764e8e6bc"),
    "router_search_agents.v3": (4057, "58cef24ae010e7b37ed5c0599fb4ef3165d2a697a998e4db505495025f92f9d2"),
    "assistant_instructions": (3578, "d0c087e9c2142f87df5a3455a193c09f515b229c2724f43d6d722295686a92a3"),
    "assistant_agent": (3578, "d0c087e9c2142f87df5a3455a193c09f515b229c2724f43d6d722295686a92a3"),
    "assistant_history_instructions": (3970, "5d6e103ffc079747a032329303d5d5c7b04faa4c247b102cc4c90c4a9a09e90c"),
    "assistant_history_agent": (3970, "5d6e103ffc079747a032329303d5d5c7b04faa4c247b102cc4c90c4a9a09e90c"),
    "assistant_instructions_nhieu_y": (3636, "0309a396debe807fd2d9bc823eb710ba1d7d0eee6874bcf0fdcfc3bf796c0c5d"),
    "assistant_agent_nhieu_y": (3636, "0309a396debe807fd2d9bc823eb710ba1d7d0eee6874bcf0fdcfc3bf796c0c5d"),
    "assistant_history_instructions_nhieu_y": (
        4028,
        "4a9339da4bff6645dba0d64957fdfba65b4bbc1a0f7a1d7392f2a80af4bcc387",
    ),
    "assistant_history_agent_nhieu_y": (
        4028,
        "4a9339da4bff6645dba0d64957fdfba65b4bbc1a0f7a1d7392f2a80af4bcc387",
    ),
    "bieu_mau_agent": (1727, "47019d50fc2b91a3e60263e16ae0e248f956172fcce2874d0c5b6f6d649b332d"),
    "lich_v2_agent": (3532, "94a51fada9d16dbaf92203176d3f01f62a465f6eba2c67354026dc6c85c75c85"),
    "so_tay_agents.di_lai": (862, "2b42d0f7078a42d8fd6d3391f8e82bf38fb09c49edacfda74973703f390defd7"),
    "so_tay_agents.diem": (1393, "04e0dd8ab5b4980eace89a8e5df0935c17d4768f60b2f0db11c4159b8dcc7060"),
    "so_tay_agents.ho_so_dan_y": (559, "4e830e9f418195e4ca5b156f5b9acc31a8c551d2d9db27acd91a18857809df3d"),
    "so_tay_agents.ho_so_muc": (3431, "94e252ea43e88b462c5308e3f67452bd9f086bf6747d4b1533849d50f0ce5932"),
    "sua_lich_agent": (2392, "2288d2d8bff833839de4097d7b0791348b14f3fc49ac365acbab72be6d123487"),
    "sua_lich_cht_agent": (2608, "3a1ca61684ebcac81d44a6f85e5a94eaae3122ea05402cea354b4b1b175f301e"),
    "sua_lich_toi_agent": (2823, "4b3b86c15b1764febd7dd7ad7fa45ec91d1c96e021e03fa219c746da4cae433e"),
    "sua_lich_hoi_agent": (3068, "aa681f3a69abb56ead41c6708aed45b4b8640269c5c53eee7d29320b0d23a5ca"),
    "sua_lich_toi_hoi_agent": (3283, "a67735628a5177229e5a9929afc2d0174aa9f827e8f190278d0284cec6286f81"),
    "sua_lich_toi_hoi_bo_agent": (3219, "6f055aaadda0d2a80f7bdc0938ee06c8b628e57cd46d978bd5e384b77c1225ac"),
    "web_agent": (2153, "c1b643022f9ac845e5f835e8acd8311951bca09108152a57f059604025a13061"),
    "lap_lich_tu_do_agent": (2872, "f39a212511224f6de32797e06a350d37625f4f331b9a2a2e0195ae0ce07b6baf"),
}

EXPECTED_HTTP_API_ROUTES: dict[str, list[str]] = {
    "/api/anh/ung_vien": ["GET", "POST"],
    "/api/ban_do": ["GET"],
    "/api/bao_sai": ["POST"],
    "/api/cam_nang/{ma}": ["GET"],
    "/api/cam_nang/{ma}/loi_chao": ["POST"],
    "/api/cam_nang/{ma}/qr.png": ["GET"],
    "/api/chat": ["POST"],
    "/api/chat/stream": ["POST"],
    "/api/cho_o": ["GET"],
    "/api/conversation/new": ["POST"],
    "/api/feedback": ["POST"],
    "/api/ho_so": ["POST"],
    "/api/ho_so/chu_de": ["GET"],
    "/api/ho_so/docx": ["GET"],
    "/api/kham_pha": ["GET"],
    "/api/kham_pha/bai": ["GET"],
    "/api/lich/doi_mua": ["POST"],
    "/api/lich/hoan_tac": ["POST"],
    "/api/lich/pptx": ["GET", "POST"],
    "/api/lich_mau": ["GET"],
    "/api/so_tay": ["POST"],
    "/api/so_tay/docx": ["GET"],
    "/api/theo_doi": ["GET"],
    "/api/theo_doi/knowledge_gaps": ["GET"],
    "/api/theo_doi/knowledge_gaps/de_xuat.md": ["GET"],
    "/api/theo_doi/llm_turns": ["GET"],
    "/api/theo_doi/partners/{ma}/revoke": ["POST"],
    "/api/theo_doi/partners/{ma}/token": ["POST"],
    "/api/theo_doi/qr_scans": ["GET"],
    "/api/theo_doi/runtime": ["GET"],
    "/api/theo_doi/sessions": ["GET"],
    "/api/theo_doi/traces": ["DELETE", "GET"],
    "/api/thoi_tiet": ["GET"],
    "/api/tinh_nang": ["GET"],
}

EXPECTED_METRIC_FIELDS: tuple[str, ...] = (
    "outcome", "status_code", "refusal", "model", "input_tokens", "output_tokens",
    "reasoning_tokens", "cache_write_tokens", "cached_tokens", "n_context_sources",
    "n_cited_sources", "search_ms", "dense_ms", "rerank_ms", "rerank_applied", "context_ms", "generation_ms",
    "citation_ms", "total_ms", "route", "usd", "n_llm_calls", "llm_calls", "tools",
    "route_error", "emergency_by", "today", "kiem_so_go", "loi_kiem", "routing_ms",
    "n_history_turns", "history_tokens", "hoi_lai", "co_truong", "lich_trinh_ok",
    "lich_trinh_so_diem", "lich_trinh_kiem", "lich_trinh_buoc", "has_web_section",
    "web_outcome", "web_n_ket_qua", "web_n_ma", "web_kiem", "thoi_tiet", "turn_id",
    "git_sha",
)

EXPECTED_GOD_PUBLIC_SYMBOLS: dict[str, tuple[str, ...]] = {
    "llm/assistant.py": (
        "AnswerTrace", "AssistantFlags", "BACKEND_DIR", "BOOL_FIELDS", "MODEL_SEARCH_LIMIT",
        "NGUON_CHINH_THUC", "NOTICE_SOURCE_PREFIXES", "O_BIEU_MAU_V2", "ROUTE_INPUTS",
        "ROUTE_KHAN_CAP", "ROUTE_NGOAI_PHAM_VI", "ROUTE_TRO_CHUYEN", "ROUTE_TRO_LY_HUE",
        "SEARCH_VARIANTS", "SO_DOAN_MOI_VE", "STREAM_DRAIN_SECONDS", "TEN_CHAY_LAI",
        "TEN_CUU_MAX_TURNS", "TEN_VIET_LAI", "TEN_VIET_LAI_CAU", "TOOLS",
        "TRAN_PHAN_CAU_TIM", "TRAN_SO_VE_TIM", "answer_bieu_mau", "answer_query",
        "answer_turn", "answer_turn_stream", "answer_turn_stream_parallel", "bai_da_tim",
        "bo_cau_tu_choi_cuoi", "cac_phan_cau_tim", "cac_ve_tim", "cau_cho_web",
        "check_citations", "chi_y_thieu", "chu_cua_model", "co_y_thieu", "cong_web",
        "elapsed_ms", "gan_diem_for_turn", "go_cau_chua", "goi_y_luu_tru_for_turn",
        "hom_nay_vn", "khoang_cach_for_turn", "kiem_so_sau_khi_viet", "lich_cho_giao_dien",
        "lich_trinh_for_turn", "liet_ke_for_turn", "loi_bao_luoi_cuoi", "luoi_cuoi_bao",
        "luu_tru_cho_giao_dien", "mua_nang_for_turn", "nap_bang_lich", "ngay_lich_for_turn",
        "prepare_answer", "record_llm_calls", "search_into_trace", "set_notice",
        "so_sanh_for_turn", "so_y_thieu", "the_noi_sau_tim", "thoi_tiet_for_turn",
        "tim_kho", "tinh_ve_for_turn", "tool_for_turn", "turn_usd", "ve_y_thieu",
        "web_gate_open",
    ),
    "llm/schedule_edit/__init__.py": (
        "CAU_CHUA_HO_TRO", "CAU_HOI_THEM", "CAU_KHONG_DOI", "CAU_LY_DO", "CAU_LY_DO_NGAY",
        "CAU_TU_XEP", "CAU_VIEC_KHAC", "CHUA_HO_TRO", "HOI_THEM", "HanhDong", "HanhDongCHT",
        "HanhDongHoi", "HanhDongToi", "HanhDongToiHoi", "HanhDongToiHoiBo", "MAX_AP",
        "MAX_CHO_HOI", "MAX_HANH_DONG", "MAX_LUA_CHON", "MAX_TEN_XEP_LAI", "MA_LUAT_KHU",
        "MA_LUAT_KIN", "NHAC_NUT", "NHAN_BUOI", "NHAN_HANH_DONG", "NHAN_HOAN_TAC",
        "NHAN_TRUONG", "SoThich", "THU", "VIEC_KHAC", "ap", "cap_ngay_doi_cho",
        "cap_ngay_doi_cho_kem_hoi", "cau_goi_y", "cho_tu_xep", "chon_doi_toi", "dau_khung",
        "diem_dong_y_doi_cho", "doi_buoi_tu_cau", "doi_cho_ngay", "dong_y_chen_cau",
        "khop_ten", "la_viec_ngay_chua_lam", "loc_bo_thay", "loc_hanh_dong", "luu_tu_lich",
        "ly_do_giu_hang", "ngay_di_moi", "nut_bo_trong", "nut_hoan_tac", "nut_khong_doi",
        "nut_them", "so_ngay_co_trong_cau", "sua_ap", "ten_cua_diem", "ten_muc_o",
        "thay_doi", "tim_diem", "tin_nhan_hieu", "ung_vien_ten",
    ),
    "llm/generator_openai_full_corpus.py": (
        "ASSISTANT_MAX_TURNS", "AnswerOutput", "BIEU_MAU_REASONING", "CallLog", "CauLichOutput",
        "CauMuc", "DanYHoSoOutput", "DiLaiSoTayOutput", "GeneratedText",
        "MAX_VONG_CONG_CU_TOI_DA", "MucDanYHoSo", "MucDiemSoTayOutput", "MucHoSoOutput",
        "OpenAIFullCorpusGenerator", "ROUTER_OUTPUTS", "RouteOutput", "RouteSearchOutput",
        "RouteSplitOutput", "SO_TAY_OUTPUTS", "SuaLichOutput", "SuaLichOutputCHT",
        "SuaLichOutputHoi", "SuaLichOutputToi", "SuaLichOutputToiHoi",
        "SuaLichOutputToiHoiBo", "WebSectionOutput", "YSoTay", "call_entry",
        "input_cache_tokens", "max_turns_for", "parse_cau_lich", "parse_structured_output",
        "with_history",
    ),
    "llm/itinerary_v2/__init__.py": (
        "ANH_SRC", "ANH_TRANG", "BUOI", "BUOI_NGAY", "BangV2", "CAU_CHUA_DU_BAO",
        "CAU_GHI_CHU", "CAU_MUC_TOI_DA", "CAU_TOI", "COT_V8", "CUM_KE", "CUM_TOI",
        "CUM_XA", "CauStream", "DI_CUM_KE", "DI_CUNG_CUM", "DONG_TIEN_VE_CHUA_CO",
        "FRONTEND_PUBLIC", "GHI_CHU_TOI_NHE", "GIO_BAT_DAU", "GIO_KET_CHIEU_DAY",
        "GIO_KET_SANG_DAY", "HAN_CHE_BUOI_DAY", "HAN_CHE_KET_CHIEU", "HAN_CHE_KET_SANG",
        "HAN_CHE_NGAY_DAY", "KHE_TOI", "KIEU_DI_MAC_DINH", "LOAI_DIEM_THU_TU",
        "MM_MUA_XEP", "MUC_HAN_CHE", "MUC_NGUON_LICH", "NGHI_TRUA", "NGUONG_LOAI",
        "NGUONG_MUA", "NGUON_LICH_SOURCE", "NHAN_BUOI", "NHAN_KIEU_DI", "NHAN_LOAI",
        "NHAN_MUC", "PHUT", "PHUT_KHU", "QUY", "SO_NGAY_TOI_DA", "TEN_CHANG",
        "THU_TU_MUA", "TIEU_DE_NGUON_LICH", "TOI_DA_BUOI", "TRAN_PHUT_KHU", "TRONG_NHA",
        "ThamSoV2", "bai_cua_diem", "bu_phut_khu", "cau_du_phong", "cau_ngay_day",
        "cau_ngay_khu", "cau_sat_toi", "chang_khu", "chieu_sat_toi", "chon_cau",
        "chuan_ten", "co_suat_dien", "dat_gio", "dat_phut_khu", "diem_ban_ngay",
        "diem_v2", "doc_gio", "dong_lich_dang_co", "dong_minh_hieu_v2", "dt",
        "dung_lich", "dung_thu", "ghep_chu", "gio_ngay_day", "gio_toi_nhe", "in_gio",
        "in_thoi_luong", "kiem_cau", "kiem_doan_mo_ta", "kiem_khung_v2", "ltl",
        "moi_muc", "nap_bang_anh", "nap_bang_v2", "ngay_vuot_khu", "ngay_vuot_nhip",
        "o_dau_khung", "phut_di", "ql", "ra_phut", "tam_dung", "ten_cua",
        "thu_tu_xet", "tin_nhan_model", "tu_truong", "xep_v2",
    ),
}

EXPECTED_OUTPUT_SCHEMA_SHA256: dict[str, str] = {
    "HanhDong": "dfdb444f8ce943fbf8452b437f1e050d164ba827294f17d3c308eacbfbdc8c34",
    "HanhDongCHT": "07f4ded4eeb52285ecd87e3601d79e166493ef4a5a54af8c096958f9d71cf5ef",
    "HanhDongToi": "5b5350a895054bfec0669bfc8998f5e186b5002f997dd4dd1664be288e5d4929",
    "HanhDongHoi": "3b7c3c094f3c1ed8ad6eb99c6272e6f9769ed4254866b6e5fa6f6829b8cf5c0d",
    "HanhDongToiHoi": "87d889230c5b757696eca1284469ac6b58df3728955c727fe2e00c0d6c5c68fb",
    "HanhDongToiHoiBo": "a3f130cc1c68dd70ce5ca5caa8bf4282fc59b9f48b45cfdd48d047f3ac803521",
    "AnswerOutput": "23064a38bcd731655ee822a56868fa2bb1ad7d912d44186e1eb04d01f383c668",
    "WebSectionOutput": "ecc9b82521d76b205b8e044409e27b467a6420231ad8d041c127d59d45dfa79b",
    "CauMuc": "f1914f0785c56ecfefd5b1d1c5574bcf723233b3da80299d897bedfd622f981d",
    "CauLichOutput": "27ba59f79fec3aacbf89db1413bad5d6a842cf51f3e2bf095b6395af78bebfc3",
    "RouteOutput": "3dcb1b27dbafc9a8e69f13683391153e75aae8ff0d719e3cd33f6bec3eab337f",
    "RouteSearchOutput": "6aba5a47253cf12ab88cad43cc679f54bc8bea768a0e7676cb087377ba79563f",
    "RouteSplitOutput": "9259c5808958a17b645e7ef23d9326c61ae6de7b1401828ffd7a984b0a1da2ee",
    "YSoTay": "6837dd635df8c689d8f952f8f6a77df1150cf30328fc7737cf7d6b0d0f9ea2a4",
    "MucDiemSoTayOutput": "9d0f0fe14407cdf496e20fe70a5f2e3ef9c03967f54fe0d45948030e7180ad1b",
    "DiLaiSoTayOutput": "b38ac61b57c03d1f7b3778ef291e9e05ce08fecf662781b29f786790668193dc",
    "MucDanYHoSo": "9913aeddc6245949b6295e2b9c8b9a47f658274086a8f949c45c7b685e2bfdd6",
    "DanYHoSoOutput": "849e5804ffc9e0e373b8a51fd9403030c96b0f796b09deeb9e61ce2953f9b785",
    "MucHoSoOutput": "604c8b97e0b89a66e20f4440a210317e178dc3233934721fb7f1476867e08c5a",
    "SuaLichOutput": "dba425a7b5d309ea40ef814228a5a5e5705da5250ddec0d67dcba5c8ccd9ec7b",
    "SuaLichOutputCHT": "01a2df04280496f6676bfc0c411421e7cfeed6cdae2b4ece8e51e12705b8671f",
    "SuaLichOutputToi": "b4116220a1761b99cad44d8e0598f88482d3196e295fc8d3b4c6ac27770b0c67",
    "SuaLichOutputHoi": "07a992620017efdbd52fb58c45285e2c265559ba1cb2d0fc5c3e559c26cda2cb",
    "SuaLichOutputToiHoi": "ef5a0322e5cc26e35cf2b024a89495a2ed77f98b49a59645a4b3aed9b311c7fe",
    "SuaLichOutputToiHoiBo": "44db9d1c4c318e8a14b3c4943f24bc6da13207d568060cfe2f22bf18973324a7",
    "LapLichTuDoOutput": "26c62869c1acd9e6f4704563c9067f8a89b19e27d8ce28936fe5954d1bd41740",
}

EXPECTED_CALLER_REEXPORTS: dict[str, tuple[str, ...]] = {
    "llm/assistant.py": (
        "CallLog", "GenerationError", "GeneratorNotReadyError", "INSUFFICIENT_ANSWER",
        "MAY_HAVE_CHANGED_NOTICE", "PackedSource", "so_y", "so_y_gpt6",
    ),
    "llm/generator_openai_full_corpus.py": ("GenerationError", "MAX_HANH_DONG"),
}


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _pt(
    pid: str,
    ten: str,
    cum: str,
    loai: tuple[str, ...],
    buoi: tuple[str, ...] = ("sang", "chieu"),
    tl: str = "ngan",
    gio: str = "07:00 – 17:30",
    bac_thang: str | None = None,
    quan_the: bool = False,
) -> dict:
    return {
        "id": pid, "ten": ten, "cum": cum, "loai": list(loai), "gio_mo_cua": gio,
        "nguon": f"heritages/{pid}.md", "buoi": list(buoi), "quan_the": quan_the,
        "luu_y": None, "ten_khac": [], "thoi_luong": tl, "trong_nha": "ca_hai",
        "bac_thang": bac_thang, "uu_tien": 1,
    }


def _synthetic_schedule_fixture() -> tuple[v2.BangV2, dict, dict]:
    diem = (
        _pt("dai_noi", "Đại Nội Huế", "kinh_thanh", ("di_tich", "chup_anh"), tl="nua_buoi", quan_the=True),
        _pt("chua_thien_mu", "Chùa Thiên Mụ", "kim_long", ("di_tich", "thien_nhien")),
        _pt("lang_tu_duc", "Lăng Tự Đức", "thuy_xuan", ("di_tich", "thien_nhien"), tl="nua_buoi", quan_the=True),
        _pt("lang_khai_dinh", "Lăng Khải Định", "thuy_xuan", ("di_tich",), bac_thang="nhieu", quan_the=True),
        _pt("lang_minh_mang", "Lăng Minh Mạng", "lang_xa", ("di_tich", "thien_nhien"), tl="nua_buoi", quan_the=True),
        _pt("quoc_hoc", "Trường Quốc Học Huế", "bo_nam", ("di_tich", "chup_anh")),
        _pt("cho_dong_ba", "Chợ Đông Ba", "kinh_thanh", ("am_thuc",)),
        _pt("doi_vong_canh", "Đồi Vọng Cảnh", "thuy_xuan", ("thien_nhien", "chup_anh")),
        _pt("song_huong", "Công viên ven sông Hương", "bo_nam", ("thien_nhien", "chup_anh"),
            buoi=("sang", "chieu", "toi")),
        _pt("ca_hue", "Ca Huế trên sông Hương", "bo_nam", ("le_hoi_nghe_thuat",), buoi=("toi",), gio="19:00 – 21:00"),
        _pt("pho_tay", "Phố Tây Huế", "bo_nam", ("am_thuc", "le_hoi_nghe_thuat"), buoi=("toi",), gio="18:00 – 23:00"),
        _pt("pho_di_bo", "Phố đi bộ Nguyễn Đình Chiểu", "bo_nam", ("am_thuc", "chup_anh"),
            buoi=("toi",), gio="18:00 – 22:00"),
        _pt("hanok", "Cà phê HANOK", "an_cuu", ("am_thuc",), buoi=("toi",), gio="19:00 – 22:30"),
    )
    cum = {
        "kinh_thanh": "Kinh thành", "kim_long": "Kim Long", "thuy_xuan": "Thủy Xuân",
        "lang_xa": "Lăng xa", "bo_nam": "Bờ nam", "an_cuu": "An Cựu", "nam_xa": "Nam xa",
    }
    uu_tien = {
        "chung": ["dai_noi", "chua_thien_mu", "quoc_hoc", "lang_tu_duc"],
        "di_tich": ["dai_noi", "lang_tu_duc", "chua_thien_mu", "lang_minh_mang"],
        "am_thuc": ["cho_dong_ba", "quoc_hoc"],
        "thien_nhien": ["chua_thien_mu", "doi_vong_canh", "song_huong"],
        "le_hoi_nghe_thuat": ["ca_hue", "pho_tay"],
        "chup_anh": ["dai_noi", "quoc_hoc", "doi_vong_canh"],
    }
    bang = v2.BangV2(
        diem=diem, theo_id={d["id"]: d for d in diem}, cum=cum, uu_tien=uu_tien,
        loai_hien=("di_tich", "am_thuc", "thien_nhien", "chup_anh"),
        nhac_mua_chung=None, toi_nhe=("ca_hue", "pho_di_bo", "song_huong"),
        thu_tu_toi=("ca_hue", "pho_tay", "pho_di_bo", "hanok", "song_huong"),
    )
    luu_tru = {
        "cum_ve_khu": {
            "kinh_thanh": ltl.KHU_LOI, "bo_nam": ltl.KHU_LOI, "an_cuu": ltl.KHU_LOI,
            "kim_long": ltl.KHU_TAY, "thuy_xuan": ltl.KHU_TAY, "lang_xa": ltl.KHU_TAY,
            "nam_xa": ltl.KHU_BIEN,
        },
        "co_so": [
            {"ten": "Khách sạn A", "xep_hang": "5 sao", "khu": ltl.KHU_LOI, "nguon": "s/a.md", "dia_chi": "1 Lê Lợi"},
            {"ten": "Khách sạn B", "xep_hang": "3 sao", "khu": ltl.KHU_LOI, "nguon": "s/b.md", "dia_chi": "2 Lê Lợi"},
            {"ten": "Khách sạn C", "xep_hang": "1 sao", "khu": ltl.KHU_LOI, "nguon": "s/c.md", "dia_chi": "3 Lê Lợi"},
        ],
    }
    k3 = v2.xep_v2(bang, v2.ThamSoV2(3, kieu_di="can_bang", so_thich=("di_tich",)), ngay_bat_dau=dt.date(2026, 12, 1))
    return bang, luu_tru, sl.luu_tu_lich(k3, "2026-12-01", None)


def test_generator_instructions_byte_identical_sha256_offline(monkeypatch):
    for env_key in ("HUE_TRA_WEB", "HUE_SO_VET", "HUE_QDRANT_URL"):
        monkeypatch.delenv(env_key, raising=False)
    settings = load_settings(validate_private_paths=False)
    asst = settings["assistant"]
    on_count = sum(1 for v in asst.values() if isinstance(v, bool) and v) + (1 if settings["anh"]["bat"] else 0)
    off_count = sum(1 for v in asst.values() if isinstance(v, bool) and not v)
    assert (on_count, off_count) == (75, 10)

    gen = OpenAIFullCorpusGenerator(
        client=AsyncOpenAI(api_key="local-characterization-dummy-key", timeout=45, max_retries=0),
        model=settings["full_corpus_generation"]["model"],
        timeout=settings["full_corpus_generation"]["timeout_seconds"],
        router_timeout=asst["router_timeout_seconds"],
        max_turns=asst["so_vong_cong_cu"],
        noi_khac=bool(asst["noi_khac_tu_choi"]),
        siet_tro_chuyen=bool(asst["siet_tro_chuyen"]),
        kiem_du_bang_chung=bool(asst["kiem_du_bang_chung"]),
        dinh_tuyen_gpt6=bool(asst["dinh_tuyen_gpt6"]),
        tro_ly_cau_noi_gpt6=bool(asst["tro_ly_cau_noi_gpt6"]),
        noi_dung_dai_gpt6=bool(asst["noi_dung_dai_gpt6"]),
        ho_so_muc_reasoning=str(asst["ho_so_muc_reasoning"]),
    )

    actual: dict[str, str] = {
        "answer_agent": gen.answer_agent.instructions,
        "router_agent": gen.router_agent.instructions,
        "router_history_agent": gen.router_history_agent.instructions,
        "chat_agent": gen.chat_agent.instructions,
        **{f"router_search_agents.{k}": v.instructions for k, v in sorted(gen.router_search_agents.items())},
        "assistant_instructions": gen.assistant_instructions,
        "assistant_agent": gen.assistant_agent.instructions,
        "assistant_history_instructions": gen.assistant_history_instructions,
        "assistant_history_agent": gen.assistant_history_agent.instructions,
        "assistant_instructions_nhieu_y": gen.assistant_instructions_nhieu_y,
        "assistant_agent_nhieu_y": gen.assistant_agent_nhieu_y.instructions,
        "assistant_history_instructions_nhieu_y": gen.assistant_history_instructions_nhieu_y,
        "assistant_history_agent_nhieu_y": gen.assistant_history_agent_nhieu_y.instructions,
        "bieu_mau_agent": gen.bieu_mau_agent.instructions,
        "lich_v2_agent": gen.lich_v2_agent.instructions,
        **{f"so_tay_agents.{k}": v.instructions for k, v in sorted(gen.so_tay_agents.items())},
        "sua_lich_agent": gen.sua_lich_agent.instructions,
        "sua_lich_cht_agent": gen.sua_lich_cht_agent.instructions,
        "sua_lich_toi_agent": gen.sua_lich_toi_agent.instructions,
        "sua_lich_hoi_agent": gen.sua_lich_hoi_agent.instructions,
        "sua_lich_toi_hoi_agent": gen.sua_lich_toi_hoi_agent.instructions,
        "sua_lich_toi_hoi_bo_agent": gen.sua_lich_toi_hoi_bo_agent.instructions,
        "web_agent": gen.web_agent.instructions,
        "lap_lich_tu_do_agent": gen.lap_lich_tu_do_agent.instructions,
    }
    assert set(actual) == set(EXPECTED_INSTRUCTION_SHA256)
    for key, text in actual.items():
        assert isinstance(text, str) and text
        assert (len(text), _sha256(text)) == EXPECTED_INSTRUCTION_SHA256[key], f"Instruction drift in {key}"

    assert gen.assistant_instructions_for((), nhieu_y=False) == actual["assistant_instructions"]
    assert gen.assistant_instructions_for(("h",), nhieu_y=False) == actual["assistant_history_instructions"]
    assert gen.assistant_instructions_for((), nhieu_y=True) == actual["assistant_instructions_nhieu_y"]
    assert gen.assistant_instructions_for(("h",), nhieu_y=True) == actual["assistant_history_instructions_nhieu_y"]


def test_sua_lich_v2_sua_ap_deterministic_18_cases():
    bang, luu_tru, luu3 = _synthetic_schedule_fixture()
    cases = {
        # 1. Bo diem
        "01_bo_diem_fill": sl.ap(bang, luu3, [sl.HanhDong(loai="bo_diem", ten="Đại Nội Huế")]),
        "02_bo_diem_hoi_truoc_empty": sl.ap(
            bang, luu3, [sl.HanhDong(loai="bo_diem", ten="Đại Nội Huế")], them_hoi_truoc=True
        ),
        "03_bo_diem_unknown": sl.ap(bang, luu3, [sl.HanhDong(loai="bo_diem", ten="Tháp Eiffel")]),
        # 2. Them diem
        "04_them_diem_explicit_day": sl.ap(
            bang, luu3, [sl.HanhDong(loai="them_diem", ten="Đồi Vọng Cảnh", ngay=2, buoi="sang")], them_day=True
        ),
        "05_them_diem_hoi_truoc": sl.ap(
            bang, luu3, [sl.HanhDong(loai="them_diem", ten="Chợ Đông Ba")], them_hoi_truoc=True
        ),
        "06_them_diem_them_khong_the": sl.ap(
            bang, luu3, [sl.HanhDong(loai="them_diem", ten="Đồi Vọng Cảnh", ngay=1, buoi="sang")], them_khong_the=True
        ),
        # 3. Thay diem
        "07_thay_diem_card": sl.ap(bang, luu3, [sl.HanhDong(loai="thay_diem", ten="Đại Nội Huế")]),
        "08_thay_diem_button": sl.ap(bang, luu3, [], sua_chon={"cu": "dai_noi", "moi": "cho_dong_ba"}),
        "09_thay_diem_explicit": sl.ap(
            bang, luu3, [sl.HanhDong(loai="thay_diem", ten="Đại Nội Huế", ten_moi="Chợ Đông Ba")]
        ),
        # 4. Doi cho / doi buoi
        "10_doi_buoi_swap": sl.ap(bang, luu3, [sl.HanhDong(loai="doi_buoi", ten="Đại Nội Huế", ngay=1, buoi="chieu")]),
        "11_doi_buoi_hoi_truoc": sl.ap(
            bang, luu3, [sl.HanhDong(loai="doi_buoi", ten="Đại Nội Huế", ngay=1, buoi="chieu")], them_hoi_truoc=True
        ),
        # 5. Doi toi
        "12_doi_toi_bo_hoi_lai": sl.ap(
            bang, luu3, [sl.HanhDongToiHoiBo(loai="bo_diem", ten="Ca Huế trên sông Hương")], bo_toi_hoi_lai=True
        ),
        "13_doi_toi_bo_de_trong": sl.ap(
            bang, luu3,
            [sl.HanhDongToiHoiBo(loai="bo_diem", ten="Ca Huế trên sông Hương", cach_toi="de_trong")],
            bo_toi_hoi_lai=True,
        ),
        "14_doi_toi_goi_ten": sl.ap(
            bang, luu3, [sl.HanhDongToiHoiBo(loai="them_diem", ten="Cà phê HANOK", ngay=1, buoi="toi")],
            toi_goi_ten=True,
        ),
        # 6. Doi ngay / hang luu tru / so ngay
        "15_doi_ngay_di": sl.ap(
            bang, luu3, [sl.HanhDong(loai="doi_ngay_di")],
            ngay_moi={"ngay": dt.date(2026, 12, 10), "co_du_bao": True, "mua": {}},
        ),
        "16_doi_hang_o_cao": sl.ap(
            bang, luu3, [sl.HanhDong(loai="doi_hang_o", ngan_sach="cao")], luu_tru=luu_tru
        ),
        "17_doi_hang_o_missing": sl.ap(
            bang, luu3, [sl.HanhDong(loai="doi_hang_o", ngan_sach=None)], luu_tru=luu_tru
        ),
        "18_doi_so_ngay": sl.ap(bang, luu3, [sl.HanhDong(loai="doi_so_ngay", so_ngay=2)]),
    }
    expected_sha = {
        "01_bo_diem_fill": "c28f9c3e7f214b2c",
        "02_bo_diem_hoi_truoc_empty": "427fe44e93a69f15",
        "03_bo_diem_unknown": "6988da45c1ffce34",
        "04_them_diem_explicit_day": "3caeb9e640e3a5b3",
        "05_them_diem_hoi_truoc": "5867571ac13f981e",
        "06_them_diem_them_khong_the": "3f31f1df9d37a7b4",
        "07_thay_diem_card": "ee2346ded000d973",
        "08_thay_diem_button": "cc784c4ddc36daee",
        "09_thay_diem_explicit": "cc784c4ddc36daee",
        "10_doi_buoi_swap": "e6478b54b81355b2",
        "11_doi_buoi_hoi_truoc": "1e2d41ee26fe9591",
        "12_doi_toi_bo_hoi_lai": "c93819e70e279dcc",
        "13_doi_toi_bo_de_trong": "740621b678583e06",
        "14_doi_toi_goi_ten": "d0a22f25f971b2c6",
        "15_doi_ngay_di": "1b937f28199a3514",
        "16_doi_hang_o_cao": "55bd8fd7ab697f4d",
        "17_doi_hang_o_missing": "4c9ece71b872d3f2",
        "18_doi_so_ngay": "15db364d24b26601",
    }
    assert len(cases) >= 12
    for name, kq in cases.items():
        snap = sl.sua_ap(kq)
        raw = json.dumps(snap, ensure_ascii=False, sort_keys=True)
        assert _sha256(raw)[:16] == expected_sha[name], f"sua_ap mismatch on {name}: {raw}"


def test_external_contracts_routes_metrics_and_god_symbols():
    schema_paths = app.openapi()["paths"]
    api_routes = {
        path: sorted(m.upper() for m in methods)
        for path, methods in sorted(schema_paths.items())
        if path.startswith("/api/")
    }
    assert api_routes == EXPECTED_HTTP_API_ROUTES
    assert sorted(m.upper() for m in schema_paths.get("/health", {})) == ["GET"]
    assert tuple(METRIC_FIELDS) == EXPECTED_METRIC_FIELDS

    modules = {
        "llm/assistant.py": ast_mod,
        "llm/schedule_edit/__init__.py": sl,
        "llm/generator_openai_full_corpus.py": gen_mod,
        "llm/itinerary_v2/__init__.py": v2,
    }
    for rel_path, expected_syms in EXPECTED_GOD_PUBLIC_SYMBOLS.items():
        mod = modules[rel_path]
        for sym in expected_syms:
            assert hasattr(mod, sym), f"Missing public symbol {sym} on {rel_path}"
        for sym in EXPECTED_CALLER_REEXPORTS.get(rel_path, ()):
            assert hasattr(mod, sym), f"Missing re-export {sym} on {rel_path}"


def test_pydantic_output_schemas_byte_identical_sha256_offline():
    models = {
        "HanhDong": sl.HanhDong,
        "HanhDongCHT": sl.HanhDongCHT,
        "HanhDongToi": sl.HanhDongToi,
        "HanhDongHoi": sl.HanhDongHoi,
        "HanhDongToiHoi": sl.HanhDongToiHoi,
        "HanhDongToiHoiBo": sl.HanhDongToiHoiBo,
        "AnswerOutput": gen_schemas.AnswerOutput,
        "WebSectionOutput": gen_schemas.WebSectionOutput,
        "CauMuc": gen_schemas.CauMuc,
        "CauLichOutput": gen_schemas.CauLichOutput,
        "RouteOutput": gen_schemas.RouteOutput,
        "RouteSearchOutput": gen_schemas.RouteSearchOutput,
        "RouteSplitOutput": gen_schemas.RouteSplitOutput,
        "YSoTay": gen_schemas.YSoTay,
        "MucDiemSoTayOutput": gen_schemas.MucDiemSoTayOutput,
        "DiLaiSoTayOutput": gen_schemas.DiLaiSoTayOutput,
        "MucDanYHoSo": gen_schemas.MucDanYHoSo,
        "DanYHoSoOutput": gen_schemas.DanYHoSoOutput,
        "MucHoSoOutput": gen_schemas.MucHoSoOutput,
        "SuaLichOutput": gen_schemas.SuaLichOutput,
        "SuaLichOutputCHT": gen_schemas.SuaLichOutputCHT,
        "SuaLichOutputToi": gen_schemas.SuaLichOutputToi,
        "SuaLichOutputHoi": gen_schemas.SuaLichOutputHoi,
        "SuaLichOutputToiHoi": gen_schemas.SuaLichOutputToiHoi,
        "SuaLichOutputToiHoiBo": gen_schemas.SuaLichOutputToiHoiBo,
        "LapLichTuDoOutput": LapLichTuDoOutput,
    }
    assert set(models) == set(EXPECTED_OUTPUT_SCHEMA_SHA256)
    for name, cls in models.items():
        raw = json.dumps(AgentOutputSchema(cls).json_schema(), ensure_ascii=False, sort_keys=True)
        assert _sha256(raw) == EXPECTED_OUTPUT_SCHEMA_SHA256[name], f"JSON schema drift in {name}"
