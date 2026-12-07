# STATUS_A — ĐÃ XONG GÓI VÁ 4 LỖI HẬU CODEX (`19:55 07/12/2026`, `$0,00 USD`)

1. Đang dở: **Không còn việc dở.** Gói vá 4 lỗi (`QA02-P1-01..03` + `UX05`) đã qua review chéo độc lập Vòng 2 (`APPROVED`), gộp vào `origin/main @ c84c201d`, dựng lại `frontend/dist` (`978ms`) và vượt `scripts/check_fast.sh` (`28 passed`).
2. Đã hoàn thành trong phiên chiều–tối `07/12/2026` (`$0,00 USD` phía A; Codex chạy 2 đề bài riêng tổng `$0,0643 USD`):
   - **Tinh chỉnh UI `#/kham-pha` & bỏ 4 chỗ số đếm kho nội bộ (`8dcaf1c8`, review độc lập `APPROVED`).**
   - **Cập nhật kịch bản tự test E2E cho Hiếu (`fbaeeba8`):** `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` đồng bộ 100% Nhịp 1..4 + UI mới + 8 ảnh `[Chụp ảnh Ch.4]`.
   - **Đọc toàn bộ tài liệu KN ĐMST 2026 & tạo 2 đề bài Codex:** `data/danh_gia_codex_2026-12-07/DE_BAI_01_NGUOI_DUNG_THUC_TE.md` & `DE_BAI_02_HOI_DONG_KN_DMST_VA_QA.md`; Codex đã hoàn tất cả 2 báo cáo (`KET_QUA_01` SUS 70/100, `KET_QUA_02` QA 7,7 / AWS 7,0 / Hội đồng 7,2, `GO WITH MINOR FIXES`).
   - **Vá trọn 4 lỗi ưu tiên sau Codex (`c84c201d`, review chéo Vòng 2 `APPROVED`, `103 passed` + `check_fast` `28 passed`):**
     - `QA02-P1-01`: `planning_service.py` `dong_neu_mua` đồng bộ bộ lọc đoàn (`lon_tuoi`/`tre_em`), ngày đóng cửa (`dung_thu`/`tam_dung`) và nhãn `(có phần trong nhà)`.
     - `QA02-P1-02`: `theKhachSan.js` + `chat.jsx` đồng bộ thẻ lưu trú với cơ sở trợ lý nhắc trong câu trả lời (giữ nguyên lọc chip `ungVien` của luồng `dat_cho`).
     - `QA02-P1-03`: `freeform_planning.py` + `planning_flow.py` nối câu bổ sung dài sau `thieu_ngay` vào nhánh lập lịch tự do (không ghép `cau_goc` nếu lượt 2 là câu lập lịch độc lập mới).
     - `UX05`: `chat.jsx` `laBaiCuThe` chặn nguồn công cụ không có `bai_id`.
     - Khóa bằng `backend/tests/test_fix_codex4.py`.
3. Việc kế tiếp + "xong khi":
   - Hiếu khởi động lại server `:8010` (`scripts/bat_he_thong.sh`) để nạp code + `frontend/dist` mới và tự test full E2E theo `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md`.
   - **Phiên mới:** bàn cập nhật giáo trình, `bai_hoc/PIPELINE_THUYET_TRINH_20P.md`, số lượng người pilot Ch.4 KN ĐMST, và chốt thời điểm `terraform apply` AWS `$100`.
4. Ai chờ mình ↔ mình chờ ai: Chờ Hiếu test tay full E2E và mở phiên mới cho phần báo cáo/giáo trình.
5. Câu treo: Lệnh `terraform apply` lên AWS thật; bàn báo cáo KN ĐMST & pilot người dùng ở phiên sau.
6. Thứ đang chạy / rác (`19:55 07/12/2026`):
   - `git worktree list`: chỉ còn `/home/minhhieu/hue_rag [main]` (`0` worktree phụ); `/tmp/hr_*` trống; Qdrant `:6335` bật (`9.540` điểm); không chạm server `:8010` của Hiếu.
7. Bẫy của phiên:
   - Trong `frontend/src/chat.jsx` (`ChatKhachSan`), luồng `dat_cho` có đồng thời `turn.luuTru.co_so` và `turn.luuTru.ung_vien` ⇒ khi lọc nhóm bằng chip phải lọc trên `ungVien` trước khi fallback sang `co_so`.
