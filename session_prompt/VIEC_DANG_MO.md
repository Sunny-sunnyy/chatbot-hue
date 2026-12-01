# Việc đang mở (sổ việc — cập nhật `19:00 01/12/2026`: ĐÃ CHỐT TRỌN REFACTOR MỨC 2A + PA2 TIẾNG ANH TOÀN BỘ `backend/` · SẴN SÀNG CHẠY NGAY Ở PHIÊN MỚI)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt kế tiếp — Refactor Mức 2A + PA2 tiếng Anh toàn bộ `backend/` (`~2,5–3` ngày, trần OpenAI `$5`, nhánh riêng)

- **Quyết định đã chốt đủ (`18:12–18:59 01/12/2026`, không còn câu hỏi mở):**
  - Phạm vi: **Mức 2A + PA2** — tách 3 file thần, cắt `9` cạnh ngược tầng/`ops→llm` & `24` private import, khoá AST `test_boundaries.py` + `ruff C901 ≤ 15`, **và chuẩn hoá tiếng Anh toàn bộ tên file `.py`, class, hàm, biến nội bộ trong `backend/`** (kèm cập nhật `backend/tests/` + sơ đồ HTML + giáo trình `bai_hoc/giao_trinh/`).
  - Ranh giới an toàn bắt buộc (không đổi hợp đồng ngoài): giữ nguyên đường dẫn `/api/...`, khoá JSON FE↔BE, entrypoint `api.app:app`, `backend/config/settings.yaml`, `deploy/` và toàn bộ chữ hiển thị tiếng Việt cho người dùng để không làm hỏng giao diện và hạ tầng AWS đã qua 2 vòng soát.
  - Không chạy song song Session B ngay trên `main`; dùng trần OpenAI **`$5,00 USD`**; mục tiêu **`150–400` dòng/file** (`> 500–600` cảnh báo).
- **Hồ sơ thiết kế & nghiên cứu nền (`0 USD`, qua `@reviewer`):**
  - AI FDE: `data/nghien_cuu_fde_2026-12-01/01..04`.
  - AI SDLC & khung Mức 2A: `data/nghien_cuu_sdlc_2026-12-01/01..04` (`03_tong_hop_fde_sdlc_cho_refactor_2a.md`).
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ** — cấm chạm trong suốt đợt Refactor, chỉ chấm đúng `1` lần trên bản đóng băng cuối.

### A.1. Lộ trình thực hiện ngay khi mở phiên mới (Session A + `/swarm`)
1. **Khởi động & lập bảng ánh xạ PA2:** gắn tag mốc trên `main` (`truoc-refactor-2a-2026-12-01`), tạo nhánh `refactor-2a-main` và worktree `/tmp/hr_a_refactor_2a`; bổ sung bảng ánh xạ tên file/symbol cũ ↔ tiếng Anh mới cho `backend/` (`core`, `retrieval`, `llm`, `api`, `ops`, `tests`) bám theo khung `03_tong_hop_fde_sdlc_cho_refactor_2a.md` rồi bật `/swarm`.
2. **Chặng 0 (`$0`):** ghi `## Not in this change`, viết `test_refactor_characterization.py` (khoá byte-identical `instructions` `76 MỞ / 9 TẮT` + đầu ra `sua_lich_v2.sua_ap` + hợp đồng `/api/...` & JSON) + `test_boundaries.py` (`ast.parse` DAG + self-check dương tính) + bật `[tool.ruff]` (`C901 ≤ 15`).
3. **Chặng 1 (`$0`):** *Prepare* nền chung (`core/constants.py`, `core/prompt_messages.py`, `core/pptx_contract.py`, `api/route_deps.py`, dời `phase6_live_smoke → ops/`), cắt sạch `9` cạnh ngược tầng/`ops→llm`, `24` private cross-import & `2` lazy cycle; qua `@reviewer`.
4. **Chặng 2 (`$0`):** tách `assistant.py` (`3.481` dòng) theo 4 lát (`2a..2d`) thành `10` module trong `llm/assistant_parts/` + điều phối gọn; qua `@reviewer`.
5. **Chặng 3 (`$0`):** `/swarm` (`workspace: "share"`) tách song song `sua_lich_v2.py` (`2.071` dòng, bẻ `ap` `541` dòng) → `llm/schedule_edit/` và `generator_openai_full_corpus.py` (`1.270` dòng, `StrictOutput`) → `llm/generation/` → `soat-tich-hop` + `@reviewer`.
6. **Chặng 3b — Chuẩn hoá tiếng Anh PA2 (`$0`):** đổi tên chuẩn tiếng Anh các file/hàm/biến tiếng Việt còn lại trong `backend/` (trừ phần giữ nguyên ranh giới `/api/...`, khoá JSON FE↔BE, `api.app:app`, `settings.yaml`) theo bảng ánh xạ từng gói (`llm/`, `api/`, `core/`, `ops/`, `tests/`), chạy `ruff` + `test_boundaries.py` + `test_refactor_characterization.py` + `soat-tich-hop` + `@reviewer` sau từng gói.
7. **Chặng 4 (`≤ $5`):** kiểm `free -m ≥ 4 GB` → full pytest Qdrant `:6335` (`~2.500+` ca) → server `:8011` + `ops.preflight --live` + Playwright E2E thật `gpt-6-luna` → đồng bộ `guides/so_do_kien_truc/kien_truc_va_pipeline_hue_rag.html` & `bai_hoc/giao_trinh/` (`0` từ `"cờ"`) → `--squash` vào `main` khi Hiếu duyệt.
8. **Chặng sau Mức 2A:** chấm **Bộ B niêm phong** (`1` lần) → Docker (`02`) → AWS (`01 → 05`) → duyệt dọn nhánh/worktree cũ.

### A.2. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` đã `--squash`: `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `stash@{0}`, 18 worktree `swarm-*`.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
