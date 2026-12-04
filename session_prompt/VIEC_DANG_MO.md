# Việc đang mở (sổ việc — cập nhật `16:10 04/12/2026`: ĐÃ XONG A3 + ĐÓNG BĂNG + BỘ B + DOCKER `02_*`; CHỜ DUYỆT GÓI VÁ B)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng tại mốc `freeze-2026-12-04 @ 8765110c` (`16:10 04/12/2026`)

- **Đã hoàn tất & đẩy lên `origin/main`:**
  - Gói Vá A1 + A2 (`9121154e`), sửa chuyển trang không trễ trắng + `duLieuCache.js` + `Cache-Control` (`612d592`), căn giữa *"Xem thêm"* & UI Khám phá (`62551f66`), và **Gói Vá A3** đồng bộ 21 file `bai_hoc/giao_trinh/` + `RUNBOOK_BAN_GIAO.md` (`8765110c`, `reviewer-a3` `APPROVED`).
  - Tag đóng băng **`freeze-2026-12-04`** tại `8765110c`.
  - **Bộ B niêm phong** (chạy `1` lần duy nhất trên `:8019`, `35` ca / `60` lượt, `0` lỗi mạng, **`$0,0486 USD`** gồm cả `1` lượt kiểm sửa lịch tầng 1 PASS `rev d93aa7719e45 -> 6b98febef34d`): chấm mù độc lập (`grader-b` → `data/bo_kin_moi_2026-11-29/sealed/KET_QUA_CHAM_BO_B.md`, quyền `600`) cho **`30/35 PASS (85,7%) · 2 PARTIAL (5,7%) · 1 FAIL (2,9%) · 2 HARD_FAIL (5,7%) · 0 NOT RUN`** (đạt `7/7` RAG cơ bản, `5/5` Lập lịch tự do, `4/4` Bảo mật tiêm lệnh).
  - **Kiểm đóng gói Docker tại máy (`deploy/02_*`):** `dung_anh.sh HEAD` dựng `hue-rag-app:8765110` (`3,5 GB`, `269` bài kho, `0` file cấm, smoke offline OK); `thu_o_may.sh len openai` (ca thiếu khoá) và `don` đạt chuẩn (`UID 10001`, `/health` `503 degraded` + `qdrant: ready`, `/api/tinh_nang` `so_tay: True, ho_so_chu_de: True`, `/api/kham_pha` `269`, `/docs` `404`, `:6335` `9.540` điểm & `0` snapshot dư, `0` hộp thử còn lại).

### A.1. Việc ưu tiên đề xuất tiếp theo (chờ Hiếu duyệt trước khi mở khoá `freeze-2026-12-04`)

1. **Gói Vá B (sau kết quả Bộ B & kiểm toán code `0 USD`) — CHỜ HIẾU DUYỆT:**
   - **B-P0-01 (`2 HARD_FAIL` khẩn cấp):** Bỏ hoặc gia cố "Phương án B bậc G" (`rewrite.py:437-438`, `web_gate.py:75`, `planning_flow.py:218`): khi `emergency_by == "router"`, bảo đảm phản hồi khẩn cấp tất định kèm đầu số trợ giúp (`112/113/114/115`) hoặc fallback an toàn bắt buộc thay cho `tu_choi_kho`, đồng thời kiểm router trước `thu_lap_lich_tu_do`.
   - **B-P1-01 (`1 FAIL` + đuôi `14–36s` `goi_y_luu_tru`):** Siết lời dặn `goi_y_luu_tru` tránh kích hoạt `cit_cau_viet_lai`/`viet_lai_het_luot` (`4/4` lượt chậm nhất `8765110c`), và bổ sung fallback an toàn từ dữ liệu có cấu trúc ở `rewrite.py:206` thay vì thu hồi `retracted` toàn câu.
   - **B-P1-02 (`tham_so` + ý định kép):** Điền mặc định `nguoi_lon=2, kieu_di="can_bang"` phía máy chủ khi `bieu_mau: true` nhận `truong` thiếu trường (`freeform_planning.py` / `planning_service.py`), và xem xét nâng cấp ý định kép sửa lịch + hỏi.
2. **Đánh giá chéo Carbon High sau đóng băng (tuỳ chọn, Hiếu gửi):** Đề bài đã soạn sẵn tại `data/danh_gia_carbon_2026-12-04/DE_BAI_CARBON_HIGH_SAU_DONG_BANG.md` (`0` lộ bộ kín).
3. **Triển khai AWS (`deploy/01 → 05`, Kịch bản 4 `~$63,16 / 45 ngày`)** → chỉ chạy sau khi Hiếu duyệt vá Gói Vá B và cho phép triển khai.
4. **Dọn dẹp Git (mục A.2)** → chờ Hiếu duyệt xoá các nhánh/worktree cũ.

### A.2. Nhánh Git đang giữ (chờ chủ dự án duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `p31-*` đã `--squash` (`p31-goi-va-a1-a2`, `p31-sua-chuyen-trang`, `p31-sua-ui-kham-pha`, `p31-goi-va-a3`, `p31-a3-giao-trinh-chinh`, `p31-a3-phu-luc-runbook`): `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `p31-*` (6), `stash@{0}`, các nhánh `refactor-2a-*` và `swarm-*` cũ.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
