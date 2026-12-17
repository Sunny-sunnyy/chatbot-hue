"""Kiểm thử Nhịp 3 Bước 3A (`F2` link nén #s=..., QR .pptx/.docx, nguồn cuối .docx, mục Nơi ở gợi ý — 0 USD)."""
import io
import zipfile
from pathlib import Path

from api.docx_export import build_handbook_docx
from api.pptx_export import build_pptx_v2, build_v2_fallback_deck
from api.share_link import decode_share_token, encode_share_token, make_qr_png, share_url_for_itinerary
from llm import trip_handbook as st
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = REPO_ROOT / "frontend" / "public"


def _sample_itinerary() -> dict:
    return {
        "tham_so": {"so_ngay": 2, "kieu_di": "can_bang", "ngay_di": "2026-12-20"},
        "ngay": [
            {
                "ngay": 1,
                "muc": [
                    {
                        "id_muc": "n1-s-1",
                        "id_diem": "dai_noi",
                        "loai": "tham_quan",
                        "buoi": "sang",
                        "gio": "08:00 – 10:30",
                        "ten": "Đại Nội Huế",
                        "bai_id": "heritages/heritage/dai_noi.md",
                    },
                    {
                        "id_muc": "n1-c-1",
                        "id_diem": "chua_thien_mu",
                        "loai": "tham_quan",
                        "buoi": "chieu",
                        "gio": "14:00 – 15:30",
                        "ten": "Chùa Thiên Mụ",
                        "bai_id": "heritages/heritage/chua_thien_mu.md",
                    },
                ],
            },
            {
                "ngay": 2,
                "muc": [
                    {
                        "id_muc": "n2-s-1",
                        "id_diem": "lang_tu_duc",
                        "loai": "tham_quan",
                        "buoi": "sang",
                        "gio": "08:30 – 10:30",
                        "ten": "Lăng Tự Đức",
                        "bai_id": "heritages/heritage/lang_tu_duc.md",
                    },
                ],
            },
        ],
        "o_dau": {
            "khu": "Trung tâm bờ Nam sông Hương",
            "ly_do": "Thuận tiện di chuyển cả Kinh thành lẫn cụm lăng tẩm",
            "co_so": [
                {"ten": "Khách sạn Alba Spa", "sao": 3, "dia_chi": "29 Trần Quang Khải, Huế"},
                {"ten": "Homestay Vườn Xanh", "hang": "Homestay", "dia_chi": "Phường Phú Hội, Huế"},
            ],
        },
    }


def test_share_link_roundtrip_compact_under_350_chars():
    lich = _sample_itinerary()
    token = encode_share_token(lich)
    assert len(token) < 350
    decoded = decode_share_token(token)
    assert decoded is not None
    assert decoded["v"] == 1
    assert decoded["n"] == 2
    assert decoded["g"][0]["m"][0][2] == "Đại Nội Huế"
    assert decode_share_token("!!!invalid!!!") is None

    qr_buf = make_qr_png(share_url_for_itinerary(lich, "https://hue.id.vn/"))
    with Image.open(qr_buf) as im:
        assert im.format == "PNG"
        assert im.size[0] >= 80 and im.size[1] >= 80


def test_trip_handbook_appends_lodging_section_zero_usd_no_prices():
    lich = _sample_itinerary()
    outline = st.dan_y(lich)
    assert outline[-1]["id"] == "noi-o-goi-y"
    assert outline[-1]["loai"] == "luu_tru"
    assert outline[-1]["ten"] == "Nơi ở gợi ý trong lịch"

    blocks, sources = st.muc_luu_tru(lich["o_dau"])
    assert sources == []
    full_txt = " ".join((b.get("chu") or "") + " " + " ".join(b.get("gach") or ()) for b in blocks)
    assert "Khách sạn Alba Spa (3 sao)" in full_txt
    assert "Homestay Vườn Xanh (Homestay)" in full_txt
    assert "Hãy xem giá và phòng còn trống" in full_txt
    assert "VNĐ" not in full_txt and "triệu" not in full_txt

    # Không có o_dau ⇒ không thêm mục
    lich_no_lodging = {**lich, "o_dau": None}
    assert all(m["loai"] != "luu_tru" for m in st.dan_y(lich_no_lodging))


def test_pptx_cover_and_handbook_docx_embed_qr_and_sources():
    lich = _sample_itinerary()
    qr_url = share_url_for_itinerary(lich, "https://hue.id.vn/")

    # 1) PPTX cover QR
    deck = build_v2_fallback_deck(lich, "di_san")
    deck["slides"][0]["qr_url"] = qr_url
    pptx_bytes = build_pptx_v2(deck, ASSETS_DIR)
    with zipfile.ZipFile(io.BytesIO(pptx_bytes)) as zf:
        media = [n for n in zf.namelist() if n.startswith("ppt/media/")]
        assert any(n.endswith(".png") for n in media), "Thiếu ảnh QR PNG trong ppt/media/"
        slide1_xml = zf.read("ppt/slides/slide1.xml").decode("utf-8")
        assert "Quét xem lịch" in slide1_xml

    # 2) DOCX cover QR + mục Nơi ở gợi ý + Nguồn tham khảo cuối file
    lodging_blocks, _ = st.muc_luu_tru(lich["o_dau"])
    payload = {
        "tieu_de": "Sổ tay chuyến đi Huế 2 ngày",
        "so_ngay": 2,
        "qr_url": qr_url,
        "muc": [
            {
                "id": "n1-s-1",
                "loai": "diem",
                "ngay": 1,
                "buoi": "sang",
                "ten": "Đại Nội Huế",
                "gio": "08:00 – 10:30",
                "doan": [{"nhan": "Nên xem", "kieu": "gach", "gach": ["Ngọ Môn và Điện Thái Hòa [1]."]}],
                "nguon": [{"id": 1, "title": "Đại Nội Huế"}],
            },
            {
                "id": "noi-o-goi-y",
                "loai": "luu_tru",
                "ngay": None,
                "buoi": None,
                "ten": "Nơi ở gợi ý trong lịch",
                "doan": lodging_blocks,
                "nguon": [],
            },
        ],
    }
    docx_bytes = build_handbook_docx(payload, ASSETS_DIR)
    with zipfile.ZipFile(io.BytesIO(docx_bytes)) as zf:
        media = [n for n in zf.namelist() if n.startswith("word/media/")]
        assert any(n.endswith(".png") for n in media), "Thiếu ảnh QR PNG trong word/media/"
        doc_xml = zf.read("word/document.xml").decode("utf-8")
        assert "Quét mã QR" in doc_xml
        assert "Nơi ở gợi ý trong lịch" in doc_xml
        assert "Khách sạn Alba Spa (3 sao)" in doc_xml
        assert "Nguồn tham khảo" in doc_xml
        assert "Đại Nội Huế" in doc_xml
        assert "CC BY" not in doc_xml and "Wikimedia" not in doc_xml


def test_frontend_share_route_stateless_and_f5_clean():
    route_js = (REPO_ROOT / "frontend" / "src" / "route.js").read_text(encoding="utf-8")
    assert 'startsWith("#s=")' in route_js
    assert 'page: "chia-se"' in route_js
    lich_jsx = (REPO_ROOT / "frontend" / "src" / "LichV2.jsx").read_text(encoding="utf-8")
    assert "NutChepLink" in lich_jsx and "Chép link" in lich_jsx


def test_b05_muc_luu_tru_maps_khu_code_to_ten_khu_capitalized():
    """B05: `muc_luu_tru` ánh xạ mã `khu` qua `TEN_KHU` (viết hoa chữ cái đầu), không lộ mã nội bộ trong `.docx`."""
    o_dau = {
        "khu": "loi_do_thi_hai_bo_song_huong",
        "ly_do": "Gần nhiều điểm trung tâm.",
        "co_so": [{"ten": "Khách sạn Test", "sao": 3, "dia_chi": "1 Lê Lợi, Huế"}],
    }
    blocks, _ = st.muc_luu_tru(o_dau)
    chu = blocks[0]["chu"]
    assert "loi_do_thi_hai_bo_song_huong" not in chu
    assert chu.startswith("Trung tâm, hai bờ sông Hương")


def test_b06_decode_share_token_rejects_zlib_bomb_and_enforces_limit():
    import base64
    import zlib

    from api.share_link import MAX_DECOMPRESSED_BYTES

    def _wrap(raw: bytes) -> str:
        return base64.urlsafe_b64encode(zlib.compress(raw, level=9)).decode("ascii").rstrip("=")

    assert decode_share_token(_wrap(b"A" * 500_000)) is None
    prefix = b'{"v":1,"g":[],"p":"'
    suffix = b'"}'
    exact = prefix + b"a" * (MAX_DECOMPRESSED_BYTES - len(prefix) - len(suffix)) + suffix
    assert len(exact) == MAX_DECOMPRESSED_BYTES
    assert decode_share_token(_wrap(exact)) is not None
    over = prefix + b"a" * (MAX_DECOMPRESSED_BYTES - len(prefix) - len(suffix) + 1) + suffix
    assert len(over) == MAX_DECOMPRESSED_BYTES + 1
    assert decode_share_token(_wrap(over)) is None


def test_b13_export_and_handbook_qr_url_prefer_public_base_url(monkeypatch):
    from types import SimpleNamespace

    from api.routes import export as r_export
    from api.routes import handbook as r_handbook
    from api.share_link import PUBLIC_BASE_URL_ENV, public_base_url
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setenv(PUBLIC_BASE_URL_ENV, "https://hue.id.vn")
    assert public_base_url("http://evil.invalid/") == "https://hue.id.vn"
    lich = _sample_itinerary()
    seen: list[str] = []

    def _fake_pptx(deck, _assets):
        seen.append(deck["slides"][0]["qr_url"])
        return b"PK-pptx"

    def _fake_docx(payload, _assets):
        seen.append(payload["qr_url"])
        return b"PK-docx"

    monkeypatch.setattr(r_export, "build_pptx_v2", _fake_pptx)
    monkeypatch.setattr(r_export, "build_saved_itinerary", lambda _s, _f: (lich, {}))
    monkeypatch.setattr(r_handbook, "build_handbook_docx", _fake_docx)
    monkeypatch.setattr(r_handbook, "build_saved_itinerary", lambda _s, _f: (lich, {}))

    class _Store:
        def get_itinerary_and_rev(self, _cid):
            return {"khung": {}}, "rev1"

        def get_handbook_cache(self, _cid, _rev):
            return {"muc": []}

    app = FastAPI()
    app.include_router(r_export.router)
    app.include_router(r_handbook.router)
    app.state.conversations = _Store()
    app.state.assistant_flags = SimpleNamespace(
        xuat_pptx=True,
        slide_designer=True,
        slide_designer_cfg={"use_llm": False},
        so_tay=True,
        lich_trinh_v2=True,
    )
    with TestClient(app, base_url="http://evil.invalid") as client:
        client.cookies.set("conversation_id", "cid1")
        assert client.get("/api/lich/pptx?rev=rev1").status_code == 200
        assert client.get("/api/so_tay/docx?rev=rev1").status_code == 200
        monkeypatch.delenv(PUBLIC_BASE_URL_ENV, raising=False)
        assert client.get("/api/lich/pptx?rev=rev1").status_code == 200
    assert seen[0].startswith("https://hue.id.vn/#s=")
    assert seen[1].startswith("https://hue.id.vn/#s=")
    assert seen[2].startswith("http://evil.invalid/#s=")
