"""Kiểm thử thuần offline ($0) cho `api.ui_cards`, phát SSE `ui_card` và vệ sinh `BanDoLich` / `ui_cards` FE."""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import math
import re
import time
from pathlib import Path
from types import SimpleNamespace

from api import ui_cards as ui_cards_mod
from api.docx_export import ANH_BAI_MAP, image_src_for_article
from api.routes import chat_stream as stream_mod
from api.routes.chat_metrics import STREAM_METRIC_FIELDS, new_metrics_dict
from api.routes.chat_stream import StreamEvents, stream_answer_events
from api.ui_cards import ALLOWED_KINDS, MAX_UI_CARDS, UI_CARDS_ENV, build_ui_cards, is_ui_cards_enabled
from core.schema import CitationIntegrityError
from core.settings_loader import load_settings
from ingestion.source_state import discover_full_corpus_files
from llm import corpus_catalog as lk
from llm import distances as kc
from llm import itinerary_v2 as lt2
from llm import place_cards as thn
from llm import weather_forecast as tt
from llm.assistant import AnswerTrace
from llm.full_corpus_prompt import INSUFFICIENT_ANSWER
from retrieval.full_corpus_context import PackedSource

REPO_ROOT = Path(__file__).resolve().parents[2]
IMAGED_ARTICLES = (
    "festivals/festival/Festival Huế.md",
    "festivals/festival/Hội vật làng Sình.md",
    "festivals/festival/Hội vật làng Thủ Lễ.md",
    "festivals/festival/Lễ Ban Sóc triều Nguyễn.md",
    "festivals/festival/Festival Nghề truyền thống Huế.md",
)
_BANNED_OTA = ("booking" + ".com", "ago" + "da", "trave" + "loka")
_CITATION_INLINE_RE = re.compile(r"\[\s*(?:nguồn\s*)?\d+\s*\]", re.IGNORECASE)


def _mini_flags(*, include_notes: bool = True, extra_places: int = 0) -> SimpleNamespace:
    cum = {"kinh_thanh": "Kinh thành và bờ bắc sông Hương", "thuy_xuan": "Tây nam — lăng và đồi thông"}
    diem = [
        {
            "id": "dai_noi",
            "ten": "Đại Nội Huế [1]" if include_notes else "Đại Nội Huế",
            "cum": "kinh_thanh",
            "loai": ("di_tich",) if include_notes else (),
            "thoi_luong": "nua_buoi" if include_notes else "",
            "trong_nha": "ngoai_troi" if include_notes else "",
            "bac_thang": None,
            "buoi": ("sang", "chieu"),
            "nguon": "heritages/heritage/Đại Nội Huế.md",
            "uu_tien": {"chung": 1},
        },
        {
            "id": "lang_khai_dinh",
            "ten": "Lăng Khải Định",
            "cum": "thuy_xuan",
            "loai": ("di_tich",) if include_notes else (),
            "thoi_luong": "ngan" if include_notes else "",
            "trong_nha": "ca_hai" if include_notes else "",
            "bac_thang": "nhieu" if include_notes else None,
            "buoi": ("sang", "chieu"),
            "nguon": "heritages/heritage/Lăng Khải Định.md",
            "uu_tien": {"chung": 2},
        },
        {
            "id": "bao_tang_co_vat",
            "ten": "Bảo tàng Cổ vật Cung đình Huế",
            "cum": "kinh_thanh",
            "loai": ("di_tich",),
            "thoi_luong": "ngan",
            "trong_nha": "trong_nha",
            "bac_thang": None,
            "buoi": ("sang", "chieu"),
            "nguon": "heritages/heritage/Bảo tàng Cổ vật Cung đình Huế.md",
            "uu_tien": {"chung": 1},
        },
        {
            "id": "cung_an_dinh",
            "ten": "Cung An Định",
            "cum": "kinh_thanh",
            "loai": ("di_tich",),
            "thoi_luong": "ngan",
            "trong_nha": "trong_nha",
            "bac_thang": "vua",
            "buoi": ("sang", "chieu"),
            "nguon": "heritages/heritage/Cung An Định.md",
            "uu_tien": {"chung": 2},
        },
        {
            "id": "duyet_thi_duong",
            "ten": "Duyệt Thị Đường",
            "cum": "kinh_thanh",
            "loai": ("le_hoi_nghe_thuat",),
            "thoi_luong": "ngan",
            "trong_nha": "trong_nha",
            "bac_thang": None,
            "buoi": ("sang", "chieu"),
            "nguon": "heritages/heritage/Duyệt Thị Đường.md",
            "uu_tien": {"chung": 3},
        },
        {
            "id": "nha_hat_extra",
            "ten": "Không gian Nghệ thuật Huế",
            "cum": "kinh_thanh",
            "loai": ("le_hoi_nghe_thuat",),
            "thoi_luong": "ngan",
            "trong_nha": "trong_nha",
            "bac_thang": None,
            "buoi": ("sang", "chieu"),
            "nguon": "heritages/heritage/KhongGian.md",
            "uu_tien": {"chung": 9},
        },
    ]
    toa_do = {
        "dai_noi": (16.4685, 107.5764),
        "lang_khai_dinh": (16.3991, 107.5904),
        "bao_tang_co_vat": (16.4712, 107.5809),
        "cung_an_dinh": (16.4539, 107.6012),
        "duyet_thi_duong": (16.4701, 107.5788),
        "nha_hat_extra": (16.4622, 107.5911),
    }
    for i in range(extra_places):
        pid = f"diem_them_{i}"
        diem.append({
            "id": pid,
            "ten": f"Điểm thêm {i}",
            "cum": "kinh_thanh",
            "loai": ("chup_anh",),
            "thoi_luong": "ngan",
            "trong_nha": "ngoai_troi",
            "bac_thang": None,
            "buoi": ("sang",),
            "nguon": f"travel/places/{pid}.md",
            "uu_tien": {},
        })
        toa_do[pid] = (16.46 + i * 0.003, 107.57 + i * 0.003)

    bang = lt2.BangV2(
        diem=tuple(diem),
        theo_id={d["id"]: d for d in diem},
        cum=cum,
        uu_tien={},
        loai_hien=(),
        nhac_mua_chung=None,
        thu_tu_toi=(),
    )
    bang_kc = kc.BangKhoangCach(
        ten={d["id"]: d["ten"] for d in diem[:4]},
        ten_khac={d["id"]: () for d in diem[:4]},
        cap={
            "dai_noi|bao_tang_co_vat": {"km": 0.9, "phut": 4},
            "dai_noi|cung_an_dinh": {"km": 3.5, "phut": 10},
        },
        toa_do={d["id"]: toa_do[d["id"]] for d in diem[:4]},
    )
    quan_bang = {
        "kinh_thanh": [
            {
                "id": "q1",
                "ten": "Cà phê Phố Cổ",
                "loai": "ca_phe",
                "nguon": "kho",
                "bai_id": "foods/cafes/cafe_pho_co.md",
                "toa": (16.469, 107.579),
            },
            {
                "id": "q2",
                "ten": "Quán Ngoài Kho",
                "loai": "ca_phe",
                "nguon": "ngoai",
                "bai_id": None,
                "toa": (16.4692, 107.5792),
            },
        ]
    }
    return SimpleNamespace(
        bang_lich_v2=bang,
        toa_do_lich=toa_do,
        quan_toa_do=toa_do,
        quan_bang=quan_bang,
        khoang_cach_bang=bang_kc,
        the_noi_bang=None,
    )


def _parse_sse(chunks: list[bytes]) -> list[tuple[str, object]]:
    out = []
    for chunk in chunks:
        lines = chunk.decode("utf-8").strip("\n").split("\n")
        name = next(line[len("event: "):] for line in lines if line.startswith("event: "))
        data = "\n".join(line[len("data: "):] for line in lines if line.startswith("data: "))
        out.append((name, json.loads(data)))
    return out


def _assert_card_hygiene(cards: list[dict]) -> None:
    assert len(cards) <= MAX_UI_CARDS
    for card in cards:
        assert card["kind"] in ALLOWED_KINDS
    dumped = json.dumps(cards, ensure_ascii=False)
    assert not _CITATION_INLINE_RE.search(dumped), dumped
    lowered = dumped.lower()
    for bad in _BANNED_OTA:
        assert bad not in lowered, bad


def test_env_flag_defaults_off_and_accepts_truthy(monkeypatch):
    monkeypatch.delenv(UI_CARDS_ENV, raising=False)
    assert is_ui_cards_enabled() is False
    for val in ("", "0", "false", "no", "off"):
        monkeypatch.setenv(UI_CARDS_ENV, val)
        assert is_ui_cards_enabled() is False
    for val in ("1", "true", "TRUE", "yes"):
        monkeypatch.setenv(UI_CARDS_ENV, val)
        assert is_ui_cards_enabled() is True


def test_disabled_or_blocked_traces_return_empty():
    flags = _mini_flags()
    good = AnswerTrace(
        answer="So sánh Đại Nội và Lăng Khải Định.",
        tools=[{"name": "so_sanh_diem_den", "diem_1": "dai_noi", "diem_2": "lang_khai_dinh"}],
    )
    assert build_ui_cards(good, flags=flags) == []
    assert build_ui_cards(None, flags=flags, enabled=True) == []

    blocked_cases = [
        AnswerTrace(route="khan_cap", tools=good.tools),
        AnswerTrace(route="ngoai_pham_vi", tools=good.tools),
        AnswerTrace(fixed_outcome="emergency", tools=good.tools),
        AnswerTrace(fixed_outcome="out_of_scope", tools=good.tools),
        AnswerTrace(fixed_outcome="retracted", tools=good.tools),
        AnswerTrace(citation_error=CitationIntegrityError("missing"), tools=good.tools),
        AnswerTrace(tool_error=RuntimeError("boom"), tools=good.tools),
        AnswerTrace(route_error="err", tools=good.tools),
        AnswerTrace(clarify={"truong": []}, tools=good.tools),
        AnswerTrace(lap_lich_nhap={"trang_thai": "thieu_ngay"}, tools=good.tools),
        AnswerTrace(sua_the={"thay_doi": []}, tools=good.tools),
        AnswerTrace(answer=INSUFFICIENT_ANSWER, tools=good.tools),
    ]
    for trace in blocked_cases:
        assert build_ui_cards(trace, flags=flags, enabled=True) == [], trace


def test_compare_matrix_builds_drops_empty_columns_and_strips_citations():
    flags = _mini_flags(include_notes=True)
    trace = AnswerTrace(
        answer="Đối chiếu hai điểm [1].",
        tools=[
            {"name": "so_sanh_diem_den", "diem_1": "dai_noi", "diem_2": "lang_khai_dinh", "diem_3": "khong_co"},
            {"name": "so_sanh_diem_den", "diem_1": "dai_noi", "diem_2": "lang_khai_dinh", "lap": True},
        ],
    )
    cards = build_ui_cards(trace, flags=flags, enabled=True)
    _assert_card_hygiene(cards)
    comp = next(c for c in cards if c["kind"] == "compare_matrix")
    assert comp["columns"] == ["Tên", "Khu vực", "Nhóm", "Thời lượng gợi ý", "Ghi chú"]
    assert len(comp["rows"]) == 2
    assert comp["rows"][0]["Tên"] == "Đại Nội Huế"
    assert "nhiều bậc thang" in comp["rows"][1]["Ghi chú"]

    # Khi thiếu trường phụ, cột rỗng bị loại bỏ sạch.
    sparse_flags = _mini_flags(include_notes=False)
    sparse_cards = build_ui_cards(trace, flags=sparse_flags, enabled=True)
    sparse_comp = next(c for c in sparse_cards if c["kind"] == "compare_matrix")
    assert sparse_comp["columns"] == ["Tên", "Khu vực"]
    assert all(set(row.keys()) == {"Tên", "Khu vực"} for row in sparse_comp["rows"])

    # Dưới 2 điểm -> không dựng compare_matrix.
    one_trace = AnswerTrace(tools=[{"name": "so_sanh", "diem_1": "dai_noi", "diem_2": "khong_co"}])
    assert build_ui_cards(one_trace, flags=flags, enabled=True) == []


def test_inline_mini_map_filters_bounds_caps_at_8_and_handles_saved_itinerary():
    flags = _mini_flags(extra_places=10)
    all_ids = list(flags.bang_lich_v2.theo_id.keys())

    # Lịch lưu với 16 điểm (opt-in qua nguồn `lich-dang-co`) -> giới hạn 8 điểm, toạ độ hợp lệ trong Huế.
    cited_lich = (
        PackedSource(id=1, title="Lịch bạn đang có", source=lt2.NGUON_LICH_SOURCE, heading_path=(), excerpts=()),
    )
    saved_lich = {"khung": {"ngay": [{"buoi": {"sang": all_ids}}]}}
    trace_lich = AnswerTrace(lich_luu=saved_lich, cited=cited_lich)
    cards = build_ui_cards(trace_lich, flags=flags, enabled=True)
    _assert_card_hygiene(cards)
    assert len(cards) == 1 and cards[0]["kind"] == "inline_mini_map"
    assert cards[0]["map_href"] == "#/ban-do"
    assert len(cards[0]["points"]) == 8
    assert all({"id", "ten", "lat", "lon", "nhom"} == set(p.keys()) for p in cards[0]["points"])

    # Toạ độ ngoài Huế / NaN bị loại; < 2 điểm -> không dựng thẻ.
    bad_lich = AnswerTrace(
        lich={},
        lich_luu={
            "ban_do": [
                {"id": "hn", "ten": "Hà Nội", "toa_do": [21.0285, 105.8542]},
                {"id": "nan", "ten": "Lỗi", "toa_do": [math.nan, 107.58]},
                {"id": "ok", "ten": "Đại Nội", "toa_do": [16.4685, 107.5764]},
            ]
        },
    )
    assert build_ui_cards(bad_lich, flags=flags, enabled=True) == []

    # Opt-in chặt (G1-02): không rò bản đồ lịch cũ sang lượt thường, kể cả khi `lich_dang_co` / `lich_san` được bơm.
    for leak_trace in (
        AnswerTrace(lich_luu=saved_lich),
        AnswerTrace(route="tro_chuyen", lich_luu=saved_lich),
        AnswerTrace(route="tom_tat_hoi_thoai", lich_luu=saved_lich),
        AnswerTrace(tools=[{"name": "tim_kho"}], lich_luu=saved_lich),
        AnswerTrace(tools=[{"name": "tim_kho"}, {"name": "lich_dang_co"}], lich_luu=saved_lich),
        AnswerTrace(tools=[{"name": "lich_san"}], lich_luu=saved_lich),
        AnswerTrace(tools=[{"name": "tinh_ve"}], lich_luu=saved_lich),
    ):
        assert build_ui_cards(leak_trace, flags=flags, enabled=True) == [], leak_trace

    # So sánh 2 điểm kèm `lich_luu` (dù trích `lich-dang-co`) không trộn điểm lịch cũ vào bản đồ so sánh.
    cmp_with_lich = AnswerTrace(
        tools=[{"name": "so_sanh_diem_den", "diem_1": "dai_noi", "diem_2": "lang_khai_dinh"}],
        lich_luu=saved_lich,
        cited=cited_lich,
    )
    cmp_cards = build_ui_cards(cmp_with_lich, flags=flags, enabled=True)
    cmp_map = next(c for c in cmp_cards if c["kind"] == "inline_mini_map")
    assert {p["id"] for p in cmp_map["points"]} == {"dai_noi", "lang_khai_dinh"}

    # Qua `sources` đã dump bởi `SourceResponse` (mất khoá `source`), vẫn nhận ra `trace.cited` có `lich-dang-co`.
    serialized_sources = [{"id": 1, "title": "Lịch bạn đang có", "bai_id": None, "heading_path": [], "excerpts": []}]
    stream_map_cards = build_ui_cards(trace_lich, flags=flags, enabled=True, sources=serialized_sources)
    assert len(stream_map_cards) == 1 and stream_map_cards[0]["kind"] == "inline_mini_map"

    # Lượt đã có `lich_v2` (có `BanDoLich` riêng) không dựng trùng mini-map.
    with_v2 = AnswerTrace(lich_v2={"khung": {}}, lich_luu=saved_lich, cited=cited_lich)
    assert build_ui_cards(with_v2, flags=flags, enabled=True) == []

    # `gan_diem` kèm quán từ bảng công khai (bỏ quán ngoài kho).
    nearby = AnswerTrace(gan_diem=[{"diem": "dai_noi", "loai": "ca_phe", "dong": ()}])
    nearby_cards = build_ui_cards(nearby, flags=flags, enabled=True)
    assert len(nearby_cards) == 1
    names = [p["ten"] for p in nearby_cards[0]["points"]]
    assert "Đại Nội Huế" in names and "Cà phê Phố Cổ" in names and "Quán Ngoài Kho" not in names

    # Khớp qua `trace.cited` với `diem_toa_do`.
    cited_trace = AnswerTrace(
        cited=(
            PackedSource(
                id=1, title="Đại Nội Huế", source="heritages/heritage/Đại Nội Huế.md", heading_path=(), excerpts=(),
            ),
            PackedSource(
                id=2, title="Cung An Định", source="heritages/heritage/Cung An Định.md", heading_path=(), excerpts=(),
            ),
        )
    )
    cited_cards = build_ui_cards(cited_trace, flags=flags, enabled=True)
    map_card = next(c for c in cited_cards if c["kind"] == "inline_mini_map")
    assert {p["id"] for p in map_card["points"]} == {"dai_noi", "cung_an_dinh"}


def test_weather_swap_detects_rain_suggests_max_3_indoor_and_blocks_storm():
    flags = _mini_flags()
    du_bao = tt.DuBao(
        trang_thai="ok",
        ngay=[
            {"ngay": dt.date(2026, 12, 18), "tmin": 21, "tmax": 26, "xs": 20, "mua": 0.0},
            {"ngay": dt.date(2026, 12, 19), "tmin": 19, "tmax": 23, "xs": 85, "mua": 14.2},
            {"ngay": dt.date(2026, 12, 20), "tmin": 20, "tmax": 24, "xs": 65, "mua": 7.0},
        ],
        cap_nhat="09:00 18/12",
    )
    khoi = tt.khoi_du_bao(du_bao, 0, 2)
    trace_rain = AnswerTrace(
        tools=[{"name": "thoi_tiet", "trang_thai": "ok"}],
        thoi_tiet={"trang_thai": "ok", "khoi": khoi, "n_ngay": 3},
    )
    cards = build_ui_cards(trace_rain, flags=flags, enabled=True)
    _assert_card_hygiene(cards)
    assert len(cards) == 1
    card = cards[0]
    assert card["kind"] == "weather_swap"
    assert card["xac_suat_mua"] == 85
    assert "19/12" in card["ngay"]
    assert card["action_href"] == "#/len-ke-hoach"
    assert len(card["goi_y_trong_nha"]) == 3
    assert [g["id"] for g in card["goi_y_trong_nha"]] == ["bao_tang_co_vat", "cung_an_dinh", "duyet_thi_duong"]

    # Trời nắng -> không dựng thẻ.
    khoi_dry = tt.khoi_du_bao(du_bao, 0, 0)
    trace_dry = AnswerTrace(thoi_tiet={"trang_thai": "ok", "khoi": khoi_dry, "n_ngay": 1})
    assert build_ui_cards(trace_dry, flags=flags, enabled=True) == []

    # Lỗi dự báo -> không dựng thẻ.
    trace_err = AnswerTrace(thoi_tiet={"trang_thai": "loi", "khoi": None})
    assert build_ui_cards(trace_err, flags=flags, enabled=True) == []

    # Bão / lũ -> không gợi ý đổi điểm tham quan (G1-03: đủ các tín hiệu của `la_luot_nguy_hiem_bao_lu` & `CAU_BAO_LU`).
    for storm_trace in (
        AnswerTrace(thoi_tiet={"trang_thai": "ok", "khoi": khoi, "bao_lu": True}),
        AnswerTrace(thoi_tiet={"trang_thai": "ok", "khoi": khoi}, thoi_tiet_ctx={"bao_lu": True}),
        AnswerTrace(thoi_tiet={"trang_thai": "ok", "khoi": khoi}, thoi_tiet_ctx={"bao_lu_model": True}),
        AnswerTrace(thoi_tiet={"trang_thai": "ok", "khoi": khoi}, thoi_tiet_ctx={"bao_lu_cau": True}),
        AnswerTrace(thoi_tiet={"trang_thai": "ok", "khoi": khoi}, bao_lu_lan_dau=True),
        AnswerTrace(thoi_tiet={"trang_thai": "ok", "khoi": khoi}, notice=tt.CAU_BAO_LU),
        AnswerTrace(thoi_tiet={"trang_thai": "ok", "khoi": khoi}, thoi_tiet_noi=tt.CAU_BAO_LU),
        AnswerTrace(thoi_tiet={"trang_thai": "ok", "khoi": khoi}, history=(("Huế có bão không?", "Xem tin."),)),
    ):
        assert build_ui_cards(storm_trace, flags=flags, enabled=True) == [], storm_trace
    assert build_ui_cards(trace_rain, flags=flags, enabled=True, query="Huế có bão không?") == []

    # G1-04: `xs=None, mua >= MM_MUA_XEP` giữ nguyên `xac_suat_mua=None`, không bịa 60%.
    du_bao_no_xs = tt.DuBao(
        trang_thai="ok",
        ngay=[{"ngay": dt.date(2026, 12, 19), "tmin": 19, "tmax": 23, "xs": None, "mua": 12.0}],
        cap_nhat="09:00 18/12",
    )
    trace_no_xs = AnswerTrace(thoi_tiet={"trang_thai": "ok", "khoi": tt.khoi_du_bao(du_bao_no_xs, 0, 0), "n_ngay": 1})
    no_xs_cards = build_ui_cards(trace_no_xs, flags=flags, enabled=True)
    assert len(no_xs_cards) == 1 and no_xs_cards[0]["xac_suat_mua"] is None

    trace_struct_no_xs = AnswerTrace(
        thoi_tiet={"trang_thai": "ok", "ngay": [{"ngay": "19/12", "xs": None, "mua": 12.0, "tmin": 19, "tmax": 23}]}
    )
    struct_cards = build_ui_cards(trace_struct_no_xs, flags=flags, enabled=True)
    assert len(struct_cards) == 1 and struct_cards[0]["xac_suat_mua"] is None


def test_visual_evidence_tray_uses_anh_bai_map_caps_at_4_and_has_no_attribution():
    flags = _mini_flags()
    # Kiểm thật 5 bài có ảnh sạch trong `anh_bai_map.json`.
    for aid in IMAGED_ARTICLES:
        src = image_src_for_article(aid)
        assert src and src.startswith("/anh/") and src.endswith(".jpg"), aid

    cited = tuple(
        PackedSource(id=i + 1, title=f"Bài {i + 1} [{i + 1}]", source=aid, heading_path=(), excerpts=())
        for i, aid in enumerate(IMAGED_ARTICLES)
    ) + (
        PackedSource(id=99, title="Lặp", source=IMAGED_ARTICLES[0], heading_path=(), excerpts=()),
        PackedSource(id=100, title="Kín", source="sealed/secret.md", heading_path=(), excerpts=()),
    )
    cards = build_ui_cards(AnswerTrace(cited=cited), flags=flags, enabled=True)
    _assert_card_hygiene(cards)
    assert len(cards) == 1
    card = cards[0]
    assert card["kind"] == "visual_evidence_tray"
    assert len(card["items"]) == 4
    for item in card["items"]:
        assert set(item.keys()) == {"bai_id", "ten", "src", "href"}
        assert item["src"].startswith("/anh/") and item["src"].endswith(".jpg")
        assert item["href"].startswith("#/kham-pha/bai/")
        assert "sealed" not in item["bai_id"]
        assert "[" not in item["ten"]

    # Dưới 2 bài có ảnh -> không dựng thẻ.
    assert build_ui_cards(AnswerTrace(cited=(cited[0],)), flags=flags, enabled=True) == []

    # Xác nhận `anh_bai_map.json` không chứa khoá đánh dấu ảnh chưa chắc chắn (`kc`).
    anh_map = json.loads(ANH_BAI_MAP.read_text(encoding="utf-8"))
    anh_bai_js = (REPO_ROOT / "frontend/src/anhBai.js").read_text(encoding="utf-8")
    uncertain_keys = {
        m.group(1)
        for m in re.finditer(r"^\s*(k[0-9a-z]+)\s*:\s*\{([^}]+)\}", anh_bai_js, re.MULTILINE)
        if json.loads("{" + m.group(2).rstrip().rstrip(",") + "}").get("kc")
    }
    assert uncertain_keys and not (set(anh_map) & uncertain_keys)


def test_build_ui_cards_caps_at_2_when_all_4_trigger():
    flags = _mini_flags()
    trace = AnswerTrace(
        tools=[
            {"name": "so_sanh_diem_den", "diem_1": "dai_noi", "diem_2": "lang_khai_dinh"},
            {"name": "thoi_tiet", "trang_thai": "ok"},
        ],
        thoi_tiet={"trang_thai": "ok", "ngay": "Thứ Sáu 18/12", "xac_suat_mua": 80, "mo_ta": "Mưa vừa"},
        gan_diem=[{"diem": "dai_noi", "loai": "ca_phe", "dong": ()}],
        cited=(
            PackedSource(id=1, title="Festival Huế", source=IMAGED_ARTICLES[0], heading_path=(), excerpts=()),
            PackedSource(id=2, title="Hội vật làng Sình", source=IMAGED_ARTICLES[1], heading_path=(), excerpts=()),
        ),
    )
    cards = build_ui_cards(trace, flags=flags, enabled=True)
    _assert_card_hygiene(cards)
    assert len(cards) == 2
    assert [c["kind"] for c in cards] == ["compare_matrix", "weather_swap"]


def test_chat_stream_emits_ui_card_only_when_enabled_and_fails_open(monkeypatch):
    flags = _mini_flags()
    allowed_ids = frozenset(IMAGED_ARTICLES[:2])

    def _make_trace() -> AnswerTrace:
        return AnswerTrace(
            answer="Festival Huế rất đặc sắc [1][2].",
            cited=(
                PackedSource(id=1, title="Festival Huế", source=IMAGED_ARTICLES[0], heading_path=(), excerpts=()),
                PackedSource(id=2, title="Hội vật làng Sình", source=IMAGED_ARTICLES[1], heading_path=(), excerpts=()),
            ),
            tools=[{"name": "so_sanh_diem_den", "diem_1": "dai_noi", "diem_2": "lang_khai_dinh"}],
        )

    # 1. Mặc định tắt -> không phát `ui_card`.
    monkeypatch.delenv(UI_CARDS_ENV, raising=False)
    s_off = StreamEvents(new_metrics_dict(STREAM_METRIC_FIELDS), time.perf_counter(), bai_ids=allowed_ids, flags=flags)
    ev_off = _parse_sse(s_off.finish(_make_trace()))
    assert [n for n, _ in ev_off] == ["delta", "sources", "done"]

    # 2. Bật cờ -> phát `ui_card` sau `sources` và trước `done`.
    monkeypatch.setenv(UI_CARDS_ENV, "true")

    async def _gen():
        yield ("delta", "Festival Huế rất đặc sắc [1][2].")

    async def _run():
        stream = stream_answer_events(
            _gen(),
            _make_trace(),
            new_metrics_dict(STREAM_METRIC_FIELDS),
            time.perf_counter(),
            bai_ids=allowed_ids,
            flags=flags,
        )
        return [chunk async for chunk in stream]

    ev_on = _parse_sse(asyncio.run(_run()))
    names = [n for n, _ in ev_on]
    assert names[0] == "delta" and names[1] == "sources" and names[-1] == "done"
    card_events = [data for n, data in ev_on if n == "ui_card"]
    assert len(card_events) == 2
    assert names.index("sources") < names.index("ui_card") < names.index("done")

    # 3. Từ chối kho hoặc citation_error -> không phát `ui_card`.
    refusal_trace = _make_trace()
    refusal_trace.answer = INSUFFICIENT_ANSWER
    s_ref = StreamEvents(new_metrics_dict(STREAM_METRIC_FIELDS), time.perf_counter(), bai_ids=allowed_ids, flags=flags)
    ev_ref = _parse_sse(s_ref.finish(refusal_trace))
    assert not any(n == "ui_card" for n, _ in ev_ref)

    err_trace = _make_trace()
    err_trace.citation_error = CitationIntegrityError("bad")
    s_err = StreamEvents(new_metrics_dict(STREAM_METRIC_FIELDS), time.perf_counter(), bai_ids=allowed_ids, flags=flags)
    ev_err = _parse_sse(s_err.finish(err_trace))
    assert [n for n, _ in ev_err] == ["error", "done"]

    # 4. Fail-open: lỗi khi dựng `ui_card` không được làm gãy stream.
    def _boom(*_args, **_kwargs):
        raise RuntimeError("unexpected")

    monkeypatch.setattr(stream_mod, "build_ui_cards", _boom)
    s_fail = StreamEvents(new_metrics_dict(STREAM_METRIC_FIELDS), time.perf_counter(), bai_ids=allowed_ids, flags=flags)
    ev_fail = _parse_sse(s_fail.finish(_make_trace()))
    assert [n for n, _ in ev_fail] == ["delta", "sources", "done"]
    assert ev_fail[-1][1] == {"outcome": "success"}


def test_compare_matrix_parses_real_ticket_markdown_table_and_drops_bad_rows():
    """G1-01: 12/12 `Noi.ve` thật trong `the_noi_bang` được parse sạch có nhãn; không còn `|` hay `*` thô."""
    flags = _mini_flags()
    muc_luc = lk.nap_muc_luc(*discover_full_corpus_files(load_settings()))
    the_noi_bang = thn.dung_bang(muc_luc)
    ve_items = [n for n in the_noi_bang.noi if n.ve]
    assert len(ve_items) == 12
    for noi in ve_items:
        parsed = ui_cards_mod._format_ticket_note(noi.ve, ve_dau=the_noi_bang.ve_dau)
        assert parsed and "người lớn" in parsed and "trẻ em 7–12 tuổi" in parsed, (noi.rel, parsed)
        assert "|" not in parsed and "*" not in parsed, (noi.rel, parsed)

    flags.the_noi_bang = the_noi_bang
    trace = AnswerTrace(
        tools=[{"name": "so_sanh_diem_den", "diem_1": "dai_noi", "diem_2": "bao_tang_co_vat"}],
    )
    comp = next(c for c in build_ui_cards(trace, flags=flags, enabled=True) if c["kind"] == "compare_matrix")
    note_dn, note_bt = comp["rows"][0]["Ghi chú"], comp["rows"][1]["Ghi chú"]
    assert "người lớn 200.000 đồng, trẻ em 7–12 tuổi 40.000 đồng" in note_dn
    assert "người lớn 50.000 đồng, trẻ em 7–12 tuổi miễn phí" in note_bt
    assert "|" not in note_dn and "*" not in note_dn

    # Hàng Markdown hỏng/không khớp số cột -> bỏ qua phần vé, không in thô.
    flags.the_noi_bang = SimpleNamespace(
        ve_dau=the_noi_bang.ve_dau,
        noi=(SimpleNamespace(rel="heritages/heritage/Đại Nội Huế.md", ve="| sai | *nghiêng* |"),),
    )
    bad_comp = next(c for c in build_ui_cards(trace, flags=flags, enabled=True) if c["kind"] == "compare_matrix")
    assert "vé lẻ" not in bad_comp["rows"][0]["Ghi chú"]
    assert "|" not in bad_comp["rows"][0]["Ghi chú"] and "*" not in bad_comp["rows"][0]["Ghi chú"]


def test_empty_article_ids_fail_closed_builder_isolation_and_default_tables_cache(monkeypatch, tmp_path):
    """M-01, M-04, M-06: `article_ids=set()` đóng chặt; lỗi 1 builder không rơi thẻ sau; không cache `(None, None)`."""
    flags = _mini_flags()
    rain_trace = AnswerTrace(
        tools=[{"name": "thoi_tiet", "trang_thai": "ok"}],
        thoi_tiet={"trang_thai": "ok", "ngay": "19/12", "xac_suat_mua": 80, "mo_ta": "Mưa"},
    )
    cards = build_ui_cards(rain_trace, flags=flags, enabled=True, article_ids=set())
    assert len(cards) == 1
    assert all("href" not in item for item in cards[0]["goi_y_trong_nha"])

    # `chat_stream` với `bai_ids={}` (khi `kham_pha` rỗng) không được đảo thành `None`.
    monkeypatch.setenv(UI_CARDS_ENV, "true")
    rain_trace.answer = "Trời mưa."
    rain_trace.cited = ()
    stream = StreamEvents(new_metrics_dict(STREAM_METRIC_FIELDS), time.perf_counter(), bai_ids={}, flags=flags)
    ev = _parse_sse(stream.finish(rain_trace))
    ws = next(data for name, data in ev if name == "ui_card")
    assert all("href" not in item for item in ws["goi_y_trong_nha"])

    # `chat_stream` truyền `query` sang `build_ui_cards` để chặn `weather_swap` khi câu hỏi là bão/lũ.
    storm_s = StreamEvents(
        new_metrics_dict(STREAM_METRIC_FIELDS), time.perf_counter(), bai_ids={}, flags=flags, query="Huế có bão không?",
    )
    assert not any(name == "ui_card" for name, _ in _parse_sse(storm_s.finish(rain_trace)))

    # `sources` dict có `source` nhưng `bai_id=None` vẫn bị chặn khi `article_ids=set()`.
    raw_sources = [
        {"title": "A", "source": IMAGED_ARTICLES[0], "bai_id": None},
        {"title": "B", "source": IMAGED_ARTICLES[1], "bai_id": None},
    ]
    assert build_ui_cards(AnswerTrace(), flags=flags, enabled=True, sources=raw_sources, article_ids=set()) == []

    # M-06: 1 builder ném lỗi không làm rơi thẻ tiếp theo.
    both_trace = AnswerTrace(
        tools=[
            {"name": "so_sanh_diem_den", "diem_1": "dai_noi", "diem_2": "lang_khai_dinh"},
            {"name": "thoi_tiet", "trang_thai": "ok"},
        ],
        thoi_tiet={"trang_thai": "ok", "ngay": "19/12", "xac_suat_mua": 80, "mo_ta": "Mưa"},
    )
    monkeypatch.setattr(ui_cards_mod, "_build_compare_card", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("x")))
    isolated = build_ui_cards(both_trace, flags=flags, enabled=True)
    assert [c["kind"] for c in isolated] == ["weather_swap", "inline_mini_map"]

    # M-04: không cache `(None, None)` vĩnh viễn khi tệp chưa tồn tại ở lần gọi đầu.
    monkeypatch.setattr(ui_cards_mod, "_DEFAULT_TABLES_CACHE", None)
    missing = tmp_path / "missing.json"
    monkeypatch.setattr(ui_cards_mod, "_DEFAULT_DIEM_PATH", missing)
    assert ui_cards_mod._default_tables() == (None, None)
    assert ui_cards_mod._DEFAULT_TABLES_CACHE is None


def test_frontend_leaflet_guards_and_ui_cards_hygiene():
    bdl = (REPO_ROOT / "frontend/src/BanDoLich.jsx").read_text(encoding="utf-8")
    for token in (
        "map.stop()",
        "map.off()",
        "map._animatingZoom = false",
        "zoomAnimation: false",
        "fadeAnimation: false",
        "markerZoomAnimation: false",
        "map._loaded",
        "map._mapPane",
        "isConnected",
        "attributionControl: false",
    ):
        assert token in bdl, token
    assert bdl.index("map._animatingZoom = false") < bdl.index("map.off()") < bdl.index("map.stop()")

    cards_dir = REPO_ROOT / "frontend/src/components/ui_cards"
    mini_map = (cards_dir / "InlineMiniMapCard.jsx").read_text(encoding="utf-8")
    for token in (
        "zoomAnimation: false",
        "fadeAnimation: false",
        "markerZoomAnimation: false",
        "attributionControl: false",
        "map._animatingZoom = false",
        "map.off()",
        "map.stop()",
        "map.remove()",
        "[isDark, canRenderMap, nguon, pointsKey]",
    ):
        assert token in mini_map, token
    assert mini_map.index("map._animatingZoom = false") < mini_map.index("map.off()") < mini_map.index("map.stop()")

    css = (cards_dir / "ui_cards.css").read_text(encoding="utf-8")
    map_block = css[css.index(".uic-map-box {"):css.index("}", css.index(".uic-map-box {"))]
    for token in ("position: relative", "z-index: 0", "isolation: isolate"):
        assert token in map_block, token

    chat_jsx = (REPO_ROOT / "frontend/src/chat.jsx").read_text(encoding="utf-8")
    assert 'turn.outcome !== "out_of_scope" && !turn.tuChoiKho' in chat_jsx

    for path in sorted(cards_dir.iterdir()):
        text = path.read_text(encoding="utf-8")
        assert "dangerouslySetInnerHTML" not in text, path.name
        assert "data:" not in text, path.name
        lowered = text.lower()
        for bad in _BANNED_OTA:
            assert bad not in lowered, (path.name, bad)
        if path.suffix == ".css":
            assert "http://" not in text and "https://" not in text, path.name
