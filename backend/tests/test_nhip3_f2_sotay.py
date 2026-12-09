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
