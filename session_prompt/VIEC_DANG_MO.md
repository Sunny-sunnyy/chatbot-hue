# Việc đang mở (sổ việc — cập nhật `06:15 02/12/2026`: ĐÃ HOÀN TẤT & `--squash` REFACTOR MỨC 2A + PA2 VÀO `main` LOCAL @ `9a666c0b`)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng sau Refactor Mức 2A + PA2 (chờ Hiếu bấm thử & duyệt push GitHub)

- **Đã hoàn tất Chặng 0 → Chặng 4 & gộp `--squash` vào `main` local (`9a666c0b`, `02/12/2026`):**
  - Hợp nhất từ `refactor-2a-main @ 60a679b9`; giữ tag mốc lùi trước refactor `truoc-refactor-2a-2026-12-01` tại `e24250dd` (**chưa push GitHub**).
  - Tách gọn `assistant.py` → `llm/assistant_parts/` (`12`), `sua_lich_v2.py` → `llm/schedule_edit/` (`7`), `generator_openai_full_corpus.py` → `llm/generation/` (`4`), `itinerary_v2.py` → `llm/itinerary_v2/` (`5`), `chat.py` → `chat_{metrics,stream}.py` + `route_deps.py`, `pptx_export.py` → `pptx_{canvas,v2,export}.py`; chuẩn hoá tiếng Anh toàn bộ file `.py` `backend/` + `92` file `backend/tests/`; giữ `4` thin CLI shims (`ops.*`, `ingestion.*`).
  - `0` ngược tầng, `0` private cross-import (`test_boundaries.py`), `ruff C901 ≤ 15` (`0` lỗi), `28/28` SHA-256 `instructions` giữ nguyên 100%, `0` đổi trong `deploy/` và `settings.yaml`.
  - Chặng 4: `2.723/2.723` pytest đạt (Qdrant `:6335`), `ops.preflight --live` `8/8`, Playwright Chromium E2E `24/24` đạt (`0` lỗi console/HTTP/Traceback, tổng chi phí OpenAI `< $0,05 USD`), đồng bộ `guides/so_do_kien_truc/kien_truc_va_pipeline_hue_rag.html` & `41` file `bai_hoc/giao_trinh/` (`0` từ `"cờ"`).
  - Báo cáo tổng kết & review: `data/refactor_2a_2026-12-01/{ch4_final_report.md,soat_tich_hop_ch3b.md,pa2_rename_map.md}`.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**.

### A.1. Bước kế tiếp (khi Hiếu cho phép)
1. Hiếu tự kiểm tra trên trình duyệt bằng `cd /home/minhhieu/hue_rag && scripts/bat_he_thong.sh` (`http://127.0.0.1:8010`), rồi duyệt đẩy `main` lên GitHub.
2. Sau khi duyệt: chấm **Bộ B niêm phong** (`1` lần duy nhất trên bản đóng băng) → kiểm gói Docker local (`deploy/02_*`) → triển khai AWS (`01 → 05`) → duyệt xoá các nhánh/worktree cũ dưới đây.

### A.2. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `refactor-2a-main` (`60a679b9`) đã `--squash`: `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `stash@{0}`, các nhánh `refactor-2a-*` và 18 worktree `swarm-*` cũ.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
