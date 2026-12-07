# STATUS_A — ĐÃ XONG VIỆC 1 (`15:55 07/12/2026`, `$0,00 USD`)

1. Đang dở: **Không còn việc dở.** Việc tinh chỉnh UI `#/kham-pha` & 4 chỗ câu từ đã gộp sạch vào `main @ 8dcaf1c8` và dựng lại `frontend/dist`.
2. Đã hoàn thành trong phiên chiều `07/12/2026` (`$0,00 USD`):
   - **Tinh chỉnh UI `#/kham-pha` & bỏ 4 chỗ số đếm kho nội bộ (`main @ 8dcaf1c8`, review chéo độc lập `APPROVED`):** sửa `frontend/src/KhamPha.jsx`, `frontend/src/kp.css`, `frontend/src/TrangBanDo.jsx`, `frontend/src/HoSo.jsx`; dựng lại `frontend/dist`; kiểm thực tế trên Playwright Chromium (`:8025`: 4 câu từ mới, đổi ảnh theo lĩnh vực, tự chuyển ảnh sau `7,5s`, giữ yên khi `prefers-reduced-motion: reduce`, `0` lỗi console); tắt sạch `:8025` và dọn sạch worktree `/tmp/hr_a_ui_kham_pha`.
   - **Đồng bộ sổ hiện trạng:** cập nhật `HIEN_TRANG.md` (khớp dọn nhánh Git & sha `4D` `8fe2f6c9`), `VIEC_DANG_MO.md`, `CURRENT_HANDOFF.md`, `data/bo_nho_agent/MEMORY.md`.
3. Việc kế tiếp + "xong khi":
   - **Deploy AWS `$100` thật (chờ Hiếu duyệt sau khi test local):** Guide 0 → Guide 5 (`terraform apply` tầng `01`, `03`, `04`).
4. Ai chờ mình ↔ mình chờ ai: Chờ Hiếu kiểm giao diện local và báo bước tiếp theo.
5. Câu treo: Lệnh `terraform apply` lên AWS thật khi Hiếu test local xong.
6. Thứ đang chạy / rác (`15:55 07/12/2026`):
   - `git worktree list`: chỉ còn `/home/minhhieu/hue_rag [main]` (`0` worktree phụ).
   - `/tmp/hr_*`: trống; `:8025` đã tắt; Qdrant `:6335` đang bật (`9.540` điểm); chi phí phiên: **`$0,00 USD`**.
7. Bẫy của phiên:
   - Trong `frontend/src/hieu_ung.css`, lớp `.hien` bị buộc `opacity: 0` khi không có `.da-hien`, còn `.anh-troi` chạy animation `transform` 14s ⇒ ảnh banner cross-fade phải dùng lớp `.show` (như `TrangChu.jsx`), không dùng `.hien` hay `.anh-troi`.
