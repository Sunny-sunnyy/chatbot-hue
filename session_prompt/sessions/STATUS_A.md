# STATUS_A — ĐÃ QUA KIỂM HỒI QUY `GO` (`12:22 09/12/2026`, `$0,0129 USD` kiểm hồi quy)

1. Đang dở: Không còn việc code dang dở. Đã kiểm hồi quy trực tiếp trên `:8010` thật (`a27e1087`) đạt 100% (`GO`), sẵn sàng đóng băng mã nguồn bước sang **Bộ Thực Nghiệm Chương 4**.
2. Đã hoàn thành trong trưa `09/12/2026`:
   - Kiểm hồi quy API/SSE + Playwright trên `:8010` (`20` lượt, `$0,0129 USD`, lưu tại `data/kiem_hoi_quy_p37_2026-12-09/` & `report_agent/2026-12-09/a_kiem_hoi_quy_p37.md`): xác nhận đạt toàn bộ `F01–F04`, `F06`, `F10`, `F13`, `GET /api/lich/pptx` (`685.677 B`), và UI Phương án 1 Light/Dark (đọc kiểm 8 ảnh PNG).
   - Trước đó đã vá, review Vòng 2 `APPROVED` (`56 passed` + `check_fast` `28 passed`) và đẩy `a27e1087` lên `origin/main`.
3. Việc kế tiếp + "xong khi":
   - Chốt cùng Hiếu kế hoạch dựng & chạy **Bộ Thực Nghiệm Chương 4 bản tinh gọn** (4 trục từ `codex_de2_research_khung_danh_gia.md`).
4. Ai chờ mình ↔ mình chờ ai: Chờ Hiếu chốt bắt đầu dựng Bộ Thực Nghiệm Chương 4.
5. Câu treo: 4 ảnh đại diện nhóm sạch (chưa có file); `terraform apply` AWS `$100`; cập nhật `bai_hoc/giao_trinh/` sau thực nghiệm Chương 4.
6. Thứ đang chạy / rác: `:8010` + Qdrant `:6335` (`9.540` điểm) đang bật bình thường; đã xóa `/tmp/kiem_hoi_quy_p37_api.py`, `/tmp/kiem_hoi_quy_p37_ui.py`; `git worktree list` chỉ còn cây chính `main`.
7. Bẫy của phiên:
   - Event `lich_khung` trong SSE của `/api/chat/stream` chứa trực tiếp `ngay` và `an` ở cấp 1 (`lich_khung["ngay"]`), không bọc lồng trong key `"lich"`.
