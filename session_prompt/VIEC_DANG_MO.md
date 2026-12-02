# Việc đang mở (sổ việc — cập nhật `09:20 02/12/2026`: ĐÃ VÁ HẬU ĐỐI CHIẾU CODEX↔CARBON VÀO `main` LOCAL @ `bbb0784e`)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng sau Đối chiếu chéo Codex ↔ Carbon (CHƯA push GitHub)

- **Đã hoàn tất & gộp `--squash` vào `main` local (`9a666c0b` refactor + `bbb0784e` vá hậu review, tag lùi `e24250dd`):**
  - Đã đối chiếu toàn bộ 4 báo cáo tại `data/review_khac_hang/2026-12-02_refactor_2a/` (`TONG_HOP_DOI_CHIEU_CODEX_CARBON.md`): tái hiện độc lập `0 USD`, vá sạch `23` cụm lỗi kỹ thuật/hồi quy (ASGI `ClosingStreamingResponse`, `conv_lock`/`lich_rev`/`undo`, `disable_existing_loggers: false` + `httpx: WARNING`, `9` docstring schema khớp `26/26` vs `e24250dd`, `postprocess`/`rewrite`/`monitoring`/`export`, `incremental_update`/`ops/`, `test_boundaries` 10 gói), `@reviewer-4` duyệt trắng `APPROVE` (`0 Giỏ 1`).
  - Kiểm hậu gộp trên `main @ bbb0784e`: `ruff check backend/` `All checks passed!`, `267 passed` (17 file offline) + `107 passed` (6 file Qdrant `:6335` + `--env-file`, gồm `test_api_chat + test_topic_profiles + test_trip_handbook + test_monitoring`).
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**.

### A.1. Bước kế tiếp (chờ Hiếu quyết định khi về)
1. **Quyết các điểm UX/UI, hành vi sửa lịch, `deploy/` & tài liệu còn lại** (xem `TONG_HOP_DOI_CHIEU_CODEX_CARBON.md` Mục 3B: 2 lỗi sáng nay `doi` tối + tab 2 xoá tab 1; `Sao chép lịch` sau undo; `"thêm 1 ngày đi Đà Nẵng"`; `"ok"`/`"Xếp giúp mình"` sau `them_hoi`; `#/so-tay` stale rev; `LapLichTuDoCard`; nhãn lịch cuối; `#/ban-do` `zIndexOffset`; mobile `scroll-padding-bottom`; đồng bộ `thu_o_may.sh` & 4 chỗ docs cũ; hoặc giữ nguyên để push GitHub trước).
2. **Khi Hiếu cho phép:** đẩy `main` lên GitHub → chấm **Bộ B niêm phong** (`1` lần duy nhất trên bản đóng băng) → kiểm gói Docker local (`deploy/02_*`) → triển khai AWS (`01 → 05`) → duyệt xoá các nhánh/worktree cũ dưới đây.

### A.2. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `refactor-2a-main` (`60a679b9`) đã `--squash`: `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `stash@{0}`, các nhánh `refactor-2a-*` và 18 worktree `swarm-*` cũ.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
