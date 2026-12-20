import re
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import FRONTEND_DIR, create_app
from core.settings_loader import load_settings

REPO_ROOT = Path(__file__).resolve().parents[2]
BUILD_HINT = "chưa có bản build giao diện — chạy `cd frontend && npm ci && npm run build`"


def built_index():
    index = FRONTEND_DIR / "index.html"
    assert index.is_file(), BUILD_HINT
    return index.read_text(encoding="utf-8")


def test_built_page_runs_under_csp_without_external_assets():
    # CSP `script-src 'self'` (không 'unsafe-inline' / 'unsafe-eval'): bản build chỉ được nạp script từ file của chính server,
    # không script nội dòng, không `eval`; không CDN (yêu cầu 14–15 của giao diện mới).
    html = built_index()
    assert "http://" not in html and "https://" not in html
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", html, re.S)
    assert scripts
    for attrs, body in scripts:
        assert body.strip() == ""
        assert re.search(r'src="/static/assets/[^"]+\.js"', attrs)
    assert "<style" not in html
    for bundle in (FRONTEND_DIR / "assets").glob("*.js"):
        code = bundle.read_text(encoding="utf-8")
        assert "eval(" not in code and "new Function" not in code, bundle.name


def test_answer_sanitizer_is_an_allowlist_without_fetching_tags():
    # DOMPurify theo danh sách cho phép: không thẻ / thuộc tính nào tự tải từ máy khác (review C107 M-1)
    js = (REPO_ROOT / "frontend/src/markdown.js").read_text(encoding="utf-8")
    assert "DOMPurify.sanitize(marked.parse(text), SANITIZE_OPTIONS)" in js
    options = js[js.index("export const SANITIZE_OPTIONS"):]
    options = options[: options.index("};")]
    assert "ALLOWED_TAGS" in options and "ALLOWED_ATTR" in options
    for fetching in ('"img"', '"input"', '"form"', '"style"', '"background"', '"src"', '"svg"', '"srcset"'):
        assert fetching not in options


def test_root_and_assets_are_served_without_starting_lifespan():
    html = built_index()
    client = TestClient(create_app(load_settings()))
    root = client.get("/")
    assert root.status_code == 200
    # chữ Markdown do model viết không được làm trang tải gì từ máy khác (S3 streaming, rà bảo mật C106 R2)
    assert "default-src 'self'" in root.headers["content-security-policy"]
    # cùng trang HTML qua đường /static cũng có CSP (review C107 M-1); tài nguyên khác không cần
    static_page = client.get("/static/index.html")
    assert static_page.status_code == 200
    assert static_page.headers["content-security-policy"] == root.headers["content-security-policy"]
    for asset in re.findall(r'(?:src|href)="(/static/assets/[^"]+)"', html):
        response = client.get(asset)
        assert response.status_code == 200, asset
        assert "content-security-policy" not in response.headers


def test_portal_images_are_in_repo_and_private_image_is_gitignored():
    # Bản clone (không có ảnh riêng) phải build ra đủ ảnh: mọi ảnh `anh.js` trỏ tới ngoài `rieng/` có trong `public/anh/`;
    # ảnh lễ hội không giấy phép mở (`rieng/`) không được vào repo công khai (User 07/11).
    import subprocess

    js = (REPO_ROOT / "frontend/src/anh.js").read_text(encoding="utf-8")
    files = re.findall(r'anh\("([^"]+\.jpg)"', js)
    assert len(files) == 8  # 2 đầu trang + 5 lĩnh vực + ảnh lễ hội riêng
    for name in files:
        if not name.startswith("rieng/"):
            assert (REPO_ROOT / "frontend/public/anh" / name).is_file(), name
            assert (REPO_ROOT / "frontend/public/anh" / name.replace(".jpg", "_nho.jpg")).is_file(), name  # bản điện thoại (việc nhỏ 10)
    ignored = subprocess.run(["git", "check-ignore", "-q", "frontend/public/anh/rieng/lv_festivals.jpg"], cwd=REPO_ROOT)
    assert ignored.returncode == 0


def test_ota_links_use_shared_allowlist_helper_everywhere():
    """Lưu trú thống nhất qua `TheKhachSan.jsx` (`linkPhongHopLe` allowlist host HTTPS Google, bỏ Booking/Agoda/Traveloka)."""
    the_ks = (REPO_ROOT / "frontend/src/TheKhachSan.jsx").read_text(encoding="utf-8")
    assert 'new Set(["www.google.com"])' in the_ks
    assert 'u.protocol !== "https:"' in the_ks and "linkPhongHopLe" in the_ks
    for rel in ("frontend/src/TheKhachSan.jsx", "frontend/src/LichV2.jsx", "frontend/src/ChoO.jsx", "frontend/src/chat.jsx"):
        src = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert ".startsWith(LINK_TIM_PHONG)" not in src, rel
        assert "agoda" not in src.lower() and "traveloka" not in src.lower(), rel
    for rel in ("frontend/src/LichV2.jsx", "frontend/src/ChoO.jsx", "frontend/src/chat.jsx"):
        src = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "TheKhachSan" in src, rel


def test_dot9_no_chua_kiem_and_updated_copy():
    """Đợt 9 Nhịp 1: bỏ hẳn 'chưa kiểm' khỏi frontend/src và đồng bộ bộ câu chữ mới."""
    src_dir = REPO_ROOT / "frontend/src"
    for path in src_dir.rglob("*"):
        if path.is_file() and path.suffix in {".js", ".jsx", ".css", ".html"}:
            text = path.read_text(encoding="utf-8")
            assert "chưa kiểm" not in text.lower(), str(path.relative_to(REPO_ROOT))

    chat_jsx = (src_dir / "chat.jsx").read_text(encoding="utf-8")
    assert "Tham khảo thêm từ web" not in chat_jsx
    assert "Tư liệu chưa có — đang tra web" not in chat_jsx
    assert "Bạn có thể thử:" not in chat_jsx
    assert "Đang tìm trong kho" not in chat_jsx
    assert "mục lục kho" not in chat_jsx
    assert "Đã dừng trả lời." in chat_jsx
    assert "Theo danh mục lưu trú Huế. Bấm Tìm giá để kiểm tra giá phòng thực tế." in chat_jsx

    gioi_thieu = (src_dir / "GioiThieu.jsx").read_text(encoding="utf-8")
    assert "Tham khảo thêm từ web" not in gioi_thieu

    lich_ics = (src_dir / "lich_ics.js").read_text(encoding="utf-8")
    assert "Gợi ý giờ nhận phòng" in lich_ics and "Gợi ý giờ trả phòng" in lich_ics
    assert "Đây là giờ gợi ý. Hãy xác nhận giờ, giá và phòng còn trống" in lich_ics
    assert "trang đặt phòng" not in lich_ics

    lich_v2 = (src_dir / "LichV2.jsx").read_text(encoding="utf-8")
    assert ".ics" not in lich_v2 and "Thêm vào lịch (.ics)" not in lich_v2
    assert "Gợi ý theo vị trí và hạng sao. Bấm Tìm giá để kiểm tra giá phòng thực tế." in lich_v2

    so_tay = (src_dir / "SoTay.jsx").read_text(encoding="utf-8")
    assert "Bạn cần một lịch để tạo sổ tay." in so_tay
    assert "Tạo lịch mới" in so_tay
    assert "Tải Word (.docx)" in so_tay


def test_dot9_lich_rev_old_card_guard_and_state_fixes():
    """Đợt 9 Nhịp 1: ẩn xuất server ở thẻ lịch cũ, truyền rev, và 4 vá trạng thái UI."""
    src_dir = REPO_ROOT / "frontend/src"
    chat_jsx = (src_dir / "chat.jsx").read_text(encoding="utf-8")
    lich_v2 = (src_dir / "LichV2.jsx").read_text(encoding="utf-8")
    so_tay = (src_dir / "SoTay.jsx").read_text(encoding="utf-8")
    app_jsx = (src_dir / "App.jsx").read_text(encoding="utf-8")
    ho_so = (src_dir / "HoSo.jsx").read_text(encoding="utf-8")
    kham_pha = (src_dir / "KhamPha.jsx").read_text(encoding="utf-8")
    hoi_anh = (src_dir / "HoiBangAnh.jsx").read_text(encoding="utf-8")

    # P0 thẻ lịch cũ & lich_rev
    assert "laLichHienHanh" in chat_jsx and "laLichHienHanh" in lich_v2
    assert "Lịch cũ — xem lịch đang dùng ở cuối" in lich_v2
    assert "/api/lich/ics" not in lich_v2
    assert "/api/so_tay/docx" in so_tay
    assert 'params.set("rev", lichRev)' in lich_v2 and "lichRev ? { rev: lichRev }" in lich_v2
    assert "/api/so_tay?rev=" in so_tay
    assert 'r.headers.get("X-Slide-Source")' in lich_v2
    assert "r.status === 409" in lich_v2

    # 4 vá trạng thái
    assert 't.bieuMau && t.phase === "done" && t.lichV2' in app_jsx
    assert "Chưa xếp được lịch mới. Lịch trước vẫn đang dùng." in app_jsx
    assert "hetHieuLuc: r.status === 409" in chat_jsx
    assert "tt.dang || tt.hetHieuLuc" in lich_v2
    assert "Tải lại danh sách" in ho_so and "Tải lại danh sách" in kham_pha
    assert "daTai.current = true" not in ho_so
    assert "luot.current += 1" in hoi_anh and "abortRef.current?.abort()" in hoi_anh


def test_dot9_route_and_ics_runtime():
    """Chạy node kiểm tra parseHash('#/hoi-bang-anh') và dungIcsV2 không còn 'chưa kiểm'."""
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        return
    js = (
        "import { parseHash } from './frontend/src/route.js';"
        "import { dungIcsV2 } from './frontend/src/lich_ics.js';"
        "const r = parseHash('#/hoi-bang-anh');"
        "const lich = {"
        "  lich_id: 'rev1', tham_so: { ngay_di: '2026-12-10' },"
        "  ngay: [{ ngay: 1, ngay_thang: '2026-12-10', muc: [] }, { ngay: 2, ngay_thang: '2026-12-11', muc: [] }],"
        "  o_dau: { ten_khu: 'Trung tâm', nhan: 'Gợi ý theo vị trí và hạng sao. Hãy xem giá và phòng còn trống trên trang đặt phòng.', co_so: [{ ten: 'KS A', dia_chi: 'Huế' }] }"
        "};"
        "const ics = dungIcsV2(lich, {}, new Date('2026-11-29T09:00:00Z'))?.ics || '';"
        "console.log(JSON.stringify({ r, ics }));"
    )
    res = subprocess.run([node, "--input-type=module", "-e", js], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    out = json.loads(res.stdout.strip())
    assert out["r"] == {"page": "tro-ly", "hoiAnh": True}
    assert "Gợi ý giờ nhận phòng" in out["ics"]
    assert "Gợi ý giờ trả phòng" in out["ics"]
    assert "Đây là giờ gợi ý." in out["ics"]
    assert "chưa kiểm" not in out["ics"].lower()


def test_dot9_nhip2_lap_lich_nhap_and_minors():
    """Đợt 9 Nhịp 2b: SSE lap_lich_nhap, LapLichTuDoCard và 2 minor Nhịp 1."""
    src_dir = REPO_ROOT / "frontend/src"
    chat_jsx = (src_dir / "chat.jsx").read_text(encoding="utf-8")
    lich_v2 = (src_dir / "LichV2.jsx").read_text(encoding="utf-8")

    assert 'name === "lap_lich_nhap"' in chat_jsx
    assert "LapLichTuDoCard" in chat_jsx
    assert 'nhap.trang_thai === "thieu_ngay"' in chat_jsx
    assert "Dùng lịch mới này (sẽ thay lịch đang mở)" in chat_jsx
    assert '"Xếp lịch"' not in chat_jsx and "Xếp lịch" in chat_jsx
    assert "Sửa thông tin" in chat_jsx
    assert "bieuMau: true" in chat_jsx

    # 2 minor Nhịp 1
    assert 'r.status === 409' in lich_v2
    assert 'className="btn-coral lkh-nut-so-tay" disabled={!!dang}' in lich_v2


def test_frontend_ui_batch_fixes():
    """Khóa 7 vá Frontend UI: mở tab 2, hoàn tác, sổ tay rev, LapLichTuDoCard, LichV2 nhãn chưa đổi, zIndexOffset bản đồ, scroll-padding mobile."""
    src_dir = REPO_ROOT / "frontend/src"
    chat_jsx = (src_dir / "chat.jsx").read_text(encoding="utf-8")
    app_jsx = (src_dir / "App.jsx").read_text(encoding="utf-8")
    so_tay = (src_dir / "SoTay.jsx").read_text(encoding="utf-8")
    lich_v2 = (src_dir / "LichV2.jsx").read_text(encoding="utf-8")
    ban_do = (src_dir / "TrangBanDo.jsx").read_text(encoding="utf-8")
    index_css = (src_dir / "index.css").read_text(encoding="utf-8")
    tl_css = (src_dir / "tl.css").read_text(encoding="utf-8")
    so_tay_css = (src_dir / "so_tay.css").read_text(encoding="utf-8")

    # 1. Mở tab 2 không reset cookie tab 1 khi mount; chỉ reset khi gửi lượt đầu
    assert "useRef(true)" in chat_jsx
    assert "useState(false)" in chat_jsx
    assert "if (needsResetRef.current)" in chat_jsx
    assert "needsResetRef.current = false" in chat_jsx
    assert "finally(() => setResetting(false))" not in chat_jsx

    # 2. Hoàn tác khôi phục text, notice và nguồn tham khảo
    assert "du.van_ban || du.cau" in chat_jsx
    assert 'notice: du.notice || ""' in chat_jsx
    assert "Array.isArray(du.nguon)" in chat_jsx

    # 3. Trang sổ tay cảnh báo khi lịch đổi rev + xoá sạch khi tạo cuộc trò chuyện mới
    assert "revDaTao" in so_tay and "xoa" in so_tay
    assert "onNew: soTay.xoa" in app_jsx
    assert "onNew?.()" in chat_jsx
    assert "revDaTao !== lichRevHienHanh" in so_tay
    assert "lichRevHienHanh" in app_jsx and "lichRevHienHanh" in so_tay
    assert "Lịch trình của bạn đã thay đổi sau khi dựng sổ tay này." in so_tay
    assert "Cập nhật theo lịch mới" in so_tay
    assert ".st-bao-lich-moi" in so_tay_css

    # 4 & 5. LapLichTuDoCard khoá cũ + cảnh báo ghi đè; LichV2 nhãn lịch chưa thay đổi
    assert "coLichHienHanh = viTriLichHienHanh !== -1" in chat_jsx
    assert "!laCuoi" in chat_jsx
    assert "!turn.lichV2" in chat_jsx
    assert "nhap.co_lich_cu === true || coLichHienHanh" in chat_jsx
    assert "sauLichHienHanh" in chat_jsx and "sauLichHienHanh" in lich_v2
    assert "Lịch chưa thay đổi — dùng nút xuất ở lịch phía trên" in lich_v2

    # 6. Ghim Đại Nội không bị che trên bản đồ
    assert "zIndexOffset" in ban_do and 'includes("di_tich")' in ban_do

    # 7. Mobile scroll-padding-bottom & scroll-margin-bottom
    assert "scroll-padding-bottom: 140px" in index_css and "scroll-margin-bottom: 140px" in index_css
    assert "scroll-padding-bottom: 140px" in tl_css and "scroll-margin-bottom: 140px" in tl_css


def test_son_mai_media_assets_exist_and_match_manifest():
    """Mọi media trong `ANH_SON_MAI` (.jpg/.mp4/.webm) phải tồn tại trong `public/anh/son_mai/` (đủ 58 tệp)."""
    anh_js = (REPO_ROOT / "frontend/src/anh.js").read_text(encoding="utf-8")
    block = anh_js[anh_js.index("export const ANH_SON_MAI"):]
    refs = re.findall(r"\$\{SM\}([^\"`]+)", block)
    assert refs
    for name in refs:
        assert name.endswith((".jpg", ".mp4", ".webm")), name
    referenced = sorted(set(refs))
    assert len(referenced) == 58

    son_mai_dir = REPO_ROOT / "frontend/public/anh/son_mai"
    assert son_mai_dir.is_dir()
    missing = [name for name in referenced if not (son_mai_dir / name).is_file()]
    assert not missing, f"Thiếu file media Sơn Mài: {missing}"

    on_disk = sorted(p.name for p in son_mai_dir.iterdir() if p.is_file())
    extra = sorted(set(on_disk) - set(referenced))
    print(f"[son_mai] referenced={len(referenced)} on_disk={len(on_disk)} extra={extra}")


def test_son_mai_css_effects_and_no_view_transition():
    """`index.css` và bản build `dist/assets/*.css` giữ 4 token hiệu ứng Sơn Mài, reduced-motion, và không có `@view-transition`."""
    index_css = (REPO_ROOT / "frontend/src/index.css").read_text(encoding="utf-8")
    required_tokens = (
        ".shimmer-border",
        "@keyframes shimmerSweep",
        ".timeline-glow",
        "@keyframes spinePulse",
    )
    for token in required_tokens:
        assert token in index_css, token
    assert "@media (prefers-reduced-motion: reduce)" in index_css
    assert "@view-transition" not in index_css

    assets_dir = FRONTEND_DIR / "assets"
    if assets_dir.is_dir():
        css_files = sorted(assets_dir.glob("*.css"))
        assert css_files
        built_css = "\n".join(p.read_text(encoding="utf-8") for p in css_files)
        for token in required_tokens:
            assert token in built_css, token
        assert "@view-transition" not in built_css


def test_son_mai_video_components_are_muted():
    """Các thẻ `<video>` trong `HueTrailerModal.jsx` và `AmbientVideo.jsx` phải có thuộc tính `muted`."""
    for rel in (
        "frontend/src/components/HueTrailerModal.jsx",
        "frontend/src/components/AmbientVideo.jsx",
    ):
        src = (REPO_ROOT / rel).read_text(encoding="utf-8")
        video_tags = re.findall(r"<video\b[\s\S]*?(?<!=)>", src)
        assert video_tags, f"Không tìm thấy thẻ <video> trong {rel}"
        for tag in video_tags:
            assert re.search(r"\bmuted\b", tag), f"Thẻ <video> thiếu `muted` trong {rel}: {tag}"
