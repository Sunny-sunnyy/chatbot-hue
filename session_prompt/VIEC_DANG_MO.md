# Việc đang mở — cập nhật `11:42 09/12/2026`: ĐÃ VÁ & GỘP `F01–F04`, `F06`, `F10`, `F13` + UI PHƯƠNG ÁN 1; CHỜ RESTART `:8010` & KIỂM LẠI TRƯỚC KHI ĐÓNG BĂNG CHƯƠNG 4

> Sổ điều phối; luật `Session_Prompt.md`, cách làm `WORKFLOW.md`. Hạn 60 dòng.

## A. Hiện trạng

- **Đã xong từ Codex E2E v2 (`report_agent/2026-12-09/codex_ket_qua_toan_dien_v2.md`, 194 POST chat, `$0.158 USD`, sao lưu tại `data/codex_e2e_toan_dien_v2_2026-12-09/`):** 0 P0, 0 5xx, 0 rò chéo 4 user, Cache 2 tầng đạt, 4/5 `P2QA` đạt.
- **Đã vá, qua review Vòng 2 `APPROVED` (`56 passed` + `check_fast` `28 passed`) và gộp vào `main`:** `F01–F02` (`LichV2.jsx` 6–7 ngày & đủ sở thích), `F03` (`presenter.py`/`itinerary_dining.py` đồng bộ `gio_toi_nhe` & `an`), `F04` (`conversations.py` giữ đáp `khoang_cach`), `F06` (`messages.py` sửa một phần), `F10` (chống double-click Hỏi→Dừng 350ms), `F13` (nhãn `"Xem bản đồ"`), đồng bộ UI Phương án 1 (`kp.css`, `gt.css`, `so_tay.css`), cập nhật `V2-10B` (`GET /api/lich/pptx`).

### A.1. Bước kế tiếp ưu tiên (theo thứ tự)

1. **Nghiệm thu nhanh bản vá `09/12` (ngay sau khi Hiếu restart `:8010` bằng `scripts/bat_he_thong.sh`):**
   - Kiểm lại UI Light/Dark trên trình duyệt (Trang chủ ↔ Khám phá đồng chiều cao & ô tìm trắng ở Light, Giới thiệu, Bài viết, Sổ tay) và retest các ca `F01–F04`, `F06`, `F10`, `F13` (gồm cả `F09`/`F11` nếu Hiếu muốn vá thêm trước khi đóng băng).
   - Xác nhận đạt để đóng băng mã nguồn bước vào Thực nghiệm Chương 4.
2. **Dựng Bộ Thực Nghiệm Chương 4 bản tinh gọn** từ `codex_de2_research_khung_danh_gia.md`:
   - E2E đa lượt/SSE + `pass^3`/assertion trạng thái; truy hồi/qrels và ablation `dense` – `BM25 top30` – `native_hybrid_rrf`; hỏi đáp/web/từ chối; ảnh/an toàn và hiệu chuẩn người chấm.
3. **4 ảnh đại diện nhóm sạch:** khi User cung cấp tệp ảnh nhóm → chép vào thư mục ảnh mặc định của frontend rồi build/kiểm Bản đồ, Chỗ ở, Chat.
4. **Báo cáo/giáo trình:** cập nhật `bai_hoc/giao_trinh/` và bảng Chương 4 khi có số liệu thực nghiệm đã chốt.
5. **Deploy AWS (`$100` credit, Phương án B):** chỉ chạy `terraform apply` khi User duyệt lệnh deploy.

- **Giới hạn công khai / theo dõi:** giữ `F05` (citation mệnh đề lời dặn cá nhân — đo ở Chương 4), `F07/F08/F12` làm giới hạn sản phẩm; theo dõi `QA02-P2-01` (`thay_chu`), `F09` (`< 1s` khẩn cấp), `F11` (lặp khối thời tiết).
- **Vận hành:** `:8010`/`:6335` do Hiếu quản lý; không tự tắt/restart tiến trình của Hiếu.

### A.2. Nhánh Git đang giữ
- **Đang giữ:** `main` (`origin/main`), **9 nhánh hồ sơ đối chiếu** (`thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`), và tạm giữ 1 nhánh local `tich-hop-spec-03-12`.
