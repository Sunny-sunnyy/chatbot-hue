# Bàn giao hiện tại — hue_rag (`23:24 03/12/2026`, Kết phiên sau thi công xong Spec `7da2b950b60d`, gộp `--squash` vào `main @ 820960a7` & soạn đề bài Carbon High)

## Phiên sau đọc trước (bắt buộc)
1. Đọc theo thứ tự `session_prompt/START_SESSION.md` → `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `data/bo_nho_agent/MEMORY.md`, `session_prompt/sessions/STATUS_A.md`.
2. **Đẩy `git push origin main` ngay đầu phiên** (tối `03/12` đã gộp `--squash` vào `main` cục bộ nhưng gác push sang sáng mai theo thoả thuận với chủ dự án).
3. **Đọc kết quả đánh giá xuyên đêm của `Gemini 4 Carbon (High)`:** `data/danh_gia_carbon_2026-12-03/KET_QUA_DANH_GIA_CARBON_HIGH.md` (đề bài ở `data/danh_gia_carbon_2026-12-03/DE_BAI_CARBON_HIGH.md`), đối chiếu thực tế, báo chủ dự án và xử lý các lỗi `P0/P1` + phần cập nhật giáo trình `bai_hoc/giao_trinh/` (`d`).

## 1. Mốc mã nguồn, môi trường & kiểm chứng tối `03/12/2026`
- **Mã nguồn:** `main @ 820960a7` (84 file gộp `--squash` từ nhánh tích hợp `tich-hop-spec-03-12` @ `349c5cc8`, chưa push `origin/main`).
- **Môi trường cây chính `/home/minhhieu/hue_rag`:** đã chạy `uv sync --offline` (`python-docx 1.2.0`), `npm --prefix frontend ci --offline && npm --prefix frontend run build` (`831ms`, `0` lỗi), `ruff check backend/` sạch, `pytest` 5 file cốt lõi trên `main` **`116 passed`**.
- **Bằng chứng review (`reviewer` 2 vòng, kết luận `Đạt`):** vòng 1 (`Neon XHigh`) phát hiện `F1–F7` + `M1–M6`; sau khi `integrator` vá tại `349c5cc8`, vòng 2 (`Hydrogen High`) xác nhận đóng sạch `F1–F7` + `M1–M6` + `profiles.py`, `459 passed, 0 failed` (`22` lỗi thiết lập do Qdrant `:6335` chặn mạng sandbox), Playwright thật (`1536×695` & `390×844`) sạch JS/CSP/tràn ngang, xuất `.docx` Sổ tay & Hồ sơ thật sạch `[n]` và `0` ghi công ảnh.
- **Lưu ý hệ thống trên máy:** nếu server `:8010` cũ từ `02/12` vẫn chạy, cần chạy lại `scripts/bat_he_thong.sh` để nạp code mới trên `main` và nối Qdrant `:6335`. Chi phí OpenAI ngày `03/12`: **`$0 USD`**.

## 2. Những điểm mới chốt thêm tối `03/12` (ngoài 5 quyết định chiều `03/12`)
1. **Mô hình Hỏi lại 3 tầng:** Tầng 1a thiếu ngày (`1–5` ngày) · Tầng 1b thiếu thành phần/thể lực ở đoàn đặc thù (`can_bo_sung` + nút *Xếp nhanh ngay*) · Tầng 2 đủ cốt lõi kèm `3–4` chip tinh chỉnh `0 USD` ngay dưới lịch · Tầng 3 câu nhờ đặt phòng nói thật 1 câu + gợi ý ngay `3–5` cơ sở thật kèm chip lọc tại chỗ `0 USD`.
2. **Bản đồ nền tối gốc Esri & `.reading-paper`:** trang đọc Bài viết (`KhamPha.jsx`), Hồ sơ (`HoSo.jsx`) và Sổ tay (`SoTay.jsx`) giữ nền giấy sáng `.reading-paper` (`#FAF8F4`) trên cả hai chế độ; các màn hình khác chuyển Tối↔Sáng; bản đồ chế độ Tối dùng `Canvas/World_Dark_Gray_Base` + `Canvas/World_Dark_Gray_Reference` của Esri (đã kiểm `0` lỗi CSP; chưa tải tile ảnh qua mạng thật trong sandbox).
3. **Giáo trình & Phiên Carbon High:** hoãn cập nhật `bai_hoc/giao_trinh/` sang sau khi có kết quả Carbon High; cho phép phiên **Carbon High** chạy test thật toàn hệ thống dưới **trần OpenAI `$2,00–$2,50 USD`**.
