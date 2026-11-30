# Review & Kiểm thử live — Nâng cấp Bản đồ, Khung chat nổi, Trang chủ & Chuyển động

- **Thời điểm:** `11:30 30/11/2026` (giờ `date`)
- **Người kiểm:** worker `verifier` (phiên kiểm độc lập, không sửa code tác giả)
- **Gốc tích hợp:** `/home/minhhieu/hue_rag` trên `main @ 8a992954` + 13 file gộp từ 2 nhánh `p28-ban-do-nang-cap` (`b9c4fcff`) & `p28-ui-chat-hieu-ung` (`ad202994`) + bản build `frontend/dist/`
- **Kết luận:** `ready_for_user_confirmation` — **0 blocker, 0 major**, 3 minor quan sát (không chặn gộp/demo).

---

## 1. Giai đoạn 1 — Review diff từng nhánh `[chỉ đọc code]`

### 1.1 Nhánh `map-upgrade` (`p28-ban-do-nang-cap` @ `b9c4fcff`)
- **Phạm vi & vệ sinh git:** Chỉ sửa 4 file được giao (`backend/api/routes/cong.py`, `backend/tests/test_ban_do_lich.py`, `frontend/src/TrangBanDo.jsx`, `frontend/src/co.css`); `git diff --check` sạch; `git ls-tree -r` không có symlink mới, `data/`, `frontend/dist/`, `node_modules`; `git grep -i "chưa kiểm"` trong `frontend/src/` và `backend/` của nhánh có 0 kết quả mới.
- **Đối chiếu yêu cầu:**
  - `cong.py` (`dung_ban_do`): trả 7 trường `id`, `ten`, `loai`, `toa_do`, `map_url`, `bai_id`, `anh`; không trả `tac_gia`, `giay_phep`, `trang`; kiểm tra `src` là `str`, bắt đầu `/anh/lich/`, kết thúc `.jpg`, không chứa `..`.
  - `TrangBanDo.jsx` & `co.css`: popup `oGhim(d)` dựng thuần DOM + `textContent` (`0` `innerHTML`), ảnh dùng `import.meta.env.BASE_URL + d.anh.slice(1)` + `loading="lazy"` + `decoding="async"` + `onerror` gỡ ảnh; giữ `mapRef`/`markersRef` ổn định theo `khoa` (không dựng lại Leaflet map khi gõ tìm); tìm không dấu dùng `boDau` từ `./timBai.js` + phím `ArrowDown`/`ArrowUp`/`Enter`/`Escape` + gợi ý `"Tất cả"` khi khớp ở loại khác; mở popup trước khi `flyTo(..., 16)` (hoặc `setView(..., { animate: false })` khi `giamChuyenDong()`); giữ `TUY_CHON_BAN_DO` (`attributionControl: false`).
  - `test_ban_do_lich.py`: khớp schema 7 trường, kiểm bảng ảnh thật, `anh_lich_bang=None`, `bai_id` trỏ `.md` thật trong `knowledge-base-hue/`, và kiểm biên `dict`/`str`/`..`/đuôi sai/`nguon` rỗng.
- **Minor ghi nhận:** `dung_ban_do` đọc `flags.anh_lich_bang or {}` mà không kiểm thêm `flags.anh_lich` (khớp spec `tức flags.anh_lich_bang không None` và `AssistantFlags.from_settings`, chỉ khác `cong.py:179` nếu ai đó `dataclasses.replace(flags, anh_lich=False)` mà giữ nguyên `anh_lich_bang`).

### 1.2 Nhánh `ui-chat-motion` (`p28-ui-chat-hieu-ung` @ `ad202994`)
- **Phạm vi & vệ sinh git:** Chỉ sửa 9 file được giao (`frontend/src/App.jsx`, `index.css`, `song/Song.jsx`, `song/song.css`, `hieu_ung.css`, `hieuUng.js`, `gt.css`, `kp.css`, `lkh.css`); `git diff --check` sạch; không symlink mới hay thư mục build/tạm trong commit; `git grep -i "chưa kiểm" -- frontend/src/` trả về 0 kết quả; giữ nguyên chuỗi và assertion trong `backend/tests/test_static_ui.py`.
- **Đối chiếu yêu cầu:**
  - `index.css` & `App.jsx`: `.chat` (`min(512px, 48vw) × min(660px, calc(100dvh - 100px))`) và `.chat.chat-rong` (`min(672px, 48vw) × min(760px, calc(100dvh - 93px))`); tablet `761..1140px` giới hạn `calc(100vw - 48px)`; nút `.chat-phong` (`aria-pressed={chatRong}`, ẩn `<= 760px`) chỉ đổi class trên `<section id="khung-tro-ly">`, không remount `<ChatView />`; mobile `<= 760px` dùng `100dvh`, `env(safe-area-inset-top/bottom)`, khóa `body.style.overflow = "hidden"` và khôi phục sạch khi đóng/unmount, focus trap `Tab`/`Shift+Tab` trên mobile, `Esc` đóng và trả focus; `.chat .answer` có `overflow-x: auto`.
  - `Song.jsx` & `song.css`: tiêu đề `"Khám phá Huế"` + câu dẫn mới; `.hero-h` `max-width: none` trong cột `620px`; bỏ `blur(4px)` ở `.vao` (`320ms`, `translateY(12px)`, delay `min(n, 3) * 55ms`); `.h1-ben` rút còn `420ms` + `n*90ms + 260ms`; `.h1-dung-lai` dừng đủ animation hero.
  - `hieuUng.js` & 4 file CSS (`hieu_ung.css`, `gt.css`, `kp.css`, `lkh.css`): đã gỡ sạch cả 4 khối `@supports (animation-timeline: view())` (xác nhận bằng `git grep -n "animation-timeline"`); luôn dùng 1 `IntersectionObserver` (`rootMargin: "0px 0px -40px 0px"`, `threshold: 0.01`, `unobserve` khi hiện) + `MutationObserver` + `focusin` + kiểm tra sẵn trong/trên viewport (`trongHoacTrenViewport`); `.hien:not(.da-hien)` không đè `.nang:hover` (`transition-delay: 0s`); `App.jsx:194` dùng `giamChuyenDong() ? "auto" : "smooth"`.

---

## 2. Giai đoạn 2 — Kiểm thử tự động & Playwright live trên cây chính `[đã chạy]`

### 2.1 Pytest (0 USD)
- Lệnh: `cd /home/minhhieu/hue_rag/backend && uv run python -m pytest tests/test_ban_do_lich.py tests/test_static_ui.py -v`
- Kết quả: **`24 passed, 1 warning in 11.14s`** (`test_ban_do_lich.py`: `15/15`; `test_static_ui.py`: `9/9`).

### 2.2 Playwright Chromium thật trên server tạm `127.0.0.1:8018` (`HF_HUB_OFFLINE=1`, không nạp `.env`, 0 USD)
1. **Desktop `1536x695`:**
   - **Trang chủ:** H1 `"Khám phá Huế"` (`54.3px` cao, 1 dòng, `y: 115.9..170.3`), câu dẫn mới, ô hỏi (`y: 295.9..359.9`), 4 chip hiển thị gọn (`y <= 452.6`) nằm trọn màn đầu `695px`; `scrollOverflowX = 0`.
   - **Cuộn mượt 1 lần:** `14/16` phần tử `.hien, .chu-hien` dọc trang hiện lên (`opacity: 1`) khi cuộn xuống và giữ nguyên `.da-hien` (`opacity: 1`) khi cuộn ngược lên `0`; `2/16` thẻ cuối trong dải cuộn ngang `.tc-dai-the` nằm ngoài mép phải viewport (`x >= 1350px`) chưa vào viewport nên giữ `opacity: 0` tới khi cuộn ngang tới (minor). Hover thẻ `.tc-the.nang.hien.da-hien` cho `transform: matrix(1, 0, 0, 1, 0, -6)` (`translateY(-6px)` không bị `.hien.da-hien` ghi đè).
   - **Khung chat nổi:** mặc định `512 × 595px` → gõ nháp `"Nháp câu hỏi thử giữ trạng thái khi phóng thu"` → bấm Phóng to đạt `672 × 602px` (`sameChatView: true`, câu nháp giữ nguyên) → Thu gọn về `512 × 595px` (`sameChatView: true`, câu nháp giữ nguyên) → bấm `Esc` đóng sạch.
   - **Bản đồ (`#/ban-do`):** `45` ghim; `0` `.leaflet-control-attribution` và `0` chữ `"OpenStreetMap"`; tìm `"dai noi"` không dấu và `"Đại Nội"` có dấu đều ra `"Đại Nội Huế"`, `same_map_after_type: true`; chọn mở popup sau khi `flyTo(16)` hoàn tất có ảnh `/static/anh/lich/dai_noi.jpg` (`complete: true`, `720×480`), `0` chữ ghi công/tác giả, bấm `"Đọc bài chi tiết"` chuyển đúng hash `#/kham-pha/bai/heritages/heritage/%C4%90%E1%BA%A1i%20N%E1%BB%99i%20Hu%E1%BA%BF.md`. (Minor: trên `1536x695`, viền trên nút `×` popup chạm mép trên `.bd-khung` khoảng `3px`, vẫn đọc và bấm bình thường.)
2. **Desktop `1440x900`:**
   - **Trang chủ:** `"Khám phá Huế"`, ô hỏi + 5 chip (`y <= 532.8`) trọn màn đầu `900px`, `scrollOverflowX = 0`. Cuộn xuống/ngược lên giữ `14/14` phần tử dọc (`2` thẻ ngoài mép phải `.tc-dai-the` như trên), hover `.nang` đạt `translateY(-6px)`.
   - **Khung chat nổi:** mặc định `512 × 660px` → Phóng to `672 × 760px` (`sameChatView: true`, giữ câu nháp) → Thu gọn `512 × 660px` → `Esc` đóng.
   - **Bản đồ:** tìm `"dai noi"` / `"Đại Nội"`, `same_map_after_type: true`, popup nằm trọn trong `.bd-khung`, ảnh `720×480` tải thành công, `0` ghi công, link `"Đọc bài chi tiết"` chuyển đúng hash bài.
3. **Mobile `390x844`:**
   - Trang chủ không tràn ngang (`scrollWidth <= clientWidth`, `390 <= 390`); nút `.noi` ẩn đúng chuẩn mobile.
   - Khung chat nổi ở `390x844` chiếm trọn `390 × 844px` (`100dvh`), nút `.chat-phong` có `display: none`, `document.body.style.overflow === "hidden"` khi mở và khôi phục `""` khi nhấn `Esc` đóng.
   - Bản đồ tìm `"dai noi"` mở popup `"Đại Nội Huế"` và không tràn ngang (`scrollWidth <= clientWidth`).
4. **`prefers-reduced-motion: reduce` (`1536x695`):**
   - `<html class="hieu-ung">` không được gắn (`false`); toàn bộ `16/16` phần tử `.hien, .chu-hien` có `opacity: 1` ngay khi tải trang.

### 2.3 Ảnh chụp toàn cửa sổ (`1536x695`, không crop)
- `/home/minhhieu/.gemini/antigravity-cli/brain/77bd8314-927f-4474-8219-835021e6c677/shot_1_trang_chu_1536x695.png` — Trang chủ mới với tiêu đề và câu dẫn
- `/home/minhhieu/.gemini/antigravity-cli/brain/77bd8314-927f-4474-8219-835021e6c677/shot_2_chat_phong_to_1536x695.png` — Khung chat nổi phóng to giữ câu nháp
- `/home/minhhieu/.gemini/antigravity-cli/brain/77bd8314-927f-4474-8219-835021e6c677/shot_3_ban_do_popup_1536x695.png` — Bản đồ zoom tới Đại Nội kèm ảnh và link

---

## 3. Chưa kiểm / Giới hạn môi trường sandbox & Dọn dẹp
- **Chưa kiểm trong phiên này (do chạy trong sandbox chuẩn offline & không nạp `.env`):**
  1. Nền bản đồ OpenStreetMap tile từ `tile.openstreetmap.org` bị chặn mạng trong sandbox nên ảnh chụp Bản đồ có nền xám (Leaflet marker + popup + ảnh `/static/anh/lich/dai_noi.jpg` tự host vẫn hoạt động đầy đủ).
  2. Ô thời tiết Trang chủ (`/api/thoi_tiet`) và nội dung bài chi tiết (`/api/kham_pha/bai` phụ thuộc Qdrant `:6335` trên host bị chặn trong sandbox chuẩn nên trang bài dừng ở trạng thái `"Đang tải bài…"` sau khi điều hướng đúng hash).
  3. Không gọi luồng chat AI thật / OpenAI API trả phí (giữ trần 0 USD).
  4. Chưa chạy kiểm tra trực quan riêng trên trang `#/gioi-thieu`, `#/kham-pha` và `#/len-ke-hoach` (các rule `.da-hien` trong `gt.css`, `kp.css`, `lkh.css` mới kiểm bằng đọc diff CSS/JS và build Vite).
- **Dọn dẹp:** Đã dừng server tạm `:8018`, xoá script tạm `/tmp/verify_p28_ui_bando.py` và `/tmp/diag_p28.py`, kiểm tra `ss -ltn | grep 8018` rỗng (`exit 1`).

---

## 4. Kiểm tra lại sau bản vá Bản đồ `93f84ce0` (`11:34 30/11/2026`) `[đã chạy]`
- **Pytest (`tests/test_ban_do_lich.py tests/test_static_ui.py`):** **`24 passed, 1 warning in 11.06s`**.
- **Playwright `#/ban-do` trên `:8018` (`HF_HUB_OFFLINE=1`, không `.env`):** kiểm chọn `"Đại Nội Huế"` từ tìm kiếm `"dai noi"` trên cả 4 ngữ cảnh:
  - `1536x695`: `spread_before=427px` → `markerSpreadAfter=27338px` (zoom `16`), `popInsideMap=true`, `closeInsideMap=true`, `topMarginPx=20.9`, ảnh `720×480` (`complete=true`), link `"Đọc bài chi tiết"` chuyển đúng hash `#/kham-pha/bai/...`.
  - `1440x900`: `spread_before=427px` → `27338px`, `popInsideMap=true`, `closeInsideMap=true`, `topMarginPx=20.9`, ảnh `720×480`, link bài đúng.
  - `390x844`: `spread_before=213px` → `27338px`, `popInsideMap=true`, `closeInsideMap=true`, `topMarginPx=20.9`, không tràn ngang (`overflowX=true`), ảnh `720×480`, link bài đúng.
  - `prefers-reduced-motion: reduce` (`1536x695`): `setView(..., 16, { animate: false })` → `openPopup()`, `popInsideMap=true`, `closeInsideMap=true`, `topMarginPx=20.9`.
- **Ảnh chụp cập nhật:** `/home/minhhieu/.gemini/antigravity-cli/brain/77bd8314-927f-4474-8219-835021e6c677/shot_3_ban_do_popup_1536x695.png` (popup và nút `×` nằm gọn trong `.bd-khung`, cách mép trên `20.9px`).
- **Dọn dẹp lại:** đã tắt server `:8018`, xoá `/tmp/verify_map_patch.py`, xác nhận `ss -ltn | grep 8018` rỗng (`exit 1`).

---

Lượt review này KHÔNG cho biết chất lượng tile OpenStreetMap ngoài mạng, dữ liệu thời tiết live, hay nội dung bài chi tiết từ Qdrant `:6335` trong sandbox offline; hướng rộng hơn: các tính năng UI/bản đồ đều khớp yêu cầu đã duyệt và sẵn sàng để chủ dự án chạy `scripts/bat_he_thong.sh` tự kiểm trên trình duyệt thật.
