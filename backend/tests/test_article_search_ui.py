"""Ô tìm trang Khám phá (`frontend/src/timBai.js`, hàm thuần) — chạy bằng node thật. Lỗi 16/11: tìm "lăng" ra các bài "làng…" trước, "chè" ra
"Điện Hòn Chén" ⇒ bài khớp đúng dấu đứng trước, bài chỉ khớp khi bỏ dấu đứng sau; không bỏ bài nào."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "frontend/src"
NODE = shutil.which("node")
BAI = ["Hội vật làng Sình", "Lăng Tự Đức", "Làng hương Thủy Xuân", "Điện Hòn Chén", "Chè Hẻm Huế", "Lăng Minh Mạng", "Chùa Thiên Mụ", "Đồi Vọng Cảnh"]


def tim(q: str) -> list[str]:
    js = (f"import {{ timBai }} from '{(SRC / 'timBai.js').as_uri()}';\n"
          f"const bai = {json.dumps([{'tieu_de': t} for t in BAI], ensure_ascii=False)};\n"
          f"console.log(JSON.stringify(timBai(bai, {json.dumps(q, ensure_ascii=False)}).map(b => b.tieu_de)));")
    return json.loads(subprocess.run([NODE, "--input-type=module", "-e", js], capture_output=True, text=True, check=True, timeout=30).stdout)


@pytest.mark.skipif(NODE is None, reason="cần node (giao diện build bằng node)")
def test_search_puts_exact_diacritics_first_and_keeps_loose_matches():
    assert tim("lăng") == ["Lăng Tự Đức", "Lăng Minh Mạng", "Hội vật làng Sình", "Làng hương Thủy Xuân"]   # đúng dấu trước, giữ "làng"
    assert tim("làng") == ["Hội vật làng Sình", "Làng hương Thủy Xuân", "Lăng Tự Đức", "Lăng Minh Mạng"]   # chiều ngược
    assert tim("chè") == ["Chè Hẻm Huế", "Điện Hòn Chén"]
    assert tim("lang") == ["Hội vật làng Sình", "Lăng Tự Đức", "Làng hương Thủy Xuân", "Lăng Minh Mạng"]   # gõ không dấu ⇒ thứ tự gốc
    assert tim("doi vong") == ["Đồi Vọng Cảnh"]                                                            # đ ⇒ d
    assert tim("  THIÊN MỤ ") == ["Chùa Thiên Mụ"]                                                         # hoa / thường, khoảng trắng
    assert tim("lăng") == tim("lăng")                                                                 # chữ tổ hợp (NFD) ⇒ như NFC
    assert tim("xyzq") == []
    assert tim("") == BAI and tim("   ") == BAI


def tim_day_du(bai: list[dict], q: str) -> list[str]:
    js = (f"import {{ timBai }} from '{(SRC / 'timBai.js').as_uri()}';\n"
          f"const bai = {json.dumps(bai, ensure_ascii=False)};\n"
          f"console.log(JSON.stringify(timBai(bai, {json.dumps(q, ensure_ascii=False)}).map(b => b.tieu_de)));")
    return json.loads(subprocess.run([NODE, "--input-type=module", "-e", js], capture_output=True, text=True, check=True, timeout=30).stdout)


@pytest.mark.skipif(NODE is None, reason="cần node (giao diện build bằng node)")
def test_search_matches_secondary_fields_after_title_priority():
    """B07: giữ 100% ưu tiên khớp `tieu_de` (đúng dấu → bỏ dấu), rồi nối nhóm khớp phụ (`tom_tat`, `mo_ta`, `chu_de`, `nhan`, `tu_khoa`)."""
    bai = [
        {"tieu_de": "Quán Bà Cư", "tom_tat": "Quán Bà Cư, còn gọi là Gốc Bánh Bèo Bà Cư, chuyên bánh Huế."},
        {"tieu_de": "Nhà hàng bánh Bà Đỏ", "tom_tat": "Quán bánh bèo, nậm, lọc ở số 8 Nguyễn Bỉnh Khiêm."},
        {"tieu_de": "Lăng Tự Đức", "tom_tat": "Quần thể di tích thời Nguyễn.", "tu_khoa": ["lăng tẩm", "bánh bèo"]},
        {"tieu_de": "Bánh Bèo Chén Huế", "tom_tat": "Đặc sản cố đô."},
        {"tieu_de": "Bánh beo không dấu", "tom_tat": "Biến thể không dấu ở tiêu đề."},
        {"tieu_de": "Cẩm nang ẩm thực", "mo_ta": "Giới thiệu banh beo và cơm hến."},
    ]
    assert tim_day_du(bai, "bánh bèo") == [
        "Bánh Bèo Chén Huế",      # 1. tieu_de đúng dấu
        "Bánh beo không dấu",     # 2. tieu_de bỏ dấu
        "Quán Bà Cư",             # 3. trường phụ đúng dấu (tom_tat)
        "Nhà hàng bánh Bà Đỏ",    # 3. trường phụ đúng dấu (tom_tat)
        "Lăng Tự Đức",            # 3. trường phụ đúng dấu (tu_khoa)
        "Cẩm nang ẩm thực",       # 4. trường phụ bỏ dấu (mo_ta)
    ]
    assert tim_day_du(bai, "banh beo") == [
        "Bánh Bèo Chén Huế",      # 1. tieu_de bỏ dấu (giữ thứ tự gốc)
        "Bánh beo không dấu",     # 1. tieu_de bỏ dấu
        "Cẩm nang ẩm thực",       # 2. trường phụ khớp nguyên chuỗi "banh beo" (mo_ta)
        "Quán Bà Cư",             # 3. trường phụ bỏ dấu (tom_tat)
        "Nhà hàng bánh Bà Đỏ",    # 3. trường phụ bỏ dấu (tom_tat)
        "Lăng Tự Đức",            # 3. trường phụ bỏ dấu (tu_khoa)
    ]


def test_b06_image_error_guard_and_neutral_cau_ghep():
    """B06a + B06b: `cauGhep` trung tính hoá câu nghi vấn không ép khẳng định; `gui()` chặn gửi chữ trần khi `phase === 'loi'`."""
    hoi_anh = (SRC / "HoiBangAnh.jsx").read_text(encoding="utf-8")
    # B06a: trung tính hoá khung ghép và câu nghi vấn, không dùng câu cấm
    assert "Ảnh nhận diện gợi ý:" in hoi_anh
    assert "không khẳng định chắc chắn ảnh thuộc Huế" in hoi_anh
    assert "Mình đoán trong ảnh là" not in hoi_anh
    for cam in ("có thể sai", "kho tư liệu", "trong kho", "từ kho", "bài kho"):
        assert cam not in hoi_anh.lower(), cam
    # B06b: khi `state?.phase === "loi"`, `gui()` phải chặn gửi chữ trần (`return true`) và bật nhắc nhở trên thẻ lỗi
    assert "TEN_CHUA_NHAN_RA" not in hoi_anh
    assert 'if (state?.phase === "loi") {' in hoi_anh
    assert "nhacDong: true" in hoi_anh
    assert 'onClick={() => dong(true)}' in hoi_anh and 'onClick={() => dong(false)}' in hoi_anh


def test_b07_ui_weather_rain_icon_map_search_cancel_and_mobile_sticky():
    """B07b: icon mưa khi xs >= 60, ẩn nút xóa gốc `::-webkit-search-cancel-button`, và sửa `overflow: clip` cho thanh chat Mobile."""
    trang_chu = (SRC / "TrangChu.jsx").read_text(encoding="utf-8")
    assert "CloudRain" in trang_chu
    assert "NGUONG_MUA = 60" in trang_chu
    assert "xs_mua >= NGUONG_MUA" in trang_chu

    co_css = (SRC / "co.css").read_text(encoding="utf-8")
    kp_css = (SRC / "kp.css").read_text(encoding="utf-8")
    assert ".bd-tim input::-webkit-search-cancel-button" in co_css
    assert ".kp2-tim input::-webkit-search-cancel-button" in kp_css

    index_css = (SRC / "index.css").read_text(encoding="utf-8")
    tl_css = (SRC / "tl.css").read_text(encoding="utf-8")
    assert "overflow-x: clip;" in index_css
    assert "overflow-x: hidden;" not in index_css
    assert ".tl-chat {" in tl_css and "overflow: clip;" in tl_css
    assert "bottom: calc(64px + env(safe-area-inset-bottom));" in tl_css


