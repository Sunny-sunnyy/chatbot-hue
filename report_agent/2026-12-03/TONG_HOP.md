# Tổng hợp ngày `03/12/2026` — Kiểm toán UI, Chốt Master Spec & Thi công trọn gói Mẫu 3 Sáng↔Tối + 4 Cụm

- **Thời điểm kết phiên chiều:** `17:46 03/12/2026` (`date`) — Nghiên cứu UI/UX, dựng 3 mẫu HTML & chốt Spec `7da2b950b60d`.
- **Thời điểm kết phiên tối:** `23:24 03/12/2026` (`date`) — Thi công `/swarm`, review 2 vòng `Đạt` & gộp `--squash` vào `main @ 820960a7` (chưa push `origin/main`).
- **Chi phí OpenAI cả ngày `03/12`:** **`$0 USD`**.

## 1. Kết quả kiểm toán & nghiên cứu buổi chiều (`0 USD`)

1. **Kiểm toán đủ 8 lớp toàn bộ `frontend/src/` (`data/thiet_ke_ui_2026-12-03/01_kiem_toan_ui_toan_he_thong.md`):**
   - Phát hiện `7` nhóm vấn đề cốt lõi: CSS 3 tầng ghi đè (`song.css` `html ...`), `so_tay.css:68` nhúng `data:image/svg+xml` vướng CSP khi tắt bản đồ, lạm dụng nền xanh nhạt `#E3F0ED` kiểu biểu mẫu hành chính, form Lên kế hoạch dọc dài ~`1.900 px` & nút Sửa bị đẩy xuống đáy, textarea chat không tự giãn, thiếu Lightbox/fallback ảnh, và câu chữ lộ nội bộ (`kho`, `269 bài`, `viết trong 5 giây`, `Mình hiểu`, `Dựng lại`, `In / Lưu PDF`, `.ics`).
2. **Nghiên cứu chuẩn UX, Animation & Bản đồ 2026 (`data/thiet_ke_ui_2026-12-03/02_nghien_cuu_xu_huong_va_cong_nghe_ui.md`):**
   - Xác minh `react@19.3.1` đã có sẵn `<ViewTransition>` + kết hợp CSS Scroll-Driven đạt `0 KB` JS thêm và sạch 100% CSP `style-src 'self'`; đề xuất `lucide-react` (named imports) và Lightbox `<dialog>` + `<ViewTransition>`.
   - Cảnh báo kỹ thuật: nguồn tile CARTO (`basemaps.cartocdn.com`) từ 2025–2026 đòi API key hoặc chèn watermark; chọn các endpoint REST của **Esri** (`World_Topo_Map` cho Sáng, `World_Dark_Gray_Base` + `World_Dark_Gray_Reference` cho Tối).
3. **Rà soát Phần 6 (Bản đồ), Phần 7 (Hỏi bằng ảnh) & Dữ liệu thật (`data/thiet_ke_ui_2026-12-03/03_ra_soat_ban_do_anh_va_co_hoi_san_pham.md`):**
   - Phát hiện `TrangBanDo.jsx` thiếu `tachGhim()` gây trùng khít `0,0 m`, `BanDoLich.jsx` dựng lại `L.map` mỗi lần đổi ngày, `HoiBangAnh.jsx` mất `file` khi lỗi, và kiểm đếm `24` quán cà phê kho (loại `Nhà Cũ Bistro` đã đóng cửa & `Ki-ốt Trà Huế` take-away).

## 2. Dựng bản mẫu HTML & Chốt 5 Quyết định Sản phẩm (`17:46 03/12/2026`)

Đội đã dựng `3` bản mẫu HTML tương tác dùng ảnh Huế thật (`data/thiet_ke_ui_2026-12-03/mau_html/`) để chủ dự án so sánh trực quan tại `1536×695`, chọn **Mẫu 3: Điện ảnh Cố Đô Đêm + nút chuyển Sáng ↔ Tối**, tổng hợp thành **Master Spec** (`docs/superpowers/specs/2026-12-03-nang-cap-ui-mau-3-va-4-cum-hau-test-tay.md`, `sha256: 7da2b950b60d`):
1. Sổ tay & Hồ sơ bỏ `Dựng lại` khi thành công, thay `In / Lưu PDF` bằng tải **Word (`.docx`)** dựng trên server (`python-docx`, cache JSON `0 USD`, sạch `[n]`, không ghi công ảnh); Lên kế hoạch giữ `.pptx`, bỏ `.ics`.
2. Thẻ lưu trú giữ đúng **3 nút**: *Tìm giá & đặt phòng* (Google) · *Booking.com* (bỏ tiền tố `"Khách sạn "`) · *Xem bản đồ* (Google Maps); bỏ Agoda, Traveloka, `Chép mẫu hỏi phòng`.
3. Đại tu đồng bộ toàn giao diện theo **Mẫu 3** (`data-theme="dark"` mặc định ↔ `data-theme="light"` lưu `localStorage`, `.reading-paper` giấy sáng `#FAF8F4` cho Bài viết/Hồ sơ/Sổ tay), `Cormorant Garamond` + `Be Vietnam Pro` + `lucide-react`, `<ViewTransition>` + CSS Scroll-Driven, tile Esri, gọt sạch chữ nội bộ.
4. Mở lại hỏi lại khi thiếu thông tin — bổ sung tối `03/12` theo **Mô hình Hỏi lại 3 tầng** (dựa trên nghiên cứu 2024–2026 *Ask-before-Plan*, *SAGE-Agent*, *Trip+*, *NN/g*): `thieu_ngay` (`1–5` ngày) · `can_bo_sung` (đoàn đặc thù + *Xếp nhanh ngay*) · `san_sang` kèm chip tinh chỉnh `0 USD` · `dat_cho` nói thật + gợi ý `3–5` cơ sở thật kèm chip lọc tại chỗ `0 USD`.
5. Bổ sung 4 nâng cấp UX `0 USD`: Bản đồ đa lớp + đồng bộ 2 chiều · Hỏi ảnh 1-chạm Drag&Drop + 3 ảnh mẫu + *Thử lại* · Liên hoàn Bài viết/Thời kỳ → Điểm gần `< 15 phút` → Bản đồ · Chip gợi ý hỏi tiếp `0 USD`.

## 3. Đợt thi công tối `03/12/2026` — Đội `/swarm` & Kết quả gộp `main @ 820960a7`

- **Đội hình `/swarm`:** `be-rag`, `be-docx-plan`, `fe-design-system`, `fe-pages`, `integrator` (ghép + vá), `reviewer` ngữ cảnh trắng (`Gemini 4 Neon XHigh` vòng 1 → `Gemini 4 Hydrogen High` tái kiểm vòng 2 do `Neon` nghẽn `503`), `monitor`.
- **Thay đổi đã gộp (`84 files`, `+8612 / -3296`):**
  - **Backend RAG & Lập lịch:** Cụm 2 (`TOOL_LIMIT_TEXT` giữ bằng chứng khi hết 3 lượt `tim_kho`, kiểm tra phủ định trong `web_fallback.py`, đẩy `giá vàng`/`tỷ giá`/`chứng khoán`/`xổ số` ra `ngoai_pham_vi`), Cụm 3 (`diem_v17` + `diem_toa_do_v12` bổ sung 18 quán cà phê kho thật và loại `Nhà Cũ Bistro`/`Ki-ốt Trà Huế`, `tin_nhan_hieu` giữ `1–2` lượt sửa lịch, thẻ chọn 3 hướng `thay_bi_chan`, ưu tiên từ chối `ngoai_hue`), Cụm 4 (Hỏi lại 3 tầng, hỗ trợ `homestay` xuyên suốt, `dat_cho` gợi ý ngay 3–5 cơ sở thật + chip lọc `0 USD`).
  - **Backend Export & Bản đồ:** cài `python-docx 1.2.0` (`pyproject.toml`, `uv.lock`), `backend/api/docx_export.py` + `anh_bai_map.json` (`217` mục sạch `kc`), cache JSON song song ở `handbook.py` + `profiles.py` (`/api/so_tay/docx`, `/api/ho_so/docx`), bỏ `/api/lich/ics`, thu hẹp `ALLOWED_OTA_HOSTS` còn `booking.com` & `google.com`, đổi `TILE_TEMPLATE` sang Esri + thêm `tile_toi`/`tile_toi_nhan`, mở rộng `/api/ban_do` 3 lớp (`41` điểm + `55` quán + `115` chỗ ở, `0` trùng) + `ban_do_id`/`diem_gan`.
  - **Frontend Mẫu 3 Sáng↔Tối:** cài `@fontsource/cormorant-garamond` & `lucide-react`, token WCAG Tối/Sáng + `.reading-paper`, `<Lightbox>` `<dialog>`, `<TheKhachSan>` 3 nút, `<ViewTransition>` + CSS Scroll-Driven sạch CSP, đại tu toàn bộ 13 trang + CSS, gọt sạch chữ nội bộ.
- **Vòng review độc lập 2 vòng (`reviewer`):**
  - Vòng 1 phát hiện `2 blocker` (`F1` payload `van_thay` 422, `F2` chip `tinh_chinh` sau sửa lịch thiếu `so_ngay` 422) + `5 major` (`F3` mất ngữ cảnh 2 lượt `thieu_ngay → can_bo_sung`, `F4` trùng 8 quán trên bản đồ, `F5` 6 quán mới bị `validator` chặn ở đoàn nhẹ, `F6` regex `anhBai.js` trong Docker & `kc`, `F7` 3 lỗi CSS trên Playwright) + `M1–M6` + `profiles.py`.
  - Sau khi `integrator` vá sạch và bổ sung contract tests (`349c5cc8`), vòng 2 chốt **`Đạt`** (`0 blocker`, `0 major`).
- **Kiểm chứng thật đã chạy (`0 USD` OpenAI):**
  - `ruff check backend/`: sạch (`0` lỗi); `npm --prefix frontend run build` (`main @ 820960a7`): `831ms`, `0` lỗi, bundle sạch chuỗi cấm & CSP.
  - `pytest`: nhánh tích hợp `459 passed, 0 failed` (`22` lỗi thiết lập do Qdrant `:6335` chặn mạng sandbox); kiểm nhanh 5 file cốt lõi trên `main @ 820960a7`: **`116 passed`**.
  - Probe `.docx` thật (`python-docx`): Sổ tay & Hồ sơ nhúng ảnh sạch `[n]`, `0` ghi công ảnh.
  - Playwright Chromium thật trên `:8019` (`1536×695` & `390×844`, `dark` & `light`, 12 ảnh chụp ở brain folder của `reviewer`): `0` lỗi JS, `0` lỗi CSP, `0` tràn ngang.
  - **Chưa chạy (`NOT RUN`):** `22` ca pytest cần Qdrant `:6335`, tải tile Esri qua internet thật, và test thật `gpt-6-luna` (sẽ do phiên **`Gemini 4 Carbon (High)`** chạy xuyên đêm kiểm chứng với trần `$2,00–$2,50 USD`).

## 4. Việc kế tiếp (phiên sau)

1. Mở phiên **`Gemini 4 Carbon (High)`** (`agy --dangerously-skip-permissions` + `/swarm`) chạy xuyên đêm theo đề bài `data/danh_gia_carbon_2026-12-03/DE_BAI_CARBON_HIGH.md`, ghi báo cáo vào `data/danh_gia_carbon_2026-12-03/KET_QUA_DANH_GIA_CARBON_HIGH.md`.
2. Sáng mai: đẩy `git push origin main` → đọc báo cáo Carbon → đối chiếu & vá `P0/P1` nếu có → cập nhật giáo trình `bai_hoc/giao_trinh/` (`d`) 1 lượt → khoá đóng băng → chấm Bộ B niêm phong (trần `$1,00 USD`) → Docker `02` → AWS `01 → 05`.
