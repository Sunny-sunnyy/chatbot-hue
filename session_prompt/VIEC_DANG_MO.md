# Việc đang mở — cập nhật `18:23 08/12/2026`: ĐÃ XONG PHẦN 1 + PHẦN 2 + 4 ĐIỂM GỌN UI CHAT (`c0f07a29`); CHỜ KẾT QUẢ CODEX E2E & DỰNG BỘ THỰC NGHIỆM CHƯƠNG 4

> Sổ điều phối; luật `Session_Prompt.md`, cách làm `WORKFLOW.md`. Hạn 60 dòng.

## A. Hiện trạng (`18:23 08/12/2026`)

- **Đã hoàn tất & gộp vào `origin/main @ c0f07a29` (`$0,00 USD` phía A, review độc lập `APPROVED`, `check_fast` `28 passed`, `npm run build` `635ms`):**
  1. Phần 1 làm mới UI/câu chữ + lịch `1–7` ngày + gỡ Hồ sơ theo chủ đề (`cb069937`).
  2. Hai báo cáo Codex độc lập (`report_agent/2026-12-08/codex_de1_test_tu_do_tro_ly.md` & `codex_de2_research_khung_danh_gia.md`).
  3. Phần 2 Trợ lý Huế + vá toàn bộ 12 lỗi Đề 1 `F01–F12` (`8e793822` + `bffb7948`, `312 passed`).
  4. 4 điểm gọn UI trang Trợ lý (`c0f07a29`: nút Chép xuống chân bong bóng, tiêu đề/câu chào mới, gọn cột trái đẩy "Trợ lý làm được gì" lên trên).
- **Đã soạn sẵn 2 kịch bản E2E mới (`report_agent/2026-12-08/`):**
  - `kich_ban_test_e2e_tro_ly.md` (11 kịch bản / 10 nhóm cho Codex chạy trên `:8010` → xuất `codex_ket_qua_e2e_phan2.md`).
  - `kich_ban_hieu_test_e2e.md` (checklist 4 phần có ô tick cho Hiếu tự test trên trình duyệt).

### A.1. Bước kế tiếp ưu tiên (theo thứ tự)

1. **Nhận & xử lý kết quả tái kiểm E2E (phiên mới mở lên làm ngay):**
   - Đọc `report_agent/2026-12-08/codex_ket_qua_e2e_phan2.md` (sau khi Hiếu restart `:8010` và cho Codex chạy) + phản hồi test tay từ `kich_ban_hieu_test_e2e.md`.
   - Nếu còn lỗi thật (`P0`/`P1`/lỗi UI) → vá dứt điểm 1 lượt sạch sẽ trước khi đóng băng bản chạy thực nghiệm.
2. **Dựng Bộ Thực Nghiệm Chương 4 bản tinh gọn (từ thiết kế Codex Đề 2 `codex_de2_research_khung_danh_gia.md`):**
   - **Module E2E đa lượt (dùng chung cho Chế độ A hồi quy & trục E4 Chương 4):** code hóa 11 kịch bản trong `kich_ban_test_e2e_tro_ly.md` chạy thật qua SSE + đo lặp `pass^3` + assertion máy cho lịch/ăn uống/ràng buộc/reset/an toàn.
   - **Trục truy hồi & Ablation (60 câu qrels):** so sánh `dense` vs `dense_bm25_rrf` (BM25 trên top-30 dense hiện tại) vs `native_hybrid_rrf`.
   - **Trục Hỏi đáp + Web + Từ chối (80 câu phân tầng qua live SSE)** và **Ảnh + An toàn (36 ảnh + 12 cặp sạch–tấn công)** + hiệu chuẩn người chấm.
3. **Bổ sung 4 ảnh đại diện nhóm sạch (không watermark):** khi Hiếu cung cấp file vào `frontend/public/anh/mac_dinh/{khach_san,homestay,quan_an,ca_phe}.jpg` → `npm run build` và kiểm trên Bản đồ, Chỗ ở, Chat.
4. **Cập nhật báo cáo & giáo trình (`bai_hoc/giao_trinh/`, `bai_hoc/PIPELINE_THUYET_TRINH_20P.md`):** đồng bộ theo khuôn Khoa KHMT KN ĐMST 2026 và chèn bảng số liệu Chương 4 sau khi có kết quả thực nghiệm.
5. **Deploy AWS `$100` (Phương án B):** chỉ chạy `terraform apply` khi Hiếu duyệt lệnh deploy.

- **Theo dõi P2 cũ (07/12, kiểm xem còn tái hiện sau Phần 2 không):** `QA02-P2-01` (`thay_chu` 4/28 SSE), `QA02-P2-03` (citation mệnh đề ngoài kho ở câu gộp). (`QA02-P2-02` địa điểm bịa đã xử lý qua `du_thong_tin: bool` ở `8e793822` — chờ Codex E2E-09 xác nhận.)
- **Lưu ý vận hành:** server `:8010` do Hiếu bật/tắt; không tự tắt tiến trình của Hiếu. Qdrant `:6335` đang chạy (`9.540` điểm).

### A.2. Nhánh Git đang giữ
- **Đang giữ:** `main` (`origin/main`), **9 nhánh hồ sơ đối chiếu** (`thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`), và tạm giữ 1 nhánh local `tich-hop-spec-03-12`.
