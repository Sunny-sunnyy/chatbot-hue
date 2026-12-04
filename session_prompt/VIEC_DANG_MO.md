# Việc đang mở (sổ việc — cập nhật `17:18 04/12/2026`: ĐÃ XONG GÓI VÁ B `b4d24ead` + 3 ĐỀ BÀI CARBON HIGH)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng tại `origin/main @ b4d24ead` (`17:18 04/12/2026`)

- **Đã hoàn tất & đẩy lên `origin/main`:**
  - Gói Vá A1 + A2 (`9121154e`), chuyển trang + `duLieuCache.js` (`612d592`), UI Khám phá (`62551f66`), Gói Vá A3 22 file giáo trình/Runbook (`8765110c`), tag `freeze-2026-12-04`, Bộ B niêm phong (`30/35 PASS`, `$0,0486 USD`), kiểm Docker `02_*` (`hue-rag-app:8765110`, `3,5 GB`).
  - **Gói Vá B (`p32-goi-va-b` → `b4d24ead`, `reviewer-b` `APPROVED` vòng 2):**
    - `B-P0-01` (Phương án A Hiếu chốt): `EMERGENCY_ANSWER` cố định (`112/113/114/115`), `fixed_outcome="emergency"`, không tìm kho, không gán `tu_choi_kho`.
    - `B-P1-01`: `citations.py` miễn nhãn `ltl.NHAN` đầu/cuối dòng (kể cả Markdown) không nuốt câu thiếu `[n]`; `viet_lai_het_luot` có fallback `_cuu_luu_tru_du_phong` giữ thẻ `luu_tru`.
    - **Kiểm `b4d24ead`:** `uv run pytest -q backend/tests/` → `2.798 passed` (5 lỗi thiếu key không `--env-file .env`, 1 lỗi cũ sẵn ở `test_wave8_generation.py:507`). Chạy thật 4 câu công khai trên `:8019` (`$0,0087 USD`): `0 retracted`, `0 cit_cau_viet_lai`; phát hiện câu lưu trú kèm ngân sách (`500k–1tr`) trả từ chối kho + web `17,41s` dù giữ 5 thẻ `luu_tru`.
  - **Bộ 3 đề bài Carbon High (`data/danh_gia_carbon_2026-12-04/`):** `DE_BAI_01_DANH_GIA_E2E.md` (`$1 USD`, nửa đêm), `DE_BAI_02_DINH_HUONG_NANG_CAP.md` (`0 USD`, chạy ngay), `DE_BAI_03_DEVOPS_DEPLOY.md` (`0 USD`, chạy ngay).

### A.1. Việc đang mở / kế tiếp
1. **Chờ 3 lượt đánh giá & nghiên cứu Carbon High (`KET_QUA_01..03`):**
   - Hiếu chạy Đề bài 02 & 03 ngay (`0 USD`) và chạy Đề bài 01 vào nửa đêm (`<= $1,00 USD`). Khi nhận đủ 3 báo cáo: tổng hợp, đối chứng `0 USD` và trình Hiếu chọn hướng nâng cấp (Agent / Harness / Tools / RAG / Eval) + nền tảng deploy (Cloudflare vs VPS vs AWS vs PaaS).
2. **Việc tồn đọng nhỏ sau Gói Vá B (`B-P1-02` & test cũ):**
   - Xử lý câu hỏi lưu trú kèm ngân sách cụ thể (`500k–1tr` không bị rơi vào từ chối kho + web `17,4s`).
   - Điền mặc định `nguoi_lon=2, kieu_di="can_bang"` phía máy chủ cho API caller `chon_so_ngay` (`freeform_planning.py` / `planning_service.py`).
   - Kiểm tra / cập nhật bài test cũ lỗi sẵn từ trước (`test_cluster2_tool_limit_partial_synthesis_and_router_finance_out_of_scope` ở `test_wave8_generation.py:507`).
   - Đóng gói lại Docker (`deploy/02_*`) từ `main` mới sau khi hoàn tất đợt vá/nâng cấp kế tiếp, trước khi deploy.
3. **Dọn dẹp Git (mục A.2)** → chờ Hiếu duyệt xoá các nhánh/worktree cũ.

### A.2. Nhánh Git đang giữ (chờ chủ dự án duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `p31-*` + `p32-goi-va-b` (`41c3c27`→`7baaeea` đã `--squash` vào `b4d24ead`): `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `p31-*` (6), `p32-goi-va-b` (1), `stash@{0}`, các nhánh `refactor-2a-*` và `swarm-*` cũ.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
