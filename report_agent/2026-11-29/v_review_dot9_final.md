# Review: Cổng đóng băng Đợt 9 (`p26-dot9-full @ 1c77d398`)

Decision: changes_requested
Người kiểm: verifier (Review chéo độc lập Đợt 9)
Date: 17:29 29/11/2026
Canonical guide: `/home/minhhieu/hue_rag/data/dot9_chuan_bi_2026-11-29/KE_HOACH_DOT9.md` (`sha256: 3766922397f0`)
Target: `p26-dot9-full @ 1c77d398` (tại `/tmp/hr_a_dot9_full`, gồm delta `8112d285..3cc0c003` và frontend `a0817a7e`)

## 1. Phạm vi đã review

- Đọc diff `8112d285..3cc0c003` (`backend/config/settings.yaml`, `guides/RUNBOOK_BAN_GIAO.md`, `backend/tests/test_b5_lich_trinh.py`, `backend/tests/test_dot9_lap_lich_tu_do.py`, `report_agent/2026-11-29/b_dot9_nhip2.md`) và kiểm `git diff --check origin/main..1c77d398`.
- Kiểm đếm cờ trong `/tmp/hr_a_dot9_full/backend/config/settings.yaml` và rà `"chưa kiểm"` ở cả `frontend/src/`, `frontend/dist/`, `backend/`.
- Quét toàn bộ **57 file test** (`grep -lE 'load_settings|settings\.yaml|create_app\(' backend/tests/*.py` + toàn bộ `backend/tests/test_dot9_*.py` + `backend/tests/test_static_ui.py`) trên Qdrant `:6335` thật (`0 USD`, chạy ngoài sandbox vì sandbox chặn loopback `:6335`).

## 2. Findings

### `major-1`: Test cũ `backend/tests/test_dot6_local.py:223` hỏng do chữ URL trong `LichV2.jsx` đã đổi sang `URLSearchParams`
- **Vị trí:** `backend/tests/test_dot6_local.py:223` (`test_default_off_flags_and_tinh_nang_slide_designer_ai`).
- **Yêu cầu liên quan:** Cổng đóng băng Đợt 9 (`57` file `load_settings`/`create_app` + `test_dot9_*` + `test_static_ui.py` đạt `0 failed`).
- **Bằng chứng:** chạy 57 file trong `/tmp/hr_a_dot9_full` cho `FAILED tests/test_dot6_local.py::test_default_off_flags_and_tinh_nang_slide_designer_ai`:
  `AssertionError: assert '/api/lich/pptx?theme=' in lich_jsx`.
  Nguyên nhân: từ Đợt 9 Nhịp 1, `frontend/src/LichV2.jsx:499-503` đã đổi chuỗi ghép URL sang `URLSearchParams` (`params.set("theme", themeId)` + `params.set("rev", lichRev)` + `` `/api/lich/pptx?${qs}` ``) để truyền thêm `rev`.
- **Tác động:** Bộ test toàn diện trước `--squash` lên `main` bị đỏ `1` ca.
- **Tiêu chí đóng:** Cập nhật `backend/tests/test_dot6_local.py:223` khớp cơ chế `URLSearchParams` / `params.set("theme", themeId)` và `"/api/lich/pptx?"` ở `LichV2.jsx:499-503`, chạy lại `tests/test_dot6_local.py` đạt `0 failed`.

*(Không có `blocker` hoặc vấn đề nào do bật `lap_lich_tu_do: true` gây ra trong toàn bộ 57 file.)*

## 3. Kết quả quan sát thật

- `git diff --check origin/main..1c77d398`: thoát `0`.
- RAM khả dụng trước khi chạy: `13Gi`.
- Đếm công tắc `/tmp/hr_a_dot9_full/backend/config/settings.yaml`:
  - `assistant`: **`74` MỞ / `9` TẮT** (9 TẮT: `today_line`, `lich_trinh`, `vong_cuoi_chi_viet`, `khoang_cach_trang_thai`, `so_vet`, `siet_tro_chuyen`, `kiem_du_bang_chung`, `bo_toi_de_trong`, `tinh_ve_tham_quan`).
  - Cộng `anh.bat: True` và `slide_designer_cfg.use_llm: True`: **`76 MỞ / 9 TẮT`** (tăng `+1` từ `75 MỞ / 9 TẮT` của Đợt 8 do mở `lap_lich_tu_do: true`; ngoài ra còn `slide_designer_cfg.fallback_code_only: True`).
- Kiểm `"chưa kiểm"`:
  - `/tmp/hr_a_dot9_full/frontend/src/` và `/tmp/hr_a_dot9_full/frontend/dist/`: **`0` dòng**.
  - `/tmp/hr_a_dot9_full/backend/`: chỉ còn tại `full_corpus_prompt.py:276,632`, `lich_pptx.py:320` (vế gác chặn chuỗi cũ), docstring/comment và fixture đối chứng cũ (`test_dot8_chuan_bi.py:404`).
- Quét 57 file (`-k "not test_health_is_cached_and_ready_after_real_lifespan and not test_real_environment_builds_openai_generator and not test_empty_or_blank_input_rejected_before_network and not test_async_client_with_lifespan_context_has_health_ready"`, `OPENAI_API_KEY=""`):
  - **`1,464 passed, 3 failed, 4 deselected, 31 warnings in 336.60s`**:
    1. `tests/test_dot6_local.py::test_default_off_flags_and_tinh_nang_slide_designer_ai` (`major-1` ở trên — **lỗi thật**).
    2. `tests/test_ho_so_chu_de.py::test_ho_so_done_logs_json_with_tokens_and_usd`: chỉ fail khi chạy chung tiến trình sau `create_app()` (`setup_logging()` đặt `propagate=False`); kiểm độc lập `uv run --no-sync python -B -m pytest -q tests/test_ho_so_chu_de.py` đạt **`13 passed, 1 warning in 3.37s`**.
    3. `tests/test_phase6_settings.py::test_openai_api_key_exists_without_leaking`: fail chủ đích do chạy `0 USD` với `OPENAI_API_KEY=""`.

## 4. Giới hạn và bước tiếp theo

- Chưa kiểm lại `test_phase6_settings.py:74` với `.env` thật (chủ đích chạy `0 USD`).
- Yêu cầu `@backend` sửa `backend/tests/test_dot6_local.py:223` trên `p26-b-dot9-nhip2`, chạy lại `tests/test_dot6_local.py` và báo `@verifier`.

---

## Đóng `major-1` sau vá của `@backend` (`17:31 29/11/2026`, `p26-b-dot9-nhip2 @ a6eb9270`)

- **Diff đã kiểm (`git diff 3cc0c003..a6eb9270`):** `backend/tests/test_dot6_local.py:223` đổi sang `assert 'params.set("theme", themeId)' in lich_jsx and "`/api/lich/pptx?${qs}`" in lich_jsx` + cập nhật `report_agent/2026-11-29/b_dot9_nhip2.md`. `git diff --check`: thoát `0`.
- **Kết quả tự chạy trên `/tmp/hr_v_dot9_fix` (tách từ `a6eb9270`, đã xoá):** `uv run --no-sync --no-cache python -B -m pytest -p no:cacheprovider -q tests/test_dot6_local.py` ⇒ **`8 passed, 1 warning in 11.15s`**.
- **Decision mới:** **READY** (cần `@coordinator` gộp nốt `a6eb9270` của `p26-b-dot9-nhip2` vào `p26-dot9-full` / `--squash` lên `main`; tổng kết trên 57 file `load_settings`/`create_app` + `test_dot9_*` + `test_static_ui.py` ở chế độ `0 USD`: `1,464 passed` ở lượt quét gốc, `test_dot6_local.py` nay `8 passed` trên `a6eb9270`, `test_ho_so_chu_de.py` chạy riêng `13 passed`, chỉ còn `test_phase6_settings.py:74` đòi `OPENAI_API_KEY` do chạy `0 USD`).
