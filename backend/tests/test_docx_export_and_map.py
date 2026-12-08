"""Tests for `.docx` export (Sổ tay + Hồ sơ), Esri 3-layer `/api/ban_do`, and `diem_gan` (0 USD)."""
import copy
import io
import json
import re
from pathlib import Path
from types import SimpleNamespace

from api.app import FRONTEND_CSP_BAN_DO, TILE_HOST, create_app
from api.conversations import ConversationStore
from api.docx_export import DOCX_MEDIA_TYPE
from api.routes.handbook import router as handbook_router
from api.routes.profiles import router as profiles_router
from docx import Document
from fastapi import FastAPI
from fastapi.testclient import TestClient
from ingestion.source_state import discover_full_corpus_files
from llm.assistant import AssistantFlags
from test_portal_routes import SETTINGS
from test_schedule_edit import _lich

CITATION_RE = re.compile(r"\[\s*(?:nguồn\s*)?\d+\s*\]", re.IGNORECASE)


def _extract_docx_text(doc: Document) -> str:
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)


def test_handbook_docx_export_embeds_images_and_strips_citations_and_attributions():
    flags = AssistantFlags.from_settings(SETTINGS)
    _, lich = _lich(n=2)
    lich["khung"]["ngay"][0]["buoi"]["sang"] = ["dai_noi"]
    lich["an_toan"] = "Cảnh báo bão lũ: theo dõi tin chính thức và gọi 112 khi khẩn cấp."

    app = FastAPI()
    app.include_router(handbook_router)
    app.state.assistant_flags = flags
    store = app.state.conversations = ConversationStore(len)
    app.state.retrieval_ready = True
    app.state.generator_ready = True

    doc_dai_noi = SimpleNamespace(
        id="heritages/heritage/Đại Nội Huế.md#0",
        text="Điện Thái Hòa là công trình trung tâm của Hoàng thành Huế.",
        metadata={
            "source": "heritages/heritage/Đại Nội Huế.md",
            "title": "Đại Nội Huế",
            "heading_path": ["Tổng quan"],
            "domain": "heritages",
            "evidence_parts": [
                {"role": "body", "text": "Điện Thái Hòa là công trình trung tâm.", "start": 0, "end": 1}
            ],
        },
    )
    doc_safety = SimpleNamespace(
        id="heritages/heritage/Đại Nội Huế.md#1",
        text="Mùa mưa bão sân gạch trơn trượt, du khách nên mang giày chống trượt và tránh leo bậc đá dốc.",
        metadata={
            "source": "heritages/heritage/Đại Nội Huế.md",
            "title": "Đại Nội Huế",
            "heading_path": ["Lưu ý an toàn"],
            "domain": "heritages",
            "evidence_parts": [{"role": "body", "text": "Mùa mưa bão sân gạch trơn trượt.", "start": 0, "end": 1}],
        },
    )
    app.state.retrieval_service = SimpleNamespace(
        search=lambda *a, **kw: SimpleNamespace(documents=[doc_dai_noi]),
        doan_cua_bai=lambda *a, **kw: [doc_dai_noi, doc_safety],
    )

    async def _viet_so_tay(kind, prompt, log):
        nums = [int(m) for m in re.findall(r"\[Nguồn\s+(\d+)\]", prompt)] or [1, 2]
        n1, n2 = nums[0], nums[-1]
        if kind == "diem":
            return {
                "nen_xem": [{"chu": f"Tham quan Điện Thái Hòa và Ngọ Môn [{n1}]", "nguon": [n1]}],
                "luu_y": [{"chu": f"Mùa mưa bão sân gạch trơn trượt, nên mang giày chống trượt [{n2}]", "nguon": [n2]}],
            }
        return {"di_lai": [{"chu": f"Có thể đi bộ hoặc xe điện quanh Kinh thành [{n1}]", "nguon": [n1]}]}

    app.state.generator = SimpleNamespace(provider="openai", client=None, viet_so_tay=_viet_so_tay)

    cid = store.ensure(None)
    rev1 = store.save_itinerary(cid, copy.deepcopy(lich))

    with TestClient(app) as client:
        client.cookies.set("conversation_id", cid)
        # Chưa stream POST /api/so_tay ⇒ 404 chua_co_so_tay
        missing = client.get(f"/api/so_tay/docx?rev={rev1}")
        assert missing.status_code == 404 and missing.json()["error"]["code"] == "chua_co_so_tay"

        # Stream xong ⇒ cache JSON được lưu và xuất .docx 0 USD
        sse_resp = client.post(f"/api/so_tay?rev={rev1}")
        assert sse_resp.status_code == 200
        cached = store.get_handbook_cache(cid, rev1)
        assert cached is not None and cached["itinerary_rev"] == rev1

        docx_resp = client.get(f"/api/so_tay/docx?rev={rev1}")
        assert docx_resp.status_code == 200
        assert docx_resp.headers["content-type"].startswith(DOCX_MEDIA_TYPE)
        assert 'filename="so-tay-hue.docx"' in docx_resp.headers["content-disposition"]

        doc = Document(io.BytesIO(docx_resp.content))
        assert len(doc.inline_shapes) >= 1
        full_text = _extract_docx_text(doc)
        assert "Đại Nội Huế" in full_text
        assert "Điện Thái Hòa" in full_text
        assert "Cảnh báo bão lũ" in full_text
        assert "Nguồn tham khảo" in full_text
        assert not CITATION_RE.search(full_text)
        for forbidden in ("tac_gia", "giay_phep", "CC BY", "Wikimedia", "Tác giả"):
            assert forbidden not in full_text

        # Đổi rev ⇒ rev cũ trả 409 lich_da_cu
        rev2 = store.save_itinerary(cid, copy.deepcopy(lich))
        assert rev2 != rev1
        stale = client.get(f"/api/so_tay/docx?rev={rev1}")
        assert stale.status_code == 409 and stale.json()["error"]["code"] == "lich_da_cu"


def test_profile_docx_export_embeds_images_and_preserves_safety_and_sources():
    import dataclasses
    flags = dataclasses.replace(AssistantFlags.from_settings(SETTINGS), ho_so_chu_de=True)
    app = FastAPI()
    app.include_router(profiles_router)
    app.state.assistant_flags = flags
    app.state.retrieval_ready = True
    app.state.generator_ready = True

    def _doan_bai(rel):
        return [
            SimpleNamespace(
                id=f"{rel}#0",
                text=f"Tổng quan lịch sử và kiến trúc của {rel}.",
                metadata={
                    "source": rel,
                    "title": Path(rel).stem,
                    "heading_path": ["Tổng quan"],
                    "domain": "heritages",
                    "evidence_parts": [{"role": "body", "text": "Tổng quan.", "start": 0, "end": 1}],
                },
            ),
            SimpleNamespace(
                id=f"{rel}#1",
                text="Mùa mưa bão bậc đá có thể trơn trượt, du khách nên cẩn thận và cấm tắm hồ.",
                metadata={
                    "source": rel,
                    "title": Path(rel).stem,
                    "heading_path": ["Lưu ý an toàn"],
                    "domain": "heritages",
                    "evidence_parts": [{"role": "body", "text": "Cấm tắm hồ.", "start": 0, "end": 1}],
                },
            ),
        ]

    app.state.retrieval_service = SimpleNamespace(doan_cua_bai=_doan_bai)

    async def _viet_so_tay(kind, prompt, log):
        if kind == "ho_so_dan_y":
            return {"muc": [{"tieu_de": "Các lăng tiêu biểu", "bai": [1, 2, 3, 4, 5]}]}
        return {
            "y": [
                {"chu": "Lăng Gia Long nằm giữa núi non trùng điệp [1]", "nguon": [1]},
                {"chu": "Mùa mưa bão bậc đá trơn trượt, cấm tắm hồ [2]", "nguon": [2]},
            ]
        }

    app.state.generator = SimpleNamespace(provider="openai", client=None, viet_so_tay=_viet_so_tay)

    with TestClient(app) as client:
        assert client.get("/api/ho_so/docx?ma=../etc").status_code == 404
        assert client.get("/api/ho_so/docx?ma=lang_tam").status_code == 404

        stream_resp = client.post("/api/ho_so", json={"ma": "lang_tam"})
        assert stream_resp.status_code == 200
        assert "lang_tam" in app.state.ho_so_dem_json

        docx_resp = client.get("/api/ho_so/docx?ma=lang_tam")
        assert docx_resp.status_code == 200
        assert docx_resp.headers["content-type"].startswith(DOCX_MEDIA_TYPE)
        assert 'filename="ho-so-lang_tam.docx"' in docx_resp.headers["content-disposition"]

        doc = Document(io.BytesIO(docx_resp.content))
        assert len(doc.inline_shapes) >= 1
        full_text = _extract_docx_text(doc)
        assert "Lăng tẩm các vua Nguyễn" in full_text
        assert "Lăng Gia Long" in full_text
        assert "Lưu ý an toàn" in full_text
        assert "Nguồn tham khảo" in full_text
        assert not CITATION_RE.search(full_text)
        for forbidden in ("tac_gia", "giay_phep", "CC BY", "Wikimedia", "Tác giả"):
            assert forbidden not in full_text


def test_esri_map_config_three_layers_and_article_diem_gan():
    flags = AssistantFlags.from_settings(SETTINGS)
    app = create_app(SETTINGS)
    app.state.assistant_flags = flags
    from api.routes.portal import load_explore_articles

    app.state.kham_pha = load_explore_articles(*discover_full_corpus_files(SETTINGS))
    client = TestClient(app)

    features = client.get("/api/tinh_nang").json()
    ban_do_cfg = features["ban_do"]
    assert ban_do_cfg["nha_cung_cap"] == "Esri"
    assert ban_do_cfg["tile"].startswith("https://services.arcgisonline.com/")
    assert ban_do_cfg["tile_toi"].startswith("https://services.arcgisonline.com/")
    assert ban_do_cfg["tile_toi_nhan"].startswith("https://services.arcgisonline.com/")
    assert TILE_HOST == "https://services.arcgisonline.com"
    assert FRONTEND_CSP_BAN_DO.count("https://") == 1 and TILE_HOST in FRONTEND_CSP_BAN_DO

    map_data = client.get("/api/ban_do").json()
    assert len(map_data["diem"]) == 41
    assert not any(flags.bang_lich_v2.theo_id[d["id"]].get("la_quan") for d in map_data["diem"])
    assert len(map_data["quan"]) == 55
    assert len(map_data["cho_o"]) == 166
    assert {d["bai_id"] for d in map_data["diem"] if d["bai_id"]} & {q["bai_id"] for q in map_data["quan"]} == set()
    for q in map_data["quan"]:
        assert set(q) == {"id", "ten", "loai", "cum", "toa_do", "map_url", "bai_id", "gio_kho"}
        assert q["loai"] in ("quan_an", "ca_phe")
        assert q["bai_id"] in app.state.kham_pha
    for c in map_data["cho_o"]:
        assert set(c) == {"id", "ten", "xep_hang", "dia_chi", "khu", "toa_do", "anh", "map_url", "deep_links"}
        assert set(c["deep_links"]) == {"tim_gia", "booking", "ban_do"}
        assert "agoda" not in json.dumps(c) and "traveloka" not in json.dumps(c)

    art_dai_noi = client.get("/api/kham_pha/bai", params={"id": "heritages/heritage/Đại Nội Huế.md"}).json()
    assert art_dai_noi["ban_do_id"] == "dai_noi"
    assert 1 <= len(art_dai_noi["diem_gan"]) <= 3
    phuts = [d["phut"] for d in art_dai_noi["diem_gan"]]
    assert all(p < 15 for p in phuts) and phuts == sorted(phuts)
    assert {"id", "ten", "phut", "km", "bai_id", "anh"} == set(art_dai_noi["diem_gan"][0])

    art_cafe = client.get("/api/kham_pha/bai", params={"id": "foods/cafes/ben trang cafe bar.md"}).json()
    assert art_cafe["diem_gan"] == []


def test_anh_bai_map_matches_anh_bai_js_without_kc():
    import re

    from api.docx_export import ANH_BAI_MAP, _article_image_lookup

    anh_bai_js = Path(__file__).resolve().parents[2] / "frontend" / "src" / "anhBai.js"
    raw = anh_bai_js.read_text(encoding="utf-8")
    expected_non_kc: dict[str, str] = {}
    kc_keys: set[str] = set()
    for match in re.finditer(r'^\s*(k[0-9a-z]+)\s*:\s*\{([^}]+)\}', raw, re.MULTILINE):
        key, body = match.group(1), match.group(2)
        entry = json.loads("{" + body.rstrip().rstrip(",") + "}")
        if entry.get("kc"):
            kc_keys.add(key)
        else:
            expected_non_kc[key] = f"/anh/{entry['anh']}.jpg"

    assert ANH_BAI_MAP.is_file()
    _article_image_lookup.cache_clear()
    loaded = _article_image_lookup()
    assert loaded == expected_non_kc
    assert len(kc_keys) > 0 and not (set(loaded) & kc_keys)
