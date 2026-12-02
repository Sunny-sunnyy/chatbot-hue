# Việc đang mở (sổ việc — cập nhật `11:12 02/12/2026`: KẾT PHIÊN `02/12`, ĐÃ ĐẨY GITHUB & SẴN SÀNG TEST TAY TỐI NAY + SESSION MỚI CHẤM BỘ B)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng khi kết phiên `02/12/2026` (`origin/main` đã đẩy `c6145e79`, `3b53bec8`, `e4042919`)

- **Đã hoàn tất 100% ở local & đẩy GitHub (tag lùi `truoc-refactor-2a-2026-12-01` tại `e24250dd`):**
  - Refactor 2A+PA2 (`9a666c0b`) + Đợt 1 vá `23` lỗi backend/hồi quy hậu Codex↔Carbon (`bbb0784e`, `@reviewer-4` `APPROVE`) + Đợt 2 (`3b53bec8`, `@reviewer-5` `APPROVE`, `0` Giỏ 1) vá trọn nhóm UI/đa tab/hoàn tác-sao chép/`#/so-tay`/`LapLichTuDoCard`/`LichV2`/`#/ban-do`/mobile, sửa lịch tối/`#13a-b`/`Đà Nẵng`/`ok` sau `them_hoi`, đồng bộ `deploy/` & thêm `deploy/HUONG_DAN_AGENT_DEPLOY.md`.
  - **Kiểm chứng trên `main @ 3b53bec8`:** `ruff` `All checks passed!`; `327` test offline + `204` test Qdrant `:6335` PASS; `ops.preflight --live` `8/8`; Playwright Chromium + OpenAI E2E thật qua toàn bộ luồng lõi + mới (`$0,039408`, `0` `Traceback`, `0` lỗi ngoài ý muốn, `so_tay`/`ho_so`/`slide_designer` ghi log thật). Server tạm `:8011` đã tắt sạch.
- **Trần OpenAI hiện tại (`10:45 02/12`):** **`$1,00 USD`** — nếu lượt chạy có phí (như Bộ B) có nguy cơ vượt trần thì phải báo trước để chủ dự án nạp thêm.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**.

### A.1. Bước kế tiếp cho session mới (chủ dự án chốt tối `02/12` test tay trước)
1. **Hỏi kết quả test tay tối `02/12`** của chủ dự án (nếu cần chỉnh nhỏ → vá gọn rồi chốt commit đóng băng; nếu ổn → khoá bản cuối).
2. **Chấm Bộ B niêm phong** (đã thống nhất để session mới làm `1` lần duy nhất trên bản đóng băng, ước tính chi phí trước khi chạy để không vượt trần `$1`).
3. **Kiểm gói Docker local (`deploy/02_*`) → triển khai AWS (`01 → 05`)** theo `deploy/HUONG_DAN_AGENT_DEPLOY.md` (mỗi cổng hạ tầng hỏi duyệt) → xin duyệt dọn các nhánh/worktree cũ dưới đây.

### A.2. Nhánh Git đang giữ (chờ chủ dự án duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `refactor-2a-main` (`60a679b9`) đã `--squash`: `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `stash@{0}`, các nhánh `refactor-2a-*` và `swarm-*` cũ.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
