# Việc đang mở — cập nhật `22:38 08/12/2026`: ĐÃ VÁ `P2QA-01..05` + THỰC NGHIỆM (`64a65c44`); CHỜ RESTART `:8010` & CODEX CHẠY `kich_ban_test_toan_dien_v2.md`

> Sổ điều phối; luật `Session_Prompt.md`, cách làm `WORKFLOW.md`. Hạn 60 dòng.

## A. Hiện trạng (`22:38 08/12/2026`)

- **Đã hoàn tất & gộp vào `main @ 64a65c44` (`~$0,097 USD` tổng thực nghiệm < trần `$2,00 USD`, review độc lập `APPROVED`, `npm run build` `913ms`, `check_fast` `28 passed`):**
  1. **Vá dứt điểm 5 điểm `P2QA-01..05`** từ `codex_ket_qua_e2e_phan2.md`: `P2QA-03` (gỡ Booking.com BE+FE còn 2 nút), `P2QA-04` (giữ `nguon` khi hoàn tác & đổi mưa), `P2QA-05` (lời từ chối thân thiện theo ngữ cảnh), `P2QA-02` (LLM `rang_buoc_chua_loc` + regex fallback chỉ khi rỗng), `P2QA-01` (`MAX_TURNS=5`, `giu_dap_rut_gon=700`, `tom_tat_hoi_thoai` sau `pick_route == tro_ly_hue`).
  2. **Thực nghiệm đối chứng thật (Qdrant + OpenAI API) & báo cáo Chương 4:** `report_agent/2026-12-08/a_thu_nghiem_p2qa01_p2qa02.md` (`B0/H1/H2` cho `P2QA-02` `$0.004342 USD`; `M0/M1/M2` cho `P2QA-01` `$0.047796 USD` + ~$0.045 bản nháp timeout).
  3. **Bộ kịch bản E2E toàn diện v2:** `report_agent/2026-12-08/kich_ban_test_toan_dien_v2.md` (13 nhóm: hỏi đáp, đa lượt 5–6 lượt, lịch 1–7d/đổi mưa/hoàn tác, nháp & ràng buộc, lưu trú, chống bịa/giá thật, ngoài phạm vi/khẩn cấp/tiêm lệnh, Cache 2 tầng tức thì & +5 phút, 4 người dùng song song + va chạm khóa cùng phiên, SSE ngắt giữa chừng & `pass^3`).

### A.1. Bước kế tiếp ưu tiên (theo thứ tự)

1. **Nhận & xử lý kết quả Codex E2E v2 (ngay sau khi Hiếu restart `:8010` và chạy xong):**
   - Đọc báo cáo Codex chạy theo `report_agent/2026-12-08/kich_ban_test_toan_dien_v2.md` + phản hồi kiểm tay trình duyệt nếu có.
   - Vá nốt nếu còn lỗi `P0`/`P1`/concurrency/cache rồi đóng băng mã nguồn cho Bộ Thực Nghiệm Chương 4.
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
