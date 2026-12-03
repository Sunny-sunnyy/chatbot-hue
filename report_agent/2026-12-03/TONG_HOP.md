# Tổng hợp ngày `03/12/2026` — Kiểm toán UI, Nghiên cứu 2026, Duyệt Mẫu 3 Sáng↔Tối & Chốt Master Spec

- **Thời điểm kết phiên:** `17:46 03/12/2026` (`date`)
- **Mốc mã nguồn:** `main` (giữ nguyên toàn bộ code ứng dụng, chỉ cập nhật Spec + tài liệu bàn giao; chi phí API OpenAI hôm nay: **`$0 USD`**).
- **Đội hình `/swarm` đã chạy:** `ui-audit` (kiểm toán toàn bộ UI), `ui-research` (nghiên cứu xu hướng/công nghệ 2026 + soạn Master Spec), `product-scan` (rà Phần 6 Bản đồ, Phần 7 Hỏi bằng ảnh, trang phụ, đếm `24` quán cà phê + gắn chuyển Sáng↔Tối Mẫu 3), `monitor`.

## 1. Kết quả kiểm toán & nghiên cứu (`0 USD`)

1. **Kiểm toán đủ 8 lớp toàn bộ `frontend/src/` (`data/thiet_ke_ui_2026-12-03/01_kiem_toan_ui_toan_he_thong.md`):**
   - Phát hiện `7` nhóm vấn đề cốt lõi: CSS 3 tầng ghi đè (`song.css` `html ...`), `so_tay.css:68` nhúng `data:image/svg+xml` vướng CSP khi tắt bản đồ, lạm dụng nền xanh nhạt `#E3F0ED` kiểu biểu mẫu hành chính, form Lên kế hoạch dọc dài ~`1.900 px` & nút Sửa bị đẩy xuống đáy, textarea chat không tự giãn, thiếu Lightbox/fallback ảnh, và câu chữ lộ nội bộ (`kho`, `269 bài`, `viết trong 5 giây`, `Mình hiểu`, `Dựng lại`, `In / Lưu PDF`, `.ics`).
2. **Nghiên cứu chuẩn UX, Animation & Bản đồ 2026 (`data/thiet_ke_ui_2026-12-03/02_nghien_cuu_xu_huong_va_cong_nghe_ui.md`):**
   - Xác minh `react@19.3.1` đã có sẵn `<ViewTransition>` + kết hợp CSS Scroll-Driven đạt `0 KB` JS thêm và sạch 100% CSP `style-src 'self'` (tránh xung đột style động); đề xuất `lucide-react` (named imports) và Lightbox `<dialog>` + `<ViewTransition>`.
   - Cảnh báo kỹ thuật: nguồn tile CARTO (`basemaps.cartocdn.com`) từ 2025–2026 đòi API key hoặc chèn watermark; giải pháp `0 key`, `0 KB` JS và tương thích `TILE_TEMPLATE` + `FRONTEND_CSP_BAN_DO` là các endpoint REST của **Esri** (`World_Topo_Map` / `World_Street_Map` / `Light Gray Canvas`).
3. **Rà soát Phần 6 (Bản đồ), Phần 7 (Hỏi bằng ảnh) & Dữ liệu thật (`data/thiet_ke_ui_2026-12-03/03_ra_soat_ban_do_anh_va_co_hoi_san_pham.md`):**
   - **Bản đồ:** phát hiện `TrangBanDo.jsx` thiếu `tachGhim()` gây trùng khít `0,0 m` giữa *Phố đi bộ Nguyễn Đình Chiểu* & *Công viên ven sông Hương*; `BanDoLich.jsx` huỷ/dựng lại `L.map` mỗi lần cuộn đổi ngày và bấm danh sách lại mở tab ngoài thay vì bay tới ghim; hệ thống đã có sẵn toạ độ cho `41` quán kho và `115` khách sạn (`61` cơ sở gồm `40` homestay chưa có toạ độ).
   - **Hỏi bằng ảnh:** `55/55` mục có bài và ảnh mẫu, luồng đi thẳng hoạt động đúng; phát hiện lỗi mất `file` khi gặp 503/lỗi mạng (thiếu nút *Thử lại*), thiếu Drag & Drop, thiếu nút đóng `×` thẻ lỗi và rò blob URL.
   - **Kiểm đếm `24` quán cà phê kho:** `4` đã có trong `diem_v16`, **`1` đã đóng cửa vĩnh viễn (`Nhà Cũ Bistro` — loại bỏ)**, `4` đã có toạ độ trong `bang_quan_lich_v5`, `15` quán còn lại (`CỦI Coffee`, `Đề-Pô Cafe`, `DeChill`, `Quán Cà Phê Muối`…, loại `Ki-ốt Trà Huế` take-away).

## 2. Dựng bản mẫu HTML & Chốt 5 Quyết định Sản phẩm (`03/12/2026`)

Đội đã dựng `3` bản mẫu HTML tương tác dùng ảnh Huế thật (`data/thiet_ke_ui_2026-12-03/mau_html/`) để chủ dự án so sánh trực quan tại `1536×695`:
- **Mẫu 1:** Sông Hương Hiện đại (`B+C`)
- **Mẫu 2:** AI-First Studio Bento (`D`)
- **Mẫu 3:** Điện ảnh Cố Đô Đêm (`E` — **được chủ dự án chọn và bổ sung ngay nút chuyển Sáng ↔ Tối**)

Tổng hợp thành **Master Spec đã duyệt** tại `docs/superpowers/specs/2026-12-03-nang-cap-ui-mau-3-va-4-cum-hau-test-tay.md` (`sha256: 7da2b950b60d`) gồm trọn **5 quyết định**:
1. Sổ tay & Hồ sơ bỏ `Dựng lại` khi thành công, thay `In / Lưu PDF` bằng tải **Word (`.docx`)** dựng trên server (`python-docx`, cache JSON `0 USD`, sạch `[n]`, không ghi công ảnh); Lên kế hoạch giữ `.pptx`, bỏ `.ics`.
2. Thẻ lưu trú giữ đúng **3 nút**: *Tìm giá & đặt phòng* (Google) · *Booking.com* (bỏ tiền tố `"Khách sạn"`) · *Xem bản đồ* (Google Maps); bỏ Agoda, Traveloka, `Chép mẫu hỏi phòng`.
3. Đại tu đồng bộ toàn giao diện theo **Mẫu 3 (mặc định Tối Cố Đô Đêm + nút chuyển Sáng Cố Đô Ban Ngày, lưu `localStorage`, đọc bài/Sổ tay giấy sáng)**; `Cormorant Garamond` + `Be Vietnam Pro`, `lucide-react`, `<ViewTransition>` + CSS Scroll-Driven, tile Esri, gọt sạch chữ nội bộ.
4. Mở lại hỏi lại khi thiếu thông tin (thẻ chọn nhanh + nút *Xếp nhanh ngay* cho lập lịch tự do; gợi ý `3–5` cơ sở thật kèm 3 nút & hỏi lọc nhẹ cho câu nhờ đặt phòng).
5. Bổ sung 4 nâng cấp UX `0 USD` (Bản đồ đa lớp + đồng bộ 2 chiều · Hỏi ảnh 1-chạm Drag&Drop + ảnh mẫu + *Thử lại* · Liên hoàn Bài viết/Thời kỳ → Điểm gần `< 15 phút` → Bản đồ · Chip gợi ý hỏi tiếp `0 USD`).

## 3. Việc kế tiếp (phiên sau)

1. Bật `/swarm` thi công song song Spec `7da2b950b60d` (`be-rag`, `be-docx-plan`, `fe-design-system`, `fe-pages`, `reviewer`, `d`) và nghiệm thu đủ 4 lớp.
2. Gộp `main` → mở phiên **Carbon** đánh giá độc lập toàn hệ thống → đối chiếu & vá nếu cần → khoá bản đóng băng → chấm Bộ đánh giá niêm phong (trần `$1,00 USD`) → Docker `02` → AWS `01 → 05`.
