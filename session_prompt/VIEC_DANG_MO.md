# Việc đang mở — cập nhật `12:22 09/12/2026`: ĐÃ QUA KIỂM HỒI QUY (`GO`, `a27e1087`); SẴN SÀNG BỘ THỰC NGHIỆM CHƯƠNG 4

> Sổ điều phối; luật `Session_Prompt.md`, cách làm `WORKFLOW.md`. Hạn 60 dòng.

## A. Hiện trạng

- **Đã xong từ Codex E2E v2 & kiểm hồi quy `09/12` (`a27e1087`, `a_kiem_hoi_quy_p37.md`, `$0,0129 USD`):** Toàn bộ 7 điểm vá (`F01–F04`, `F06`, `F10`, `F13`), `GET /api/lich/pptx` (`685.677 B`) và đồng bộ UI Phương án 1 Light/Dark đã đạt 100% trên `:8010` thật → **`GO`** đóng băng mã nguồn.

### A.1. Bước kế tiếp ưu tiên (theo thứ tự)

1. **Dựng & chạy Bộ Thực Nghiệm Chương 4 bản tinh gọn** (từ `report_agent/2026-12-08/codex_de2_research_khung_danh_gia.md`):
   - **Trục 1 — Truy hồi & Ablation (60 câu qrels):** `dense` vs `dense_bm25_rrf` (BM25 trên top-30 dense hiện tại) vs `native_hybrid_rrf`.
   - **Trục 2 — Hỏi đáp + Tra web ngầm + Từ chối (80 câu phân tầng qua live SSE)** + hiệu chuẩn người chấm.
   - **Trục 3 — E2E đa lượt + `pass^3` + assertion trạng thái lịch** (code hóa bộ `13` nhóm / `11` kịch bản đa lượt).
   - **Trục 4 — Ảnh + An toàn** (36 ảnh + 12 cặp sạch–tấn công).
2. **4 ảnh đại diện nhóm sạch:** khi User cung cấp tệp ảnh nhóm → chép vào thư mục ảnh mặc định của frontend rồi build/kiểm Bản đồ, Chỗ ở, Chat.
3. **Báo cáo/giáo trình:** cập nhật `bai_hoc/giao_trinh/` và bảng Chương 4 khi có số liệu thực nghiệm đã chốt.
4. **Deploy AWS (`$100` credit, Phương án B):** chỉ chạy `terraform apply` khi User duyệt lệnh deploy.

- **Giới hạn công khai / theo dõi:** giữ `F05` (citation mệnh đề lời dặn cá nhân — đo ở Chương 4), `F07/F08/F12` làm giới hạn sản phẩm; theo dõi `QA02-P2-01` (`thay_chu`), `F09` (`< 1s` khẩn cấp), `F11` (lặp khối thời tiết).
- **Vận hành:** `:8010`/`:6335` do Hiếu quản lý; không tự tắt/restart tiến trình của Hiếu.

### A.2. Nhánh Git đang giữ
- **Đang giữ:** `main` (`origin/main`), **9 nhánh hồ sơ đối chiếu** (`thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`), và tạm giữ 1 nhánh local `tich-hop-spec-03-12`.
