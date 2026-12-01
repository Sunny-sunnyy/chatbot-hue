# Việc đang mở (sổ việc — cập nhật `18:31 01/12/2026`: KẾT PHIÊN `01/12` · SẴN SÀNG MỞ PHIÊN MỚI REFACTOR MỨC 2A SONG SONG SESSION B TEST)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt kế tiếp — Refactor Mức 2A (`~1,5–2` ngày, trần OpenAI `$5`, nhánh riêng) ↔ Session B test (`main`)

- **Hồ sơ thiết kế & nghiên cứu nền đã kiểm chứng (`0 USD`, qua `@reviewer`):**
  - AI FDE (3 tuần, `undercover`): `data/nghien_cuu_fde_2026-12-01/01..04`.
  - AI SDLC (2 tuần, `35/35` file `9.288` dòng + `13` ref `accountable`): `data/nghien_cuu_sdlc_2026-12-01/01..04`.
  - Khung kỹ thuật hợp nhất Mức 2A: `data/nghien_cuu_sdlc_2026-12-01/03_tong_hop_fde_sdlc_cho_refactor_2a.md`.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ** — cấm chạm trong suốt đợt Refactor, chỉ chấm đúng `1` lần trên bản đóng băng cuối.

### A.1. Bước khởi động đầu phiên mới (Session A)
1. **Chốt với Hiếu trước khi sửa dòng code đầu tiên:**
   - Chọn phương án đặt tên tiếng Anh: **PA1 (khuyến nghị, `1,5–2` ngày)** tiếng Anh chuẩn cho mọi module tách mới + giữ 3 facade tương thích bảo vệ `123` file test ↔ **PA2 (`~2,5–3` ngày)** đổi tên toàn bộ file & mã nội bộ backend.
   - Duyệt bản thiết kế 5 chặng Mức 2A (`data/nghien_cuu_sdlc_2026-12-01/03_tong_hop_fde_sdlc_cho_refactor_2a.md` mục 4–5).
2. **Gắn mốc & tách không gian A ↔ B:**
   - Gắn tag mốc trên `main` (`truoc-refactor-2a-2026-12-01`), tạo nhánh `refactor-2a-main` và worktree `/tmp/hr_a_refactor_2a` (A không sửa trên cây chính `/home/minhhieu/hue_rag` trong lúc B đang đi cùng Hiếu test trên `main` + `:8010`).
   - Session B ghi toàn bộ góp ý/lỗi của Hiếu vào `/home/minhhieu/hue_rag/data/nhan_xet_test_hieu_2026-12-01.md` (không sửa code lõi chồng với A); A chỉ đọc file đó và xử lý thành đợt vá hành vi **riêng** sau khi Mức 2A `--squash` xanh vào `main`.
3. **Lộ trình 5 chặng Mức 2A (tổng dự toán `~15h` / `$0,05–$0,50` ≪ trần `$5`):**
   - **Chặng 0 (`~2h`, `$0`):** ghi `## Not in this change`, viết `test_refactor_characterization.py` (khoá byte-identical chuỗi `instructions` `76 MỞ / 9 TẮT` + đầu ra `sua_lich_v2.sua_ap` + public API) + `test_boundaries.py` (`ast.parse` DAG + self-check dương tính) + bật `[tool.ruff]` (`C901 ≤ 15`).
   - **Chặng 1 (`~2,5h`, `$0`):** *Prepare* nền chung (`core/constants.py`, `core/prompt_messages.py`, `core/pptx_contract.py`, `api/route_deps.py`, dời `phase6_live_smoke → ops/`), cắt sạch `9` cạnh ngược tầng/`ops→llm`, `24` private cross-import & `2` lazy cycle; qua `@reviewer`.
   - **Chặng 2 (`~3,5h`, `$0`):** tách `assistant.py` (`3.481` dòng) theo 4 lát (`2a..2d`) thành `10` module trong `llm/assistant_parts/` + facade `~250` dòng; qua `@reviewer`.
   - **Chặng 3 (`~3,5h`, `$0`):** bật `/swarm` (`workspace: "share"`) chạy song song `sua_lich_v2.py` (`2.071` dòng, bẻ `ap` `541` dòng) → `llm/schedule_edit/` và `generator_openai_full_corpus.py` (`1.270` dòng, `StrictOutput`) → `llm/generation/` → `soat-tich-hop` + `@reviewer`.
   - **Chặng 4 (`~3,5h`, `$0,05–$0,50`):** kiểm `free -m ≥ 4 GB` → full pytest Qdrant `:6335` → server cổng `:8011` + `preflight --live` + 1 lượt Playwright E2E thật `gpt-6-luna` → đồng bộ `guides/so_do_kien_truc/kien_truc_va_pipeline_hue_rag.html` & `bai_hoc/giao_trinh/` (`0` từ `"cờ"`) → `--squash` vào `main` khi Hiếu duyệt.
4. **Chặng sau Mức 2A:** xử lý nhận xét buổi test của Hiếu (nếu có) → chấm **Bộ B niêm phong** (`1` lần) → Docker (`02`) → AWS (`01 → 05`) → duyệt dọn nhánh/worktree cũ.

### A.2. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` đã `--squash`: `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `stash@{0}`, 18 worktree `swarm-*`.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
