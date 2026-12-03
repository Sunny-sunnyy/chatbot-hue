# Bàn giao hiện tại — hue_rag (`17:46 03/12/2026`, Kết phiên sau chốt thiết kế Mẫu 3 Sáng↔Tối & Master Spec)

## Phiên sau đọc trước (bắt buộc)
1. Đọc theo thứ tự `session_prompt/START_SESSION.md` → `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `data/bo_nho_agent/MEMORY.md`, `session_prompt/sessions/STATUS_A.md`.
2. Đọc **Master Spec đã duyệt (`sha: 7da2b950b60d`)**: `docs/superpowers/specs/2026-12-03-nang-cap-ui-mau-3-va-4-cum-hau-test-tay.md` (kèm bản mẫu đối chiếu trực quan tại `data/thiet_ke_ui_2026-12-03/mau_html/mau_3_dien_anh_co_do.html`).
3. Báo mở phiên ngắn gọn xong **nhắc chủ dự án gõ `/swarm` ngay** để chia 4 luồng thi công (`be-rag`, `be-docx-plan`, `fe-design-system`, `fe-pages`, kèm `reviewer` và `d`) theo đúng bảng phân công trong Spec.

## 1. Mốc mã nguồn, tài liệu & trạng thái máy (`03/12/2026`)
- **Bản mã nguồn:** `main` (chưa chạm bất kỳ dòng code `frontend/` hay `backend/` nào trong phiên `03/12`; toàn bộ thay đổi hôm nay là tài liệu Spec/bàn giao + hồ sơ nghiên cứu & bản mẫu HTML trong `data/thiet_ke_ui_2026-12-03/`).
- **Trạng thái máy:** Qdrant `:6335` và uvicorn `:8010` vẫn giữ nguyên từ buổi test tay `02/12`; cổng preview mẫu `:8015` đã tắt; log test tay `02/12` đã lưu an toàn ở `data/test_tay_2026-12-02/`.
- **Chi phí phiên `03/12`:** **`$0 USD`** (chỉ đọc, tra web công khai, đếm 0 đồng và dựng HTML). Trần OpenAI hiện tại: **`$1,00 USD`**.

## 2. Tóm tắt 5 quyết định đã chốt ngày `03/12` (đã vào Spec `7da2b950b60d`)
1. **Xuất tệp & Sổ tay / Hồ sơ:** bỏ `Dựng lại` khi thành công, thay `In / Lưu PDF` bằng tải **Word (`.docx`)** dựng từ server (`python-docx`, cache JSON song song `0 USD`, sạch `[n]`, không ghi công ảnh); Lên kế hoạch giữ `.pptx`, bỏ `.ics`.
2. **Thẻ lưu trú (`176` cơ sở):** bỏ Agoda, Traveloka và `Chép mẫu hỏi phòng`; giữ đúng **3 nút**: *Tìm giá & đặt phòng* (Google) · *Booking.com* (bỏ tiền tố `"Khách sạn"`) · *Xem bản đồ* (Google Maps).
3. **Giao diện toàn hệ thống (Hướng 1 — Mẫu 3 Sáng↔Tối):** mặc định Tối Cố Đô Đêm (`#0E1113`, `#171C20`, Vàng Hoàng Thành `#F2B84B`, San hô `#FB7185`, bản đồ tối) + nút chuyển sang Sáng Cố Đô Ban Ngày (`#FAF8F4`, `#FFFFFF`, Vàng Đồng `#8A5A0B`), lưu `localStorage`; đọc bài/Sổ tay giữ tờ giấy sáng `#FAF8F4`; `Cormorant Garamond` + `Be Vietnam Pro` + `lucide-react`; CSS Scroll-Driven + `<ViewTransition>` React 19.3 sạch CSP; bỏ `data:image/svg+xml` ở `so_tay.css:68`; đổi `TILE_TEMPLATE` sang Esri; gọt sạch `100%` chữ nội bộ.
4. **Mở lại hỏi lại khi thiếu thông tin (Phương án A):** thẻ chọn nhanh cho lập lịch tự do thiếu tiêu chí (kèm nút *Xếp nhanh ngay*); nói thật + gợi ý ngay `3–5` cơ sở thật kèm 3 nút + hỏi lọc nhẹ cho câu nhờ đặt phòng.
5. **4 nâng cấp UX `0 USD` (Phương án A):** Bản đồ đa lớp (`45` điểm + `41` quán kho + `115` chỗ ở ghi rõ có vị trí) + `tachGhim` + đồng bộ 2 chiều Lịch↔Bản đồ · Hỏi ảnh 1-chạm (Drag&Drop + chip hỏi + `3` ảnh mẫu + *Thử lại* khi lỗi) · Liên hoàn Bài viết/Thời kỳ → Điểm gần `< 15 phút` → Bản đồ · Chip gợi ý hỏi tiếp theo nguồn trích (`0 USD`).

## 3. Kho tài liệu nghiên cứu `03/12` (trong `data/thiet_ke_ui_2026-12-03/`, ngoài git)
- `01_kiem_toan_ui_toan_he_thong.md` (kiểm toán 8 lớp toàn bộ `frontend/src/` + CSS)
- `02_nghien_cuu_xu_huong_va_cong_nghe_ui.md` (chuẩn 2026, React 19 `<ViewTransition>`, Esri vs Carto, 5 phong cách WCAG)
- `03_ra_soat_ban_do_anh_va_co_hoi_san_pham.md` (rà Phần 6–7, đếm `24` quán cà phê kho cho `diem_v17`, 4 nâng cấp UX `0 USD`)
- `mau_html/` (`index.html`, `mau_1_song_huong_hien_dai.html`, `mau_2_ai_studio_bento.html`, `mau_3_dien_anh_co_do.html` có nút chuyển Sáng↔Tối)
