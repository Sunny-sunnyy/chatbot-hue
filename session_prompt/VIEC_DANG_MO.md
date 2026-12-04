# Việc đang mở (sổ việc — cập nhật `19:40 04/12/2026`: XONG & CHỐT CẢ ĐỀ BÀI 02 `PHƯƠNG ÁN A` + ĐỀ BÀI 03 `PHƯƠNG ÁN B` AWS `$100`)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng tại `origin/main` (code sản phẩm `b4d24ead`, cập nhật `19:40 04/12/2026`)

- **Đã hoàn tất & đẩy lên `origin/main`:**
  - Gói Vá A1 + A2 (`9121154e`), chuyển trang + `duLieuCache.js` (`612d592`), UI Khám phá (`62551f66`), Gói Vá A3 22 file giáo trình/Runbook (`8765110c`), tag `freeze-2026-12-04`, Bộ B niêm phong (`30/35 PASS`, `$0,0486 USD`), kiểm Docker `02_*` (`hue-rag-app:8765110`, `3,5 GB`).
  - **Gói Vá B (`p32-goi-va-b` → `b4d24ead`, `reviewer-b` `APPROVED` vòng 2):**
    - `B-P0-01` (Phương án A Hiếu chốt): `EMERGENCY_ANSWER` cố định (`112/113/114/115`), `fixed_outcome="emergency"`, không tìm kho, không gán `tu_choi_kho`.
    - `B-P1-01`: `citations.py` miễn nhãn `ltl.NHAN` đầu/cuối dòng (kể cả Markdown) không nuốt câu thiếu `[n]`; `viet_lai_het_luot` có fallback `_cuu_luu_tru_du_phong` giữ thẻ `luu_tru`.
    - **Kiểm `b4d24ead`:** `uv run pytest -q backend/tests/` → `2.798 passed` (5 lỗi thiếu key không `--env-file .env`, 1 lỗi cũ sẵn ở `test_wave8_generation.py:507`). Chạy thật 4 câu công khai trên `:8019` (`$0,0087 USD`): `0 retracted`, `0 cit_cau_viet_lai`; phát hiện câu lưu trú kèm ngân sách (`500k–1tr`) trả từ chối kho + web `17,41s` dù giữ 5 thẻ `luu_tru`.
  - **Bộ 3 đề bài Carbon High (`data/danh_gia_carbon_2026-12-04/`):**
    - **Đề bài 03 (`0 USD`) — ĐÃ XONG:** báo cáo đối sánh đa nền tảng tại `KET_QUA_03_DEVOPS_DEPLOY.md`; kiểm toán chuyên sâu `deploy/01 → 05` & **chủ dự án đã chốt `Phương án B` cho tài khoản AWS `$100` credit đã có sẵn** (hồ sơ đặc tả đầy đủ tại `KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`, chưa sửa code/`deploy/`).
    - **Đề bài 02 (`0 USD`) — ĐÃ XONG & CHỐT `PHƯƠNG ÁN A` (`19:29–19:34 04/12`):** báo cáo tổng hợp toàn văn `KET_QUA_02_DINH_HUONG_NANG_CAP.md` (`2.159` dòng, `/swarm` 7 worker + 2 vòng kiểm toán `verifier`, kèm `nhap_02_a..f.md`). Chủ dự án đã chốt **Phương án A** (gói tối ưu kỹ thuật/bảo mật/cache/`CiteFix`/harness Pha 1 + CI nhẹ `Hạng #1→#10` + mở đúng 2 nâng cấp UI `0 USD`: `F2` Link nén `#s=...` & Mã QR `.pptx`/`.docx` + danh mục nguồn cuối `.docx`, và `F5` Chip 1-chạm đổi buổi mưa cao sang điểm có mái che; giữ `P0-5` 1 mật khẩu cửa vào chỉ tháo sát ngày bảo vệ, không thêm rào trần USD mới; chưa sửa code).
    - **Đề bài 01 (`<= $1,00 USD`, cổng `:8021`) — CHỜ CHẠY NỬA ĐÊM:** `DE_BAI_01_DANH_GIA_E2E.md`.

### A.1. Việc đang mở / kế tiếp
1. **Chạy nốt Đề bài 01 E2E nửa đêm & Đối chứng gộp vào Lộ trình đã chốt:**
   - Sau khi có `KET_QUA_01_DANH_GIA_E2E.md`: kiểm chứng `0 USD` xem có phát hiện thêm lỗi thực chiến E2E mới nào ngoài danh mục đã chốt ở `KET_QUA_02` (`Phương án A`) không; nếu có lỗi mới chạm thứ người dùng thấy thì báo chủ dự án, còn lại gộp thẳng vào kế hoạch thi công khi chủ dự án nói `"làm đi"`.
2. **Thi công Gói Nâng cấp `Phương án A` (Đề bài 02) *(ĐỨNG CHỜ lệnh `"làm đi"` sau `DE_BAI_01`)*:**
   - Đọc đặc tả tại `data/danh_gia_carbon_2026-12-04/KET_QUA_02_DINH_HUONG_NANG_CAP.md` (Mục 5.3, Mục 5.5 & Mục 6.2):
     - **Chặng 1 (Sửa lỗi đỏ & bảo mật):** Vá tam giác lỗi câu lưu trú ngân sách `500k–1tr` (`postprocess.py`, `lodging_recommendations.py`, `web_gate.py` — `17,41s → ~4,5s`); `Lazy Session` (`SEC-03`, khớp Gói `B.1` AWS) + kiểm `pathname` link ở `markdown.js` (`SEC-02`) + lọc Unicode sớm & `<cau_hoi_nguoi_dung>` (`SEC-05`) + giới hạn `/api/bao_sai` (`SEC-06`); điền mặc định `nguoi_lon=2, kieu_di="can_bang"` cho `chon_so_ngay`; sửa `test_wave8_generation.py:507`, đảo chiều `conftest.py` offline `0 USD`, xóa file chết `lich_ics.js`/`ics_export.py`/`itinerary_v1.py`, đưa `mo_ngay.sh kiem` về `0` lỗi.
     - **Chặng 2 (Cache, CiteFix, Harness Pha 1, CI & Mobile UX):** Nén schema `$defs/$ref` (`-3.800t/lượt`) + khóa 4 lỗ rò `Prompt Cache` + cộng `usd_bo`; `SentenceStreamBuffer + CiteFix` xóa giật chữ `thay_chu` (nhánh đo cặp); `UUID5 retrieve O(1)` + `vocab_map` + vá lỗi nhớ `#62` + `context_manifest.yaml` (65/65 điểm có khoảng cách); `ly_do_ngan` đầu khuôn `SuaLich` + neo quán ăn + đo `parallel_tool_calls=True`; rút `settings.yaml < 60` dòng Pha 1 + sửa phạt oan `[11+]` Eval + `scripts/check_fast.sh` (`< 25s`, cấm `-n auto`) + `handover_criteria.py`; bật kéo 1 ngón `TrangBanDo.jsx:215`, xoắn ốc vàng `tachGhim`, cắt nửa bundle 4G & tách `chat.jsx`.
     - **Chặng 3 (2 nâng cấp UI đã duyệt `0 USD`):** `F2` (Nút sao chép Link lịch trình nén `#s=...` + in Mã QR góc bìa `.pptx`/`.docx` + danh mục bài nguồn cuối `.docx`, giữ luật F5 trang sạch) + `F5` (Chip 1-chạm đổi buổi mưa cao sang điểm có mái che trên `LichV2.jsx` kèm `Hoàn tác`).
3. **Thi công Phương án B Deploy AWS `$100` Credit *(ĐỨNG CHỜ lệnh `"làm đi"` sau mục 1–2)*:**
   - Đọc đặc tả tại `data/danh_gia_carbon_2026-12-04/KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`: **Gói B.1** (`SQLite WAL` lưu bền `ConversationStore` + cache Hồ sơ sau `HUE_STATE_DB_PATH` + LRU `rate_limit.py`), **Gói B.2** (`feedback_events.jsonl` + đồng bộ S3 `feedback-backups/*`), **Gói B.3** (vá 5 điểm hở `deploy/01 → 05`: `Dockerfile` bỏ layer `chown` trùng `497 MB`, tầng `04` CloudWatch đo đủ 5 nguồn OpenAI + `/health` ngoài `auth.caddy`, trần IP `200/1000`, cặp lịch `23:30` tắt / `07:00` bật + IAM Role lịch ở tầng `01`, regex mở máy Free Plan `c7i-flex`/`m7i-flex` & chờ Qdrant `green`), vượt đủ 6 cổng nghiệm thu trước khi đóng gói Docker từ `main` mới và triển khai AWS.
4. **Dọn dẹp Git (mục A.2)** → chờ Hiếu duyệt xoá các nhánh/worktree cũ.

### A.2. Nhánh Git đang giữ (chờ chủ dự án duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `p31-*` + `p32-goi-va-b` (`41c3c27`→`7baaeea` đã `--squash` vào `b4d24ead`): `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `p31-*` (6), `p32-goi-va-b` (1), `stash@{0}`, các nhánh `refactor-2a-*` và `swarm-*` cũ.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
