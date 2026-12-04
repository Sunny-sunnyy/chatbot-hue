# Việc đang mở (sổ việc — cập nhật `18:59 04/12/2026`: XONG ĐỀ BÀI 02 & 03 CARBON HIGH + CHỐT PHƯƠNG ÁN B DEPLOY AWS `$100`)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng tại `origin/main` (code sản phẩm `b4d24ead`, cập nhật `18:59 04/12/2026`)

- **Đã hoàn tất & đẩy lên `origin/main`:**
  - Gói Vá A1 + A2 (`9121154e`), chuyển trang + `duLieuCache.js` (`612d592`), UI Khám phá (`62551f66`), Gói Vá A3 22 file giáo trình/Runbook (`8765110c`), tag `freeze-2026-12-04`, Bộ B niêm phong (`30/35 PASS`, `$0,0486 USD`), kiểm Docker `02_*` (`hue-rag-app:8765110`, `3,5 GB`).
  - **Gói Vá B (`p32-goi-va-b` → `b4d24ead`, `reviewer-b` `APPROVED` vòng 2):**
    - `B-P0-01` (Phương án A Hiếu chốt): `EMERGENCY_ANSWER` cố định (`112/113/114/115`), `fixed_outcome="emergency"`, không tìm kho, không gán `tu_choi_kho`.
    - `B-P1-01`: `citations.py` miễn nhãn `ltl.NHAN` đầu/cuối dòng (kể cả Markdown) không nuốt câu thiếu `[n]`; `viet_lai_het_luot` có fallback `_cuu_luu_tru_du_phong` giữ thẻ `luu_tru`.
    - **Kiểm `b4d24ead`:** `uv run pytest -q backend/tests/` → `2.798 passed` (5 lỗi thiếu key không `--env-file .env`, 1 lỗi cũ sẵn ở `test_wave8_generation.py:507`). Chạy thật 4 câu công khai trên `:8019` (`$0,0087 USD`): `0 retracted`, `0 cit_cau_viet_lai`; phát hiện câu lưu trú kèm ngân sách (`500k–1tr`) trả từ chối kho + web `17,41s` dù giữ 5 thẻ `luu_tru`.
  - **Bộ 3 đề bài Carbon High (`data/danh_gia_carbon_2026-12-04/`):**
    - **Đề bài 03 (`0 USD`) — ĐÃ XONG:** báo cáo đối sánh đa nền tảng tại `KET_QUA_03_DEVOPS_DEPLOY.md`; kiểm toán chuyên sâu `deploy/01 → 05` & **chủ dự án đã chốt `Phương án B` cho tài khoản AWS `$100` credit đã có sẵn** (hồ sơ đặc tả đầy đủ tại `KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`, chưa sửa code/`deploy/`).
    - **Đề bài 02 (`0 USD`) — ĐÃ XUẤT BÁO CÁO:** `KET_QUA_02_DINH_HUONG_NANG_CAP.md` (`18:55 04/12`).
    - **Đề bài 01 (`<= $1,00 USD`, cổng `:8021`) — CHỜ CHẠY NỬA ĐÊM:** `DE_BAI_01_DANH_GIA_E2E.md`.

### A.1. Việc đang mở / kế tiếp
1. **Chạy nốt Đề bài 01 E2E nửa đêm & Tổng hợp đối chứng `KET_QUA_01 + KET_QUA_02`:**
   - Sau khi có `KET_QUA_01_DANH_GIA_E2E.md`: tổng hợp, kiểm chứng `0 USD` trên code thật và trình chủ dự án chốt gói nâng cấp hệ thống (Agent / Harness / Tools / RAG / Eval).
2. **Việc tồn đọng nhỏ sau Gói Vá B (`B-P1-02` & test cũ):**
   - Xử lý câu hỏi lưu trú kèm ngân sách cụ thể (`500k–1tr` không bị rơi vào từ chối kho + web `17,4s`).
   - Điền mặc định `nguoi_lon=2, kieu_di="can_bang"` phía máy chủ cho API caller `chon_so_ngay` (`freeform_planning.py` / `planning_service.py`).
   - Kiểm tra / cập nhật bài test cũ lỗi sẵn từ trước (`test_cluster2_tool_limit_partial_synthesis_and_router_finance_out_of_scope` ở `test_wave8_generation.py:507`).
3. **Thi công Phương án B Deploy AWS `$100` Credit *(ĐỨNG CHỜ lệnh `"làm đi"` sau mục 1–2)*:**
   - Đọc đặc tả tại `data/danh_gia_carbon_2026-12-04/KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`: **Gói B.1** (`SQLite WAL` lưu bền `ConversationStore` + cache Hồ sơ sau `HUE_STATE_DB_PATH` + LRU `rate_limit.py`), **Gói B.2** (`feedback_events.jsonl` + đồng bộ S3 `feedback-backups/*`), **Gói B.3** (vá 5 điểm hở `deploy/01 → 05`: `Dockerfile` bỏ layer `chown` trùng `497 MB`, tầng `04` CloudWatch đo đủ 5 nguồn OpenAI + `/health` ngoài `auth.caddy`, trần IP `200/1000`, cặp lịch `23:30` tắt / `07:00` bật + IAM Role lịch ở tầng `01`, regex mở máy Free Plan `c7i-flex`/`m7i-flex` & chờ Qdrant `green`), vượt đủ 6 cổng nghiệm thu trước khi đóng gói Docker từ `main` mới và triển khai AWS.
4. **Dọn dẹp Git (mục A.2)** → chờ Hiếu duyệt xoá các nhánh/worktree cũ.

### A.2. Nhánh Git đang giữ (chờ chủ dự án duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `p31-*` + `p32-goi-va-b` (`41c3c27`→`7baaeea` đã `--squash` vào `b4d24ead`): `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `p31-*` (6), `p32-goi-va-b` (1), `stash@{0}`, các nhánh `refactor-2a-*` và `swarm-*` cũ.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
