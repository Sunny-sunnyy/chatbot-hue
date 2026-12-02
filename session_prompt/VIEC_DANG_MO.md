# Việc đang mở (sổ việc — cập nhật `10:56 02/12/2026`: ĐÃ HOÀN TẤT ĐỢT 2 `3b53bec8`, E2E PLAYWRIGHT+OPENAI & SẴN SÀNG ĐẨY GITHUB)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng sau Đợt 2 hậu Codex ↔ Carbon (`3b53bec8`)

- **Đã hoàn tất & gộp `--squash` vào `main` (`c6145e79` Đợt 1 đã push + `3b53bec8` Đợt 2, tag lùi `e24250dd`):**
  - Vá sạch toàn bộ nhóm UI/UX (lazy `/api/conversation/new` đa tab, hoàn tác khôi phục `van_ban`/`notice`/`nguon` cho `Sao chép lịch`, `#/so-tay` cảnh báo `rev` mới & tự xoá khi `"Cuộc trò chuyện mới"`, `LapLichTuDoCard` khoá thẻ cũ & cảnh báo ghi đè, `LichV2` tách nhãn `"Lịch chưa thay đổi…"`, `#/ban-do` `zIndexOffset`, mobile `scroll-padding-bottom`), nhóm sửa lịch (đổi hoạt động tối, `ten_mo_ho` ở `ten_moi`, Carbon `#13a` 2 lượt + `#13b`, chặn `"thêm 1 ngày đi Đà Nẵng"`, `"ok"`/`"Xếp giúp mình"` sau `them_hoi`), đồng bộ `thu_o_may.sh`/`Dockerfile`/`RUNBOOK_BAN_GIAO.md` (`limit_from_env`), và bổ sung sổ tay cho AI agent `deploy/HUONG_DAN_AGENT_DEPLOY.md`.
  - **Kiểm chứng trên `main @ 3b53bec8`:** `@reviewer-5` `APPROVE` (`0` Giỏ 1); `ruff` `All checks passed!`; `327 passed` (18 file offline) + `204 passed` (7 file Qdrant `:6335`); `ops.preflight --live` `8/8`; Playwright Chromium + OpenAI E2E thật qua toàn bộ luồng lõi + mới (`$0,039408`, `0` `Traceback`, `0` lỗi ngoài ý muốn, `so_tay`/`ho_so`/`slide_designer` ghi log thật). Server tạm `:8011` đã tắt gọn.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**.

### A.1. Bước kế tiếp (chờ chủ dự án)
1. **Chủ dự án test tay nhanh lần cuối** trên máy (bật bằng `scripts/bat_he_thong.sh`) nếu muốn bấm mắt trước khi khoá bản chấm.
2. **Chấm Bộ B niêm phong** (`1` lần duy nhất trên bản đóng băng) → kiểm gói Docker local (`deploy/02_*`) → triển khai AWS (`01 → 05`, phối hợp theo `deploy/HUONG_DAN_AGENT_DEPLOY.md`) → duyệt xoá các nhánh cũ.

### A.2. Nhánh Git đang giữ (chờ chủ dự án duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `refactor-2a-main` (`60a679b9`) đã `--squash`: `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `stash@{0}`, các nhánh `refactor-2a-*` và `swarm-*` cũ.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
