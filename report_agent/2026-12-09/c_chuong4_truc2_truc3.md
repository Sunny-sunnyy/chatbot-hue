# Báo cáo Pha 1 (0 USD) — Trục 2 (QA/Web/Abstention) & Trục 3 (Agent đa lượt 1–7 ngày)

- **Người thực hiện:** `qa-agent` (Trục 2 & Trục 3)
- **Thời điểm ghi nhận:** 2026-12-09 15:09:59 +0700 (lấy bằng `date`)
- **Mã nguồn đóng băng:** `main @ d1501b4b`, code `a27e1087` (không sửa bất kỳ file code/cấu hình/kho nào của sản phẩm; chưa bật server, chưa gọi API trả phí — `0 USD`)

## 1. Hiện vật đã hoàn tất trong Pha 1

1. **Bộ `Q = 80` (`data/thuc_nghiem_chuong4_2026-12-09/truc2_qa/q_formal_80.json`):**
   - `40` câu `corpus_answerable` lấy mẫu phân tầng (`seed=20261209`) từ nhóm `split_group="new_clean"` (`R01..R48`) của `truc1_retrieval/questions_R60.json` (SHA256 `9d1f44039b16058171db77bbf4bc14803112f927e5cfedc98d1d3a53b40dd5ca`, **0 trùng lặp với Golden**): `13` `direct_fact`, `10` `multi_source`, `10` `comparative`, `7` `conditional`.
   - `40` câu ngoài tập R (`truc2_qa/q_off_corpus_40.json`): `12` `web_answerable`, `12` `unanswerable_missing_or_false_premise` (tên giả kiểm 0 trùng kho qua `scripts/grep_kb.sh` và 3 bảng JSON lịch trình), `8` `dynamic_data` (`verification_date: "2026-12-09"`), `8` `out_of_scope`.
   - Tập con A/A (`10` câu): `["R30", "R48", "R09", "R23", "Q_WEB_01", "Q_WEB_02", "Q_UNANS_01", "Q_UNANS_02", "Q_DYN_01", "Q_OOS_01"]`.

2. **Bộ `M = 14` phiên đa lượt (`data/thuc_nghiem_chuong4_2026-12-09/truc3_agent/m_sessions_14.json`):**
   - Phủ đủ `1..7` ngày (`2` phiên mỗi độ dài = `14` phiên), mỗi phiên `4–6` lượt.
   - Đủ 2 luồng tạo lịch (biểu mẫu `bieu_mau: true` và tự do `lap_lich_tu_do` → `lap_lich_nhap` → xác nhận), giữ ràng buộc gia đình/trẻ em/người lớn tuổi (`nhe_nhang`, cấm `bac_thang == "nhieu"`, `toi_nhe`), ăn uống (`an`), đổi buổi mưa (`POST /api/lich/doi_mua`), hoàn tác (`POST /api/lich/hoan_tac`), từ chối đặt thay (`lam_thay`), tên giả/vượt trần 9 ngày/xung đột, và kiểm đồng nhất JSON cuối ↔ `.pptx` (`GET /api/lich/pptx`) + `.docx` (`POST /api/so_tay` + `GET /api/so_tay/docx`, ghi chú codebase `a27e1087` dùng `/api/so_tay/docx`, không có `/api/lich/docx`).
   - Tập con `pass^3`: `["M_01", "M_04", "M_05", "M_11", "M_13"]`.

3. **Harness, Verifier & Checkpoint Pha 1:**
   - `truc2_qa/sse_harness.py`, `truc2_qa/e2_ablation_runner.py`, `truc2_qa/repeat_aa_runner.py`, `truc2_qa/build_q_formal.py`, `truc2_qa/validate_datasets.py`, `truc2_qa/CHECKPOINT.md`
   - `truc3_agent/independent_verifier.py`, `truc3_agent/CHECKPOINT.md`
   - `pilot/run_dry_run.py`, `pilot/dry_run_results.json`, `pilot/CHECKPOINT.md`

## 2. Xử lý 3 góp ý soát sớm từ `@reviewer`

Đã sửa đủ cả 3 điểm từ phản hồi #9 và kiểm lại bằng dry-run:
1. **`independent_verifier.py` & `m_sessions_14.json` (`M_04` t3):** bổ sung kiểm tường minh `forbid_over_capacity_without_note` và `require_an_preserved_or_updated_valid`, đồng thời gắn `forbid_bac_thang_nhieu: true` và `max_day_items_per_slot: 1` cho `M_04` t3.
2. **`independent_verifier.py` (`doi_mua` / `hoan_tac`):** bổ sung kiểm `http_status != 200` → `INCOMPLETE` (và kiểm `trang_thai` hợp lệ / `active_lich` khác `None` khi `da_doi` hoặc `hoan_tac`).
3. **`sse_harness.py` (`reconcile_turn_cost`):** bắt buộc đủ `usd` và `llm_calls` (kiểu `list`), đối chiếu `n_llm_calls` với `len(llm_calls)`, và đối chiếu `usd` với tổng chi phí từng call để từ chối `usage_complete=True` khi thiếu hoặc lệch trường.

## 3. Kết quả kiểm thử Pha 1 (0 USD)

| Phép kiểm | Lệnh chạy | Kết quả |
|---|---|---|
| Kiểm tĩnh `Q=80` & `M=14` | `uv run python data/thuc_nghiem_chuong4_2026-12-09/truc2_qa/validate_datasets.py` | **PASS** (`Q=80`: `40` kho `new_clean` + `40` ngoài kho `12/12/8/8`; `M=14`: đủ `1..7` ngày × `2`, `4–6` lượt/phiên) |
| Dry-run 0 USD SSE/Cost + Verifier + E2 + A/A | `uv run python data/thuc_nghiem_chuong4_2026-12-09/pilot/run_dry_run.py` | **PASS_0_USD_DRY_RUN** (ca sạch `PASS` `2/2` export; bắt đủ `10/10` kịch bản lỗi cài sẵn gồm cả `doi_mua`/`hoan_tac` HTTP 500, `over_capacity_without_note`, `missing_an`, `missing_llm_calls`/`usd`) |
